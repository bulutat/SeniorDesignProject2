"""Runs the eval-chat questions against a model and reports how often it was right (decision 25).

The model is asked exactly as the API asks it (answer.prompt_for) and its reply is read the same way
(answer.parse_reply). A failed call is recorded and counted as wrong; the run goes on. Calls are
spaced by pause_s so the run stays inside the per-minute limit; on_result reports each graded
answer at once, since a full run takes minutes.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

import pandas as pd

from greenchoice.chat.answer import parse_reply, prompt_for
from greenchoice.chat.eval_cases import Case
from greenchoice.chat.llm import LlmError, TextGenerator


@dataclass(frozen=True)
class Result:
    case_id: str
    run: int
    ids: list[str]
    reply: str
    products_ok: bool
    coverage_ok: bool | None
    note: str
    error: str | None
    seconds: float | None = None


def run_cases(frames: dict[str, pd.DataFrame], category_names: dict[str, str], llm: TextGenerator,
              cases: Iterable[Case], repeat: int = 1, pause_s: float = 0.0,
              sleep: Callable[[float], None] = time.sleep,
              clock: Callable[[], float] = time.monotonic,
              on_result: Callable[[int, int, Result], None] | None = None) -> list[Result]:
    cases = list(cases)
    total = len(cases) * repeat
    results: list[Result] = []

    def add(result: Result) -> None:
        results.append(result)
        if on_result is not None:
            on_result(len(results), total, result)

    for case in cases:
        df = frames[case.category]
        system, user, allowed = prompt_for(df, case.message, case.lang, category_names.get(case.category))
        for run in range(1, repeat + 1):
            if results and pause_s > 0:
                sleep(pause_s)
            start = clock()
            try:
                text = llm.generate(system, user)
            except LlmError as exc:
                add(Result(case.id, run, [], "", False, None, "", exc.kind, clock() - start))
                continue
            reply, ids = parse_reply(text, allowed)
            verdict = case.check(df, reply, ids)
            add(Result(case.id, run, ids, reply, verdict.products_ok, verdict.coverage_ok, verdict.note, None,
                       clock() - start))
    return results


def _share(correct: int, total: int) -> float | None:
    return round(correct / total, 3) if total else None


def summary(results: list[Result]) -> dict:
    products = sum(r.products_ok for r in results)
    checked = [r for r in results if r.coverage_ok is not None]
    covered = sum(bool(r.coverage_ok) for r in checked)
    return {"runs": len(results), "products_correct": products, "products_accuracy": _share(products, len(results)),
            "coverage_checked": len(checked), "coverage_correct": covered,
            "coverage_accuracy": _share(covered, len(checked)), "errors": sum(r.error is not None for r in results)}


def _mark(value: bool | None) -> str:
    return "-" if value is None else ("ok" if value else "WRONG")


def progress_line(done: int, total: int, r: Result) -> str:
    took = f"({r.seconds:.1f} s)" if r.seconds is not None else ""
    grade = (f"error {r.error}" if r.error
             else f"products {_mark(r.products_ok)}, coverage {_mark(r.coverage_ok)}")
    return f"[{done}/{total}] {r.case_id} #{r.run}: {grade} {took}".rstrip()


def format_table(results: list[Result]) -> str:
    rows = [("case", "run", "products", "coverage", "ids", "note")]
    rows += [(r.case_id, str(r.run), _mark(r.products_ok), _mark(r.coverage_ok), ",".join(r.ids) or "-",
              f"error: {r.error}" if r.error else r.note) for r in results]
    widths = [max(len(row[i]) for row in rows) for i in range(5)]
    return "\n".join("  ".join(cell.ljust(w) for cell, w in zip(row[:5], widths, strict=True)) + "  " + row[5]
                     for row in rows)
