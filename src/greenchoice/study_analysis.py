"""Results of the user study, by the analysis plan written before the first session
(docs/kullanici-calismasi.md): one value per participant and condition, S against A.

`greenchoice study-report` reads sonuclar_A.csv, sonuclar_B.csv and sonuclar_F.csv (Google Form); trial sessions are never read.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, wilcoxon

from greenchoice.study import COLUMNS, ITEMS

TASKS = {"anlama": "anlama_dogru", "eminlik": "eminlik"}
PER_PERSON = 8  # tasks in one finished session
PER_PERSON_FORM = 4  # the online form is shorter (study_form.py)


def read_results(folder: Path) -> pd.DataFrame:
    paths = [p for p in (folder / f"sonuclar_{w}.csv" for w in "ABF") if p.exists()]
    if not paths:
        raise ValueError(f"{folder}: sonuclar_A.csv, sonuclar_B.csv veya sonuclar_F.csv yok; henüz oturum yapılmamış")
    form = paths[-1].name == "sonuclar_F.csv"
    if form and len(paths) > 1:
        raise ValueError("form cevapları (sonuclar_F.csv) ile oturum cevapları birlikte analiz edilmez: soruları farklı")
    tables = []
    for path in paths:
        table = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        if list(table.columns) != COLUMNS:
            raise ValueError(f"{path.name}: kolonlar beklendiği gibi değil")
        tables.append(table)
    rows = pd.concat(tables, ignore_index=True)
    if rows.empty:
        raise ValueError("sonuç tablolarında katılımcı yok")
    odd = rows["katilimci"].value_counts().loc[lambda n: n != (PER_PERSON_FORM if form else PER_PERSON)]
    if len(odd):
        raise ValueError(f"görev sayısı {PER_PERSON_FORM if form else PER_PERSON} olmayan katılımcı: {sorted(odd.index)}")
    numbers = ["eminlik", "anlama_dogru", "sira", *ITEMS]
    rows[numbers] = rows[numbers].apply(pd.to_numeric)
    return rows


def compare(s: pd.Series, a: pd.Series) -> dict:
    """Paired S and A values, one per participant. r is the matched-pairs rank-biserial correlation
    (-1 to 1, positive when A is higher); people without a difference are left out of the test."""
    def spread(x: pd.Series) -> dict:
        return {"median": float(x.median()), "q1": float(x.quantile(0.25)), "q3": float(x.quantile(0.75)),
                "mean": round(float(x.mean()), 3)}

    diff = (a - s).round(9)
    moved = diff[diff != 0]
    out = {"n": len(diff), "S": spread(s), "A": spread(a), "higher_in_A": int((diff > 0).sum()),
           "higher_in_S": int((diff < 0).sum()), "p": None, "r": None}
    if len(moved):
        ranks = rankdata(moved.abs())
        out["r"] = round(float((ranks * np.sign(moved)).sum() / ranks.sum()), 3)
        out["p"] = float(wilcoxon(moved).pvalue)
    return out


def holm(p: dict[str, float | None]) -> dict[str, float | None]:
    known = sorted((v, k) for k, v in p.items() if v is not None)
    out, highest = dict.fromkeys(p), 0.0
    for i, (value, key) in enumerate(known):
        highest = max(highest, min(1.0, value * (len(p) - i)))
        out[key] = highest
    return out


def analyse(rows: pd.DataFrame) -> dict:
    means = rows.groupby(["katilimci", "kosul"])[[*TASKS.values(), *ITEMS]].mean().unstack("kosul")
    # the short form leaves some questions out: only what was asked is analysed
    asked = {name: column for name, column in {**TASKS, **{k: k for k in ITEMS}}.items() if rows[column].notna().any()}
    measures = {name: compare(means[column]["S"], means[column]["A"]) for name, column in asked.items()}
    corrected = holm({k: measures[k]["p"] for k in ITEMS if k in asked})  # the statements are tested together
    for key, value in corrected.items():
        measures[key]["p_holm"] = value
    first = rows[rows["sira"] == 1].drop_duplicates("katilimci").set_index("katilimci")["kosul"]
    order = {f"first_{c}": {"n": int((first == c).sum()),
                            **{name: {k: round(float(means[column][k][first == c].mean()), 3) for k in "SA"}
                               for name, column in asked.items()}}
             for c in "SA" if (first == c).any()}
    people = rows.drop_duplicates("katilimci")
    return {"participants": len(people), "measures": measures, "by_order": order,
            "preference": people["tercih"].value_counts().to_dict(),
            "ages": people["yas_araligi"].value_counts().to_dict(),
            "bought_recently": people["beyaz_esya"].value_counts().to_dict(),
            "open_answers": {c: int((people[c] != "").sum()) for c in ("acik_1", "acik_2")}}


def write_report(folder: Path) -> dict:
    report = analyse(read_results(folder))
    (folder / "analiz.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    table = pd.DataFrame([{"olcum": k, "madde": ITEMS.get(k, ""), "n": m["n"], "S_ortanca": m["S"]["median"],
                           "S_q1": m["S"]["q1"], "S_q3": m["S"]["q3"], "A_ortanca": m["A"]["median"],
                           "A_q1": m["A"]["q1"], "A_q3": m["A"]["q3"], "p": m["p"], "p_holm": m.get("p_holm"),
                           "r": m["r"]} for k, m in report["measures"].items()])
    table.to_csv(folder / "analiz.csv", index=False, encoding="utf-8-sig")
    return report
