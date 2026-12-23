"""A scripted conversation, to show the app or record a video without an AI provider.

Only the teacher's words are scripted. The core serves them as an OpenAI-compatible provider of
its own, so everything else is the real app: the pipeline, the voice, the subtitles, and the
avatar. Edit `SCRIPT` to change the conversation, and restart the core.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from professor_core.protocol import SpokenLanguage

# Long enough to see the avatar think, and short enough for a video.
THINKING_S = 1.8
# Faster than the speech, so it never waits, but close enough for the expressions to match it.
WORD_S = 0.18


@dataclass(frozen=True)
class Turn:
    question: str
    # The language of the question, which is also the language of the answer outside its tags.
    language: SpokenLanguage
    # With the same markup the persona asks the model for. See persona.py.
    answer: str


SCRIPT = (
    Turn(
        "Oi! Me ensina uma expressão nova em inglês?",
        "pt",
        "[happy] Claro! Que tal <en>piece of cake</en>? Ao pé da letra, é um pedaço de bolo. "
        "[relaxed] Mas a gente usa para dizer que algo é muito fácil. "
        "Por exemplo: <en>The test was a piece of cake!</en>",
    ),
    Turn(
        "Que legal! Posso usar isso no trabalho?",
        "pt",
        "[happy] Pode, sim! É informal, mas combina com uma conversa entre colegas: "
        "<en>Don't worry, this task is a piece of cake.</en> "
        "Agora é a sua vez. Como você diria que a entrevista foi muito fácil?",
    ),
    Turn(
        "É assim? The interview was piece of cake!",
        "pt",
        "[surprised] Quase perfeito! Só faltou uma palavrinha antes de <en>piece</en>. "
        "[happy] O certo é: <en>The interview was a piece of cake!</en> Tenta de novo?",
    ),
    Turn(
        "The interview was a piece of cake!",
        "en",
        "[happy] Perfect! That sounds very natural. "
        "Now tell me, what else is a piece of cake for you?",
    ),
    Turn(
        "Learning English with you is a piece of cake!",
        "en",
        "[surprised] Oh, that is so kind! "
        "[happy] You see? You are already using it like a native speaker.",
    ),
    Turn(
        "Obrigado! Até amanhã!",
        "pt",
        "[happy] Eu que agradeço! Hoje você aprendeu a usar <en>piece of cake</en>. "
        "[relaxed] Continue praticando, e <en>see you tomorrow!</en>",
    ),
)


def answer_for(messages: list[dict[str, Any]]) -> str:
    """The answer to the last question, whatever it says. After the last turn, it starts over."""
    asked = sum(1 for message in messages if message.get("role") == "user")
    return SCRIPT[(max(asked, 1) - 1) % len(SCRIPT)].answer


def demo_router() -> APIRouter:
    router = APIRouter(prefix="/demo")

    @router.get("/script")
    async def script() -> dict[str, list[str]]:
        """What the student says, for the desktop to type."""
        return {"questions": [turn.question for turn in SCRIPT]}

    @router.post("/v1/chat/completions")
    async def chat(request: Request) -> StreamingResponse:
        body = await request.json()
        answer = answer_for(body.get("messages", []))
        return StreamingResponse(
            _stream(answer, str(body.get("model"))), media_type="text/event-stream"
        )

    return router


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
