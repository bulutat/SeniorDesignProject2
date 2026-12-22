"""The clicking page for annotation sheets. Reviews are invented; no server or network is used."""

import io
import json

import pandas as pd
import pytest

from greenchoice.nlp.dataset import label_names, split_data
from greenchoice.nlp.label_tool import PAGE, LabelSheet, backup, handler_for
from greenchoice.nlp.labels import aspect_names, model_aspects, read_sheet
from greenchoice.nlp.pool import annotation_sheet

ASPECTS = ["durability", "energy", "service", "failure", "noise", "performance"]


def make_sheet(tmp_path, rows=3):
    pool = pd.DataFrame({"review_id": [f"r{n}" for n in range(rows)],
                         "product_id": "ty-1", "annotators": "A,B"})
    reviews = pd.DataFrame({"review_id": pool["review_id"],
                            "text": [f"çok temiz yıkıyor {n}" for n in range(rows)]})
    path = tmp_path / "etiketleme_A.csv"
    annotation_sheet(pool, reviews, "A").to_csv(path, index=False, encoding="utf-8-sig")
    return path


def read(path):
    return pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False).set_index("review_id")


def test_performance_is_labelled_but_not_learned():
    assert aspect_names() == ASPECTS
    assert "performance" not in model_aspects()
    gold = pd.DataFrame({"review_id": ["r0", "r0"], "split": "train",
                         "aspect": ["performance", "noise"], "polarity": ["neg", "pos"]})
    reviews = pd.DataFrame({"review_id": ["r0"], "product_id": "ty-1", "rating": 5, "date": None,
                            "text": ["sessiz ama temiz yıkamıyor"]})
    _, y = split_data(gold, reviews, "train")
    assert y.sum() == 1 and y[0, label_names().index("noise:pos")] == 1


def test_save_writes_the_cells_and_marks_the_row_done(tmp_path):
    path = make_sheet(tmp_path)
    sheet = LabelSheet(path)
    assert sheet.save("r1", {"performance": "pos", "noise": "pos,neg"}, "  kısa   süre ") == 1
    row = read(path).loc["r1"]
    assert (row["performance"], row["noise"], row["durability"]) == ("pos", "neg,pos", "")
    assert (row["checked"], row["note"]) == ("x", "kısa süre")
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")  # still opens right in Excel
    labels, counts = read_sheet(read(path).reset_index(), "A", path.name)  # what collect-labels reads
    assert counts["checked"] == 1 and set(labels["aspect"]) == {"noise", "performance"}


def test_a_review_saved_with_nothing_counts_as_no_aspect(tmp_path):
    path = make_sheet(tmp_path)
    LabelSheet(path).save("r0", {}, "")
    labels, _ = read_sheet(read(path).reset_index(), "A", path.name)
    assert labels["aspect"].isna().all() and list(labels["review_id"]) == ["r0"]


@pytest.mark.parametrize("cells, message", [({"failure": "pos"}, "yalnızca 'neg'"),
                                            ({"noise": "iyi"}, "bekleniyordu"),
                                            ({"price": "pos"}, "bilinmeyen")])
def test_wrong_values_are_refused_and_nothing_is_written(tmp_path, cells, message):
    path = make_sheet(tmp_path)
    before = path.read_bytes()
    with pytest.raises(ValueError, match=message):
        LabelSheet(path).save("r0", cells, "")
    assert path.read_bytes() == before


def test_unknown_review_and_old_sheet_are_refused(tmp_path):
    path = make_sheet(tmp_path)
    with pytest.raises(ValueError, match="yok"):
        LabelSheet(path).save("r9", {}, "")
    read(path).drop(columns="performance").reset_index().to_csv(path, index=False, encoding="utf-8-sig")
    with pytest.raises(ValueError, match="annotation-pool"):
        LabelSheet(path)


def test_backup_never_replaces_an_earlier_copy(tmp_path):
    path = make_sheet(tmp_path)
    first, second = backup(path), backup(path)
    assert (first.name, second.name) == ("etiketleme_A.yedek1.csv", "etiketleme_A.yedek2.csv")


def test_page_shows_only_the_text(tmp_path):
    payload = LabelSheet(make_sheet(tmp_path)).payload()
    assert set(payload["rows"][0]) == {"review_id", "text", "note", "checked", "cells"}
    assert [a["id"] for a in payload["aspects"]] == ASPECTS
    assert [a["neg_only"] for a in payload["aspects"]] == [a == "failure" for a in ASPECTS]
    assert "/api/save" in PAGE and "6 ay" in PAGE


def call(sheet, method, path, body=None, host="127.0.0.1:8765", kind="application/json"):
    """Runs the request handler on in-memory streams instead of a socket."""
    raw = json.dumps(body).encode() if body is not None else b""
    request = (f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nContent-Type: {kind}\r\n"
               f"Content-Length: {len(raw)}\r\n\r\n").encode() + raw

    class Fake:
        def makefile(self, mode, *args, **kwargs):
            return io.BytesIO(request) if "r" in mode else out

        def sendall(self, data):
            out.write(data)

    out = io.BytesIO()
    out.close = lambda: None
    handler_for(sheet, 8765)(Fake(), ("127.0.0.1", 1), None)
    head, _, data = out.getvalue().partition(b"\r\n\r\n")
    return int(head.split()[1]), data


def test_requests_from_another_site_are_refused(tmp_path):
    path = make_sheet(tmp_path)
    sheet = LabelSheet(path)
    assert call(sheet, "GET", "/api/sheet", host="evil.example:8765")[0] == 403
    assert call(sheet, "POST", "/api/save", {"review_id": "r0"}, kind="text/plain")[0] == 404
    assert read(path)["checked"].eq("").all()
    status, data = call(sheet, "POST", "/api/save", {"review_id": "r0", "cells": {"energy": "neg"}})
    assert status == 200 and json.loads(data) == {"done": 1}
    assert call(sheet, "POST", "/api/save", {"review_id": "r1", "cells": {"failure": "pos"}})[0] == 400
    assert read(path).loc["r0", "energy"] == "neg"
