"""fetch-reviews end to end with the real PoliteClient over a fake session: robots.txt is obeyed,
the old review file is kept as a copy, nothing is added twice. No network."""

import pandas as pd
import pytest
from test_crawl_trendyol import Response, Session
from test_trendyol_reviews import html, item

from greenchoice.collect.http import PoliteClient
from greenchoice.pipeline import fetch_trendyol_reviews, main

ROBOTS = """User-agent: *
Disallow: /*/*-p-*/yorum-yap
Disallow: /*/*-p-*/saticilar
Disallow: /sr?
"""
TY = "https://www.trendyol.com"


def files(tmp_path):
    products = tmp_path / "products.csv"
    pd.DataFrame([
        {"product_id": "ty-1", "source": "trendyol", "url": f"{TY}/beko/a-p-1", "category": "washing_machine"},
        {"product_id": "ty-2", "source": "trendyol", "url": f"{TY}/beko/b-p-2", "category": "washing_machine"},
        {"product_id": "ty-3", "source": "trendyol", "url": f"{TY}/beko/c-p-3", "category": "washing_machine"},
        {"product_id": "hb-X", "source": "hepsiburada", "url": "https://www.hepsiburada.com/x-pm-X",
         "category": "refrigerator"},
    ]).to_csv(products, index=False)
    reviews = tmp_path / "reviews.csv"
    pd.DataFrame([{"review_id": "ty-100", "product_id": "ty-1", "rating": 5, "text": "Kaydedilen sayfadan.",
                   "date": "2026-11-01", "truncated": False, "site_aspects": ""}]).to_csv(reviews, index=False)
    return products, reviews


def client(tmp_path, robots=ROBOTS):
    session = Session({
        f"{TY}/robots.txt": Response(200, robots),
        f"{TY}/beko/a-p-1/yorumlar": Response(200, html([item(100), item(101)])),
        f"{TY}/beko/b-p-2/yorumlar": Response(200, html([item(200), item(201, rate=1)])),
        f"{TY}/beko/c-p-3/yorumlar": Response(200, html([])),
    })
    return session, PoliteClient(min_delay_s=0, cache_dir=tmp_path / "cache", session=session)


def test_reads_only_trendyol_products_without_reviews_and_keeps_the_old_file(tmp_path):
    products, reviews = files(tmp_path)
    session, polite = client(tmp_path)
    report = fetch_trendyol_reviews(products, reviews, client=polite)
    pages = [u for u in session.calls if not u.endswith("robots.txt")]
    assert pages == [f"{TY}/beko/b-p-2/yorumlar", f"{TY}/beko/c-p-3/yorumlar"]
    table = pd.read_csv(reviews, dtype=str)
    assert table["review_id"].tolist() == ["ty-100", "ty-200", "ty-201"]
    assert table["review_source"].tolist() == ["saved_page", "photo", "photo"]
    assert report["added"] == 2 and report["products_still_without_reviews"] == 1
    assert pd.read_csv(tmp_path / "reviews.onceki.csv")["review_id"].tolist() == ["ty-100"]


def test_all_products_adds_only_reviews_not_already_known(tmp_path):
    products, reviews = files(tmp_path)
    _, polite = client(tmp_path)
    report = fetch_trendyol_reviews(products, reviews, all_products=True, client=polite)
    ids = pd.read_csv(reviews, dtype=str)["review_id"].tolist()
    assert ids == ["ty-100", "ty-101", "ty-200", "ty-201"] and report["already_known"] == 1


def test_a_disallowed_review_page_is_reported_not_requested(tmp_path):
    products, reviews = files(tmp_path)
    session, polite = client(tmp_path, robots="User-agent: *\nDisallow: /*/yorumlar\n")
    report = fetch_trendyol_reviews(products, reviews, client=polite)
    assert session.calls == [f"{TY}/robots.txt"]
    assert set(report["failed"]) == {"ty-2", "ty-3"} and report["added"] == 0


def test_cli_prints_the_report(tmp_path, capsys, monkeypatch):
    products, reviews = files(tmp_path)
    _, polite = client(tmp_path)
    monkeypatch.setattr("greenchoice.pipeline.PoliteClient", lambda: polite)
    main(["fetch-reviews", "--products", str(products), "--reviews", str(reviews)])
    assert '"added": 2' in capsys.readouterr().out


def test_cli_turns_a_missing_products_file_into_a_message(tmp_path):
    with pytest.raises(SystemExit, match="yok.csv"):
        main(["fetch-reviews", "--products", str(tmp_path / "yok.csv"), "--reviews", str(tmp_path / "r.csv")])
