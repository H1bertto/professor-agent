"""A scripted conversation, to show the app or record a video without an AI provider.

Only the words are scripted. The core serves them as an OpenAI-compatible provider of
its own, so everything else is the real app: the pipeline, the voice, the subtitles, and the
avatar. Edit `SCRIPT` to change the conversation, and restart the core.
"""

import asyncio
import io
import json
import wave
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse

from professor_core.protocol import VOICE_OFF, SpokenLanguage, TeacherVoice
from professor_core.speaking import (
    SPEECH_SAMPLE_RATE,
    Piece,
    SentenceSplitter,
    pcm_frames,
    render_sentence,
    voices_for,
)
from professor_core.speech_models import SpeechModels, VoiceEngine

# With the second or so the voice needs to start, long enough to see the avatar think.
THINKING_S = 0.8
# As quick as a good provider, so the speech never waits for the text.
WORD_S = 0.05


@dataclass(frozen=True)
class Turn:
    question: str
    # The language of the question, which is also the language of the answer outside its tags.
    language: SpokenLanguage
    # With the same markup the persona asks the model for. See persona.py.
    answer: str


SCRIPT = (
    Turn(
        "Oi, prof! Me ensina uma expressão em inglês que o pessoal usa de verdade?",
        "pt",
        "[happy] Bora! Já ouviu <en>a piece of cake</en>? É tipo o nosso mamão com açúcar, "
        "quando uma coisa é fácil demais. Por exemplo: <en>That test was a piece of cake!</en>",
    ),
    Turn(
        "Que legal! E dá pra usar no trabalho?",
        "pt",
        "[happy] Dá sim! Só que é informal, então usa mais com os colegas. "
        "Agora é com você: como é que você ia dizer que a entrevista foi moleza?",
    ),
    Turn(
        "Então eu digo... The interview was piece of cake?",
        "pt",
        "[surprised] Nossa, foi quase! Só faltou uma palavrinha ali no meio. "
        "Olha só: <en>The interview was a piece of cake.</en> Tenta de novo!",
    ),
    Turn(
        "The interview was a piece of cake!",
        "en",
        "[happy] Yes, that's it! You sounded so natural. So what else is a piece of cake for you?",
    ),
    Turn(
        "Cooking is a piece of cake! But English grammar? No way.",
        "en",
        "[happy] Well, you just used it perfectly, so your grammar is better than you think!",
    ),
    Turn(
        "Adorei a aula! Amanhã tem mais?",
        "pt",
        "[relaxed] Com certeza! Amanhã eu te ensino mais uma. Até lá, <en>have a great day!</en>",
    ),
)

# Another voice than the teacher's, so it is clear who speaks. It is the same in both languages.
STUDENT_VOICE = "m1"


def answer_for(messages: list[dict[str, Any]]) -> str:
    """The answer to the last question, whatever it says. After the last turn, it starts over."""
    asked = sum(1 for message in messages if message.get("role") == "user")
    return SCRIPT[(max(asked, 1) - 1) % len(SCRIPT)].answer


def refuse_browsers(request: Request) -> None:
    """As the WebSocket does, so no web page can make the core speak. Browsers always say where a
    request comes from, in one of these headers. The desktop and the core itself do not."""
    if "origin" in request.headers or "sec-fetch-site" in request.headers:
        raise HTTPException(403, "The demo is only for the desktop app.")


def demo_router(engine: VoiceEngine) -> APIRouter:
    router = APIRouter(prefix="/demo", dependencies=[Depends(refuse_browsers)])

    @router.get("/script")
    async def script() -> dict[str, list[str]]:
        """What the student says, for the desktop to type."""
        return {"questions": [turn.question for turn in SCRIPT]}

    @router.get("/questions/{index}.wav")
    async def question(index: int, voice: TeacherVoice = STUDENT_VOICE) -> Response:
        """The student's voice, for the desktop to play while it types the question."""
        if not 0 <= index < len(SCRIPT) or engine.models is None:
            raise HTTPException(404, "There is no such question, or voice is not ready.")
        wav = await asyncio.to_thread(say_question, engine.models, SCRIPT[index], voice)
        return Response(wav, media_type="audio/wav")

    @router.post("/v1/chat/completions")
    async def chat(request: Request) -> StreamingResponse:
        body = await request.json()
        answer = answer_for(body.get("messages", []))
        return StreamingResponse(
            _stream(answer, str(body.get("model"))), media_type="text/event-stream"
        )

    return router


def say_question(models: SpeechModels, turn: Turn, voice: TeacherVoice = STUDENT_VOICE) -> bytes:
    """The question as a WAV file. Blocks while the speech model runs."""
    config = VOICE_OFF.model_copy(update={"teacher_voice": voice})
    voices = voices_for(config, models.bilingual)
    splitter = SentenceSplitter()
    pieces = [Piece(text, lang) for text, lang in _by_language(turn)]
    sentences = [*splitter.feed(pieces), splitter.flush()]
    parts = [
        part
        for sentence in sentences
        for part in render_sentence(models.kokoro, sentence, "teacher", voices)
    ]
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SPEECH_SAMPLE_RATE)
        wav.writeframes(b"".join(frame for part in parts for frame in pcm_frames(part.samples)))
    return file.getvalue()


def _by_language(turn: Turn) -> list[tuple[str, SpokenLanguage]]:
    """A student who tries a sentence in English says it after an ellipsis."""
    before, dots, after = turn.question.partition("... ")
    return [(before + dots, turn.language), (after, "en")] if dots else [(before, turn.language)]


async def _stream(answer: str, model: str) -> AsyncIterator[str]:
    def chunk(delta: dict[str, str], finish_reason: str | None) -> str:
        choice = {"index": 0, "delta": delta, "finish_reason": finish_reason}
        data = {
            "id": "demo",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": model,
            "choices": [choice],
        }
        return f"data: {json.dumps(data)}\n\n"

    await asyncio.sleep(THINKING_S)
    for word in answer.split(" "):
        yield chunk({"content": f"{word} "}, None)
        await asyncio.sleep(WORD_S)
    yield chunk({}, "stop")
    yield "data: [DONE]\n\n"
