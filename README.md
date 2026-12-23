# Professor Agent

A local, open source study tutor that lives on your desktop. It appears as a 2D or 3D avatar on top of your other apps, and you talk to it by voice to learn a language or any other subject.

[Leia em português](README.pt-BR.md)

> **Status:** the base is ready to use on Windows. The avatar, text chat with your own AI provider, voice, and conversation mode all work. You run it from the source code, in two terminals: see [Run it](#run-it). Lessons with memory come next, in the [roadmap](docs/roadmap.md).

## Why another AI avatar?

Most open source AI avatar projects are companions. Professor Agent is built to teach. The goal is a teacher that knows your level, corrects you without breaking the flow of the conversation, writes on a board when voice is not enough, and remembers what you studied last time. Today you can already talk to it about any subject, and the [roadmap](docs/roadmap.md) shows what comes next.

## What works now

- **Avatar overlay.** A VRM (3D) or PNGTuber-style (2D) character on top of any app. Clicks pass through everything except the avatar. Pick one of eight built-in teachers, such as Hoot, the owl mascot, or bring your own from VRoid Studio ([avatars](docs/avatars.md)).
- **Voice conversation** in Brazilian Portuguese and English, and you can interrupt it at any time. The teacher says both languages in the same voice, female or male ([voices](docs/voices.md)).
- **Bring your own AI provider.** OpenAI, Anthropic, Google Gemini, OpenRouter, Groq, and other OpenAI-compatible APIs.
- **Local speech.** Speech recognition and speech synthesis run on your computer. It needs an NVIDIA graphics card for now. Without one, you can still type your questions.
- **A demo without an API key.** `npm run demo` plays a scripted conversation with the real avatar and voice ([more](apps/desktop/README.md#demo)).

## Planned

- **Language practice.** Immersion conversations, corrections shown as cards on the side, answers adjusted to your level (CEFR A1 to C2).
- **Tutor mode for any subject**, with a board panel for notes, formulas, and code.
- **Progress memory** stored on your machine: sessions, new vocabulary, recurring mistakes.
- **Local LLMs**, such as Ollama and LM Studio.
- **A Windows installer**, for people who do not use a terminal.

## How it works

Two processes run on your machine:

| Part | Stack | Role |
|---|---|---|
| [`apps/desktop`](apps/desktop) | Electron, React, TypeScript | Overlay window, avatar rendering, microphone capture, settings |
| [`core`](core) | Python, FastAPI, Pipecat | Voice pipeline: voice activity detection, speech-to-text, LLM, text-to-speech |

They talk over a WebSocket on `localhost`. The reasons behind these choices are in [ADR 0001](docs/adr/0001-architecture-and-stack.md).

## Privacy

Your audio and transcripts stay on your computer. The only data that leaves it is what goes to the AI provider you configured, with your own API key.

## Run it

You need [Git](https://git-scm.com), [Node.js](https://nodejs.org) 22.12 or newer and [uv](https://docs.astral.sh/uv/). uv installs the right Python version for you. The app has two parts, so use two terminals.

```bash
git clone https://github.com/H1bertto/professor-agent.git
cd professor-agent
```

Start both terminals in this folder.

```bash
# Terminal 1: the Python core
cd core
uv sync --extra voice   # without an NVIDIA graphics card, just `uv sync`
uv run professor-core
```

```bash
# Terminal 2: the desktop app
cd apps/desktop
npm install
npm run dev
```

Then open **Settings and credits** in the tray menu, and add the API key of your AI provider. To talk by voice, turn it on in the same window. The first time, the core downloads about 2.4 GB of speech models.

To see it without an API key, run `npm run demo` in the second terminal instead of `npm run dev`.

Windows is the first target platform. Linux and macOS can work, but they are not tested yet. With WSL, the core can run inside it, but the desktop app must run on Windows: see [CONTRIBUTING.md](CONTRIBUTING.md#windows-and-wsl).

## Contributing

Ideas, bug reports, and pull requests are welcome, in English or Portuguese. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). The avatars and the speech models have their own licenses: see the [third-party notices](THIRD_PARTY_NOTICES.md).
