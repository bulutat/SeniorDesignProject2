"""Chat assistant (decision 25): quick actions from our own data, free questions through a fake
LLM. No network, no API key."""

import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from greenchoice.api.main import create_app
from greenchoice.chat.answer import SYSTEM, context_products, context_table, parse_reply
from greenchoice.chat.llm import GeminiClient, LlmError, LlmHealth, RateLimiter
from greenchoice.config import ChatSettings, chat_settings


class FakeLlm:
    def __init__(self, text='{"reply": "Bunu öneririm.", "product_ids": []}', error=None, check_error=None):
        self.text, self.error, self.check_error = text, error, check_error
        self.calls, self.checks = [], 0

    def check(self) -> None:
        self.checks += 1
        if self.check_error:
            raise self.check_error

    def generate(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.error:
            raise self.error
        return self.text


@pytest.fixture
def make_client(sample_db):
    path, _ = sample_db

    def make(llm=None, limit=10):
        settings = ChatSettings(api_key="k" if llm else None, model="gemini-test", max_per_minute=limit,
                                timeout_s=5.0)
        return TestClient(create_app(path, llm=llm, chat=settings))

    return make


def ids(res):
    return [p["id"] for p in res.json()["products"]]


# ---- quick actions: our data, no LLM ---------------------------------------------------------

def test_quick_actions_work_without_any_key(make_client):
    client = make_client()
    assert client.get("/api/chat/status").json() == {"state": "no_key", "reason": None, "model": None}
    for action in ("energy", "rating", "value", "class_a", "under_15000", "rating_48"):
        res = client.post("/api/chat", json={"action": action, "category": "refrigerator"})
        assert res.status_code == 200, action
        body = res.json()
        assert body["source"] == "data" and body["action"] == action and len(body["products"]) <= 3
        assert all(p["category"] == "refrigerator" for p in body["products"])


def test_energy_action_ranks_by_the_energy_criterion(make_client, sample_db):
    from greenchoice import db

    path, _ = sample_db
    scores = db.read_table("scores", path).set_index("product_id")
    feats = db.read_table("product_features", path)
    fridges = feats[feats["category"] == "refrigerator"]["product_id"]
    energy = {pid: json.loads(scores.loc[pid, "sub_scores_json"])["energy_efficiency"] for pid in fridges}
    best = max(energy.values())
    first = ids(make_client().post("/api/chat", json={"action": "energy", "category": "refrigerator"}))[0]
    assert energy[first] == best


def test_value_action_prefers_score_per_lira_among_the_better_half(make_client):
    body = make_client().post("/api/chat", json={"action": "value", "category": "washing_machine"}).json()
    assert body["products"]
    scores = [p["score"] for p in body["products"]]
    per_lira = [p["score"] / p["price_tl"] for p in body["products"]]
    assert per_lira == sorted(per_lira, reverse=True) and min(scores) > 0


def test_compare_action_returns_two_products_and_asks_to_compare(make_client):
    body = make_client().post("/api/chat", json={"action": "compare", "category": "refrigerator"}).json()
    assert len(body["products"]) == 2 and body["compare"] is True


def test_filters_respect_their_condition(make_client):
    client = make_client()
    cheap = client.post("/api/chat", json={"action": "under_15000", "category": "washing_machine"}).json()
    assert cheap["products"] and all(p["price_tl"] <= 15000 for p in cheap["products"])
    class_a = client.post("/api/chat", json={"action": "class_a", "category": "washing_machine"}).json()
    assert class_a["products"] and all(p["energy_class"] == "A" for p in class_a["products"])


def test_rating_actions_ignore_products_with_few_ratings():
    from greenchoice.chat.quick import pick

    df = pd.DataFrame([
        {"product_id": "few", "rating_avg": 5.0, "review_rating_avg": None, "rating_count": 3, "score": 90.0},
        {"product_id": "many", "rating_avg": 4.9, "review_rating_avg": None, "rating_count": 400, "score": 60.0},
        {"product_id": "ok", "rating_avg": 4.5, "review_rating_avg": None, "rating_count": 50, "score": 80.0},
        {"product_id": "reviews", "rating_avg": None, "review_rating_avg": 4.85, "rating_count": 12, "score": 70.0},
    ])
    assert pick(df, "rating") == ["many", "reviews", "ok"]
    assert pick(df, "rating_48") == ["reviews", "many"]  # 4.8+ only, then by score


# ---- request validation ------------------------------------------------------------------------

@pytest.mark.parametrize("body", [{}, {"action": "energy", "message": "x"}, {"message": "   "},
                                  {"message": "x" * 501}, {"action": "nope"}])
def test_exactly_one_of_action_or_a_short_message(make_client, body):
    assert make_client(FakeLlm()).post("/api/chat", json=body).status_code == 422


def test_unknown_category_is_404(make_client):
    assert make_client().post("/api/chat", json={"action": "energy", "category": "toaster"}).status_code == 404


# ---- free questions through the LLM ----------------------------------------------------------

def test_free_question_without_a_key_is_503_with_a_clear_reason(make_client):
    res = make_client().post("/api/chat", json={"message": "Hangisi sessiz?", "category": "refrigerator"})
    assert res.status_code == 503 and "GEMINI_API_KEY" in res.json()["detail"]


def test_llm_answer_keeps_only_products_from_our_table(make_client):
    llm = FakeLlm(json.dumps({"reply": "İkisi de iyi.", "product_ids": ["s-rf-01", "uydurma-99"]}))
    res = make_client(llm).post("/api/chat", json={"message": "Sessiz buzdolabı?", "category": "refrigerator"})
    body = res.json()
    assert res.status_code == 200 and body["source"] == "llm" and body["reply"] == "İkisi de iyi."
    assert ids(res) == ["s-rf-01"]
    system, user = llm.calls[0]
    assert "s-rf-01" in user and "Sessiz buzdolabı?" in user and "only" in system.lower()


def test_the_model_gets_the_coverage_of_the_category_it_answers_about(make_client, sample_db):
    from greenchoice.chat.answer import coverage_line

    llm = FakeLlm()
    make_client(llm).post("/api/chat", json={"message": "En sessiz hangisi?", "category": "washing_machine"})
    washers = _scored_sample(sample_db).query("category == 'washing_machine'")
    _, user = llm.calls[0]
    assert coverage_line(washers) in user and "s-rf-01" not in user


def test_reply_language_follows_the_interface(make_client):
    llm = FakeLlm()
    make_client(llm).post("/api/chat?lang=de", json={"message": "Welcher ist leise?"})
    assert "German" in llm.calls[0][0]


@pytest.mark.parametrize(("kind", "status"), [("timeout", 504), ("rate_limited", 429), ("auth", 502),
                                              ("unavailable", 502)])
def test_llm_errors_become_clear_statuses(make_client, kind, status):
    res = make_client(FakeLlm(error=LlmError(kind, "x"))).post("/api/chat", json={"message": "Merhaba"})
    assert res.status_code == status


def test_rate_limit_protects_the_free_quota(make_client):
    client = make_client(FakeLlm(), limit=2)
    codes = [client.post("/api/chat", json={"message": "Merhaba"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_quick_actions_do_not_use_the_llm_or_its_quota(make_client):
    llm = FakeLlm()
    client = make_client(llm, limit=1)
    for _ in range(3):
        assert client.post("/api/chat", json={"action": "energy"}).status_code == 200
    assert llm.calls == [] and client.post("/api/chat", json={"message": "Merhaba"}).status_code == 200


# ---- pieces --------------------------------------------------------------------------------------

def test_parse_reply_handles_fenced_json_and_plain_text():
    fenced = '```json\n{"reply": "Tamam", "product_ids": ["a", "b", "c", "d", "x"]}\n```'
    assert parse_reply(fenced, {"a", "b", "c", "d"}) == ("Tamam", ["a", "b", "c"])
    assert parse_reply("Düz metin cevap.", {"a"}) == ("Düz metin cevap.", [])
    assert parse_reply('{"reply": 5}', {"a"}) == ('{"reply": 5}', [])


def test_context_puts_products_named_in_the_question_first(sample_db):
    from greenchoice import db

    path, _ = sample_db
    feats = db.read_table("product_features", path)
    scores = db.read_table("scores", path).set_index("product_id")
    df = feats.join(scores[["score", "label", "sub_scores_json"]], on="product_id")
    brand = df.sort_values("score").iloc[0]["brand"]
    picked = context_products(df, f"{brand} nasıl?", limit=3)
    assert picked.iloc[0]["brand"] == brand and len(picked) == 3


def _scored_sample(sample_db):
    from greenchoice import db

    path, _ = sample_db
    feats = db.read_table("product_features", path)
    scores = db.read_table("scores", path).set_index("product_id")
    return feats.join(scores[["score", "label", "sub_scores_json"]], on="product_id")


def test_the_model_sees_the_whole_category_not_only_the_best_scored(sample_db):
    # On 19.12.2026 the cheapest-lifetime fridges were in the top 20 by score only by luck.
    one = _scored_sample(sample_db).iloc[[0]]
    df = pd.concat([one.assign(product_id=f"p{i}", score=float(i)) for i in range(210)], ignore_index=True)
    assert len(context_products(df, "en düşük ömür boyu maliyet")) == 210


def test_table_gives_capacity_and_noise_and_marks_missing_values(sample_db):
    table = context_table(_scored_sample(sample_db)).splitlines()
    header = [c.strip() for c in table[0].split("|")]
    assert "capacity" in header and "noise_db" in header
    rows = {line.split(" | ")[0]: dict(zip(header, (c.strip() for c in line.split("|")), strict=True))
            for line in table[1:]}
    assert rows["s-rf-01"]["capacity"] == "480" and rows["s-rf-01"]["noise_db"] == "35"
    assert rows["s-wm-06"]["noise_db"] == "-"  # unknown, so the model can say we do not have it


def test_rules_forbid_answering_another_question_and_changing_names():
    rules = SYSTEM.lower()
    assert "not in the table" in rules and "do not answer a different question" in rules
    assert "exactly as" in rules and "model code" in rules


class Transport:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, url, body, headers, timeout):
        self.calls.append((url, json.loads(body) if body is not None else None, headers, timeout))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


OK = (200, json.dumps({"candidates": [{"content": {"parts": [{"text": "mer"}, {"text": "haba"}]}}]}).encode())


def test_gemini_request_shape_and_answer():
    transport = Transport(OK)
    client = GeminiClient("SECRET", "gemini-test", 7.0, transport=transport, sleep=lambda s: None)
    assert client.generate("kurallar", "soru") == "merhaba"
    url, body, headers, timeout = transport.calls[0]
    assert url.endswith("/models/gemini-test:generateContent") and "SECRET" not in url
    assert headers["x-goog-api-key"] == "SECRET" and timeout == 7.0
    assert body["systemInstruction"]["parts"][0]["text"] == "kurallar"
    assert body["contents"][0]["parts"][0]["text"] == "soru"
    # Gemini 3 thinks at "medium" by default, which took over 20 s; thinking also counts against
    # the output limit, so a low limit could cut the answer off.
    assert body["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "LOW"}
    assert body["generationConfig"]["temperature"] == 0  # the same table and question give the same answer
    assert body["generationConfig"]["maxOutputTokens"] >= 2048


def test_thought_parts_never_reach_the_answer():
    raw = json.dumps({"candidates": [{"content": {"parts": [
        {"text": "önce düşüneyim...", "thought": True}, {"text": '{"reply": "Bunu öneririm."}'}]}}]}).encode()
    client = GeminiClient("k", "m", 5.0, transport=Transport((200, raw)))
    assert client.generate("s", "u") == '{"reply": "Bunu öneririm."}'


def test_gemini_retries_once_on_a_busy_server_then_gives_up():
    waits = []
    busy = (503, b'{"error": {"message": "overloaded"}}')
    client = GeminiClient("k", "m", 5.0, transport=Transport(busy, OK), sleep=waits.append)
    assert client.generate("s", "u") == "merhaba" and len(waits) == 1
    client = GeminiClient("k", "m", 5.0, transport=Transport(busy, busy), sleep=waits.append)
    with pytest.raises(LlmError) as err:
        client.generate("s", "u")
    assert err.value.kind == "unavailable"


@pytest.mark.parametrize(("answer", "kind"), [((401, b"{}"), "auth"), ((403, b"{}"), "auth"), ((404, b"{}"), "model"),
                                              ((400, b"{}"), "bad_request"), (TimeoutError(), "timeout"),
                                              ((200, b'{"candidates": []}'), "empty"), ((200, b"not json"), "empty")])
def test_gemini_errors_are_typed_and_never_carry_the_key(answer, kind):
    client = GeminiClient("SECRET", "m", 5.0, transport=Transport(answer, answer), sleep=lambda s: None)
    with pytest.raises(LlmError) as err:
        client.generate("s", "u")
    assert err.value.kind == kind and "SECRET" not in str(err.value)


def test_rate_limiter_window_slides():
    now = [0.0]
    limiter = RateLimiter(2, clock=lambda: now[0])
    assert [limiter.allow(), limiter.allow(), limiter.allow()] == [True, True, False]
    now[0] = 61.0
    assert limiter.allow()


def test_settings_are_read_once_and_checked(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert chat_settings().api_key is None and chat_settings().model == "gemini-3.5-flash-lite"
    monkeypatch.setenv("GEMINI_API_KEY", "  abc  ")
    monkeypatch.setenv("GEMINI_MAX_PER_MINUTE", "5")
    settings = chat_settings()
    assert (settings.api_key, settings.max_per_minute) == ("abc", 5)
    monkeypatch.setenv("GEMINI_MAX_PER_MINUTE", "çok")
    with pytest.raises(ValueError, match="GEMINI_MAX_PER_MINUTE"):
        chat_settings()
    monkeypatch.setenv("GEMINI_MAX_PER_MINUTE", "5")
    monkeypatch.setenv("GEMINI_MODEL", "gemini/../x")
    with pytest.raises(ValueError, match="GEMINI_MODEL"):
        chat_settings()



# ---- online / offline: is Google really reachable with this key? -------------------------------

def test_status_is_online_only_after_google_accepts_the_key(make_client):
    llm = FakeLlm()
    status = make_client(llm).get("/api/chat/status").json()
    assert status == {"state": "online", "reason": None, "model": "gemini-test"} and llm.checks == 1


@pytest.mark.parametrize("kind", ["auth", "model", "unavailable", "timeout"])
def test_a_rejected_key_or_no_connection_shows_offline_and_keeps_quick_actions(make_client, kind):
    llm = FakeLlm(check_error=LlmError(kind, "x"))
    client = make_client(llm)
    assert client.get("/api/chat/status").json() == {"state": "offline", "reason": kind,
                                                     "model": "gemini-test"}
    res = client.post("/api/chat", json={"message": "Merhaba"})
    assert res.status_code == 503 and "çevrimdışı" in res.json()["detail"] and llm.calls == []
    assert client.post("/api/chat", json={"action": "energy"}).status_code == 200


def test_a_failed_answer_turns_the_badge_offline_and_a_good_one_back_online(make_client):
    llm = FakeLlm(error=LlmError("unavailable", "x"))
    client = make_client(llm)
    assert client.post("/api/chat", json={"message": "Merhaba"}).status_code == 502
    assert client.get("/api/chat/status").json()["state"] == "offline"
    assert llm.checks == 1  # the failed answer itself was the evidence; no extra call to Google


def test_a_bad_question_does_not_make_the_assistant_offline(make_client):
    client = make_client(FakeLlm(error=LlmError("empty", "x")))
    assert client.post("/api/chat", json={"message": "Merhaba"}).status_code == 502
    assert client.get("/api/chat/status").json()["state"] == "online"


def test_health_is_cached_and_rechecked_after_its_time():
    now, results = [0.0], [LlmError("unavailable", "x"), None, None]

    def check():
        result = results.pop(0)
        if result:
            raise result

    health = LlmHealth(check, clock=lambda: now[0], ok_ttl=300, fail_ttl=60)
    assert health.status() == "unavailable" and health.status() == "unavailable"  # one check
    now[0] = 61.0
    assert health.status() is None and len(results) == 1
    now[0] = 300.0
    assert health.status() is None and len(results) == 1  # still within ok_ttl
    health.record(LlmError("auth", "x"))
    assert health.status() == "auth"
    health.record(None)
    assert health.status() is None


def test_gemini_check_reads_the_model_without_generating_and_hides_the_key():
    transport = Transport((200, b'{"name": "models/m"}'))
    GeminiClient("SECRET", "m", 20.0, transport=transport).check()
    url, body, headers, timeout = transport.calls[0]
    assert url.endswith("/models/m") and body is None and headers["x-goog-api-key"] == "SECRET"
    assert "SECRET" not in url and timeout <= 5


@pytest.mark.parametrize(("answer", "kind"), [((401, b""), "auth"), ((403, b""), "auth"),
                                              ((404, b""), "model"), (ConnectionError(), "unavailable"),
                                              (TimeoutError(), "timeout")])
def test_gemini_check_errors_are_typed(answer, kind):
    with pytest.raises(LlmError) as err:
        GeminiClient("SECRET", "m", 5.0, transport=Transport(answer)).check()
    assert err.value.kind == kind and "SECRET" not in str(err.value)


def test_one_slow_answer_does_not_make_the_assistant_offline(make_client):
    client = make_client(FakeLlm(error=LlmError("timeout", "x")))
    assert client.post("/api/chat", json={"message": "Merhaba"}).status_code == 504
    assert client.get("/api/chat/status").json()["state"] == "online"
    assert client.post("/api/chat", json={"message": "Tekrar"}).status_code == 504  # tried again, not 503
