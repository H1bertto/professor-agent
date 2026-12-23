import pytest
from fastapi.testclient import TestClient

from professor_core import demo
from professor_core.app import create_app
from professor_core.demo import SCRIPT, Turn, answer_for
from professor_core.markup import EmotionChange, MarkupParser, TextPiece
from professor_core.speaking import guess_language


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
