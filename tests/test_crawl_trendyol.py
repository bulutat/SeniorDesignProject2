"""crawl-trendyol end to end with the real PoliteClient over a fake session: robots.txt is read
and obeyed, pages are cached, and the output feeds select-candidates. No network."""

import pandas as pd
import pytest
import requests
from test_trendyol_listing import html, product

from greenchoice.collect.http import PoliteClient
from greenchoice.collect.trendyol_listing import page_url
from greenchoice.pipeline import crawl_trendyol, main, select_candidates

# The rules of the real file (2026-12-17) that touch these addresses.
ROBOTS = """User-agent: *
User-agent: Googlebot
Disallow: /*?q=
Disallow: /*?sst=
Disallow: /*&sst=
Disallow: /sr?
Disallow: /sr/
Disallow: */*-x-b*-a*-v*
Disallow: /*-x-*-a*-v*?pi=
Allow: /*-x-b*-c*-a*-v*
User-agent: ia_archiver
Disallow: /
"""
FRIDGES = "/buzdolabi-x-c103623"
WASHERS = "/camasir-makinesi-x-c103625"


class Response:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)


class Session:
    def __init__(self, pages):
        self.pages, self.calls, self.headers = pages, [], {}

    def get(self, url, timeout=None, **kwargs):
        self.calls.append(url)
        return self.pages.get(url, Response(404))


def shop(tmp_path, robots=ROBOTS):
    washers = [product(i, f"WGA2520{i}TR 10 kg Çamaşır Makinesi", brand="Bosch", rating=(4.5, 100 - i))
               for i in range(1, 4)]
    fridge = product(9, "KGN55CWE0N No Frost Buzdolabı", brand="Bosch", price=47025.0,
                     cat=(1271, "Buzdolabı"), rating=(4.6, 1197), energy="E")
    session = Session({
        "https://www.trendyol.com/robots.txt": Response(200, robots),
        page_url(WASHERS, 1): Response(200, html(washers[:2], total=3)),
        page_url(WASHERS, 2): Response(200, html(washers[2:], total=3, page_index=2)),
        page_url(FRIDGES, 1): Response(200, html([fridge, washers[0]])),
    })
    return session, PoliteClient(min_delay_s=0, cache_dir=tmp_path / "cache", session=session)


def test_crawls_both_categories_politely_and_writes_one_candidate_table(tmp_path):
    session, client = shop(tmp_path)
    out = tmp_path / "adaylar.csv"
    report = crawl_trendyol(None, out, max_pages=10, client=client)
    pages = [u for u in session.calls if not u.endswith("robots.txt")]
    assert pages == [page_url(FRIDGES, 1), page_url(WASHERS, 1), page_url(WASHERS, 2)]
    assert report["candidates"] == 4 and report["by_category"] == {"washing_machine": 3, "refrigerator": 1}
    table = pd.read_csv(out)
    assert table.loc[table["category"] == "washing_machine", "rating_count"].tolist() == [99, 98, 97]

    crawl_trendyol(["washing_machine"], out, max_pages=10, client=client)  # second run: from the cache
    assert len([u for u in session.calls if not u.endswith("robots.txt")]) == 3


def test_output_feeds_select_candidates(tmp_path):
    _, client = shop(tmp_path)
    candidates, existing, chosen = tmp_path / "adaylar.csv", tmp_path / "pilot.csv", tmp_path / "secilen.csv"
    crawl_trendyol(None, candidates, max_pages=10, client=client)
    pd.DataFrame([{"product_id": "ty-1", "category": "washing_machine", "brand": "Bosch",
                   "model_code": "WGA25201TR"}]).to_csv(existing, index=False)
    report = select_candidates(candidates, None, existing, chosen, target=3, brand_cap=12, min_ratings=30)
    assert report["washing_machine"] == {"have": 1, "need": 2, "chosen": 2, "shortfall": 0}
    assert report["refrigerator"] == {"have": 0, "need": 3, "chosen": 1, "shortfall": 2}
    picked = pd.read_csv(chosen).groupby("category")["product_id"].apply(sorted).to_dict()
    assert picked == {"washing_machine": ["ty-2", "ty-3"], "refrigerator": ["ty-9"]}


def test_a_page_the_site_disallows_is_never_requested(tmp_path):
    session, client = shop(tmp_path, robots="User-agent: *\nDisallow: /*-x-c103625")
    with pytest.raises(PermissionError, match="robots.txt"):
        crawl_trendyol(["washing_machine"], tmp_path / "x.csv", max_pages=10, client=client)
    assert session.calls == ["https://www.trendyol.com/robots.txt"]


def test_unknown_category_is_refused(tmp_path):
    with pytest.raises(ValueError, match="dishwasher"):
        crawl_trendyol(["dishwasher"], tmp_path / "x.csv", max_pages=1, client=object())


def test_cli_turns_errors_into_a_message(tmp_path, capsys):
    with pytest.raises(SystemExit, match="dishwasher"):
        main(["crawl-trendyol", "--category", "dishwasher", "--out", str(tmp_path / "x.csv")])
