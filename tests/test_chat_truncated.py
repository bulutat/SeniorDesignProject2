"""A reply cut off at the output limit is an error, never half a JSON shown to the user (decision 25).

19.12.2026 eval-chat: 3 of 21 answers stopped mid-JSON (finishReason MAX_TOKENS; thought tokens
count against maxOutputTokens, ai.google.dev/gemini-api/docs/thinking). Fake transport, no network.
"""

import json

from fastapi.testclient import TestClient

from greenchoice.api.main import create_app
from greenchoice.chat.llm import MAX_OUTPUT_TOKENS, GeminiClient, LlmError, LlmHealth
from greenchoice.config import ChatSettings


def answer(finish: str, text: str = '{"reply": "Gürültü verisi olan 28 üründen 10 tanesi pay') -> tuple[int, bytes]:
    body = {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}]}
    return 200, json.dumps(body).encode()


def client_for(*answers):
    queue = list(answers)
    return GeminiClient("SECRET", "gemini-test", 5.0, transport=lambda url, body, headers, timeout: queue.pop(0),
                        sleep=lambda s: None)


def test_a_reply_cut_at_the_output_limit_is_a_truncated_error():
    try:
        client_for(answer("MAX_TOKENS")).generate("kurallar", "soru")
    except LlmError as exc:
        assert exc.kind == "truncated" and "SECRET" not in str(exc)
    else:
        raise AssertionError("a cut-off reply must not be returned")


def test_a_finished_reply_is_returned_as_before():
    assert client_for(answer("STOP", '{"reply": "Tamam", "product_ids": []}')).generate("k", "s").startswith("{")


def test_the_output_limit_leaves_room_for_thinking():
    assert MAX_OUTPUT_TOKENS >= 4096  # 2048 was not enough for 3 of 21 answers on 19.12.2026


class CutOff:
    def check(self) -> None:
        pass

    def generate(self, system: str, user: str) -> str:
        raise LlmError("truncated", "cevap yarıda kesildi")


def test_the_api_says_the_answer_was_cut_off_and_stays_online(sample_db):
    settings = ChatSettings(api_key="k", model="gemini-test", max_per_minute=10, timeout_s=5.0)
    app = TestClient(create_app(sample_db[0], llm=CutOff(), chat=settings))
    res = app.post("/api/chat", json={"message": "En sessiz hangisi?", "category": "refrigerator"})
    assert res.status_code == 502 and "yarıda kesildi" in res.json()["detail"]
    assert app.get("/api/chat/status").json()["state"] == "online"


def test_a_truncated_answer_does_not_make_the_assistant_offline():
    health = LlmHealth(lambda: None)
    health.record(LlmError("truncated", "x"))
    assert health.status() is None
