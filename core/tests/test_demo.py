import io
import wave
from types import SimpleNamespace
from typing import Any, ClassVar

import numpy as np
import pytest
from fastapi.testclient import TestClient

from professor_core import demo
from professor_core.app import create_app
from professor_core.demo import SCRIPT, Turn, answer_for
from professor_core.markup import EmotionChange, MarkupParser, TextPiece
from professor_core.speaking import SPEECH_SAMPLE_RATE, guess_language
from professor_core.speech_models import SpeechModels, VoiceEngine


@pytest.mark.parametrize("turn", SCRIPT, ids=lambda turn: turn.question)
def test_every_turn_is_heard_in_the_right_language_and_leaves_no_markup(turn: Turn) -> None:
    # The core guesses the language of a typed question, and speaks the answer in it.
    assert guess_language(turn.question) == turn.language
    parser = MarkupParser()
    events = [*parser.feed(turn.answer), *parser.finish()]
    assert isinstance(events[0], EmotionChange)
    text = "".join(event.text for event in events if isinstance(event, TextPiece))
    assert text.strip() and not set("[]<>") & set(text)


def test_answers_in_order_and_starts_over() -> None:
    def asked(count: int) -> list[dict[str, str]]:
        turns = [{"role": "user", "content": "?"}, {"role": "assistant", "content": "!"}]
        return [{"role": "system", "content": "s"}, *(turns * count)[:-1]]

    assert answer_for(asked(1)) == SCRIPT[0].answer
    assert answer_for(asked(2)) == SCRIPT[1].answer
    assert answer_for(asked(len(SCRIPT) + 1)) == SCRIPT[0].answer


def test_serves_the_script_and_streams_like_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(demo, "THINKING_S", 0)
    monkeypatch.setattr(demo, "WORD_S", 0)
    client = TestClient(create_app())

    assert client.get("/demo/script").json() == {"questions": [turn.question for turn in SCRIPT]}

    body = {"model": "demo", "messages": [{"role": "user", "content": "Oi"}], "stream": True}
    response = client.post("/demo/v1/chat/completions", json=body)
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text.endswith("data: [DONE]\n\n")
    assert '"content": "[happy] "' in response.text


def test_says_the_questions_once_voice_is_ready() -> None:
    engine = VoiceEngine()
    client = TestClient(create_app(voice=engine))
    assert client.get("/demo/questions/0.wav").status_code == 404

    class FakeKokoro:
        tokenizer = SimpleNamespace(phonemize=lambda text, lang: text)
        voices: ClassVar[list[str]] = []

        def create(self, text: str, voice: str, **_: Any) -> tuple[np.ndarray, int]:
            self.voices.append(voice)
            return np.full(2400, 0.5, dtype=np.float32), SPEECH_SAMPLE_RATE

    engine._models = SpeechModels(whisper=None, kokoro=FakeKokoro())
    # The turn where the student tries a sentence in English.
    response = client.get("/demo/questions/2.wav?voice=alex")
    assert response.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(response.content)) as wav:
        assert (wav.getnchannels(), wav.getframerate()) == (1, SPEECH_SAMPLE_RATE)
        assert wav.getnframes() > 4800
    # One voice for both languages, and never the teacher's.
    assert set(FakeKokoro.voices) == {"pm_alex"}
    assert client.get("/demo/questions/99.wav").status_code == 404


@pytest.mark.parametrize("header", ["Origin", "Sec-Fetch-Site"])
def test_refuses_web_pages(header: str) -> None:
    client = TestClient(create_app())
    headers = {header: "https://example.com"}
    assert client.get("/demo/script", headers=headers).status_code == 403
    assert client.get("/demo/questions/0.wav", headers=headers).status_code == 403
    assert client.post("/demo/v1/chat/completions", headers=headers, json={}).status_code == 403
