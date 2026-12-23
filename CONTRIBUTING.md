# Contributing to Professor Agent

Thanks for your interest. The base of the project works, and the [roadmap](docs/roadmap.md) shows what comes next. You can help by trying the app, reporting bugs, suggesting ideas, or sending a pull request.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Repository layout

```text
apps/desktop/   Electron + React + TypeScript app (overlay, avatar, microphone, settings)
core/           Python voice pipeline and local WebSocket server
docs/           Guides, roadmap, and architecture decision records (ADRs)
spikes/         Short experiments that answer one technical question
```

## Setup

You need Node.js 22.12 or newer and [uv](https://docs.astral.sh/uv/). The [README](README.md#run-it) shows how to run the app. These are the checks, which CI also runs. Start each block at the root of the repository.

```bash
# Python core
cd core
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

```bash
# Desktop app
cd apps/desktop
npm install
npm run lint
npm run format:check
npm run typecheck
npm test
npx electron-vite build
```

### Windows and WSL

The overlay window has to run on Windows to appear on top of Windows apps. If you work inside WSL, you can run the Python core in WSL (CUDA works there) and run the desktop app from a clone on the Windows side.

## Dependencies

Dependabot reports known vulnerabilities on GitHub. To check them on your computer, from the root of the repository:

```bash
(cd apps/desktop && npm audit)
(cd core && uv audit --locked)
```

`uv audit` is still experimental, and it says so when it runs. It exits with an error when it finds a vulnerability, even one that has no fixed version yet.

The `overrides` in [`apps/desktop/package.json`](apps/desktop/package.json) exist because electron-builder 26 asks for vulnerable versions of `tar`, `minimatch`, `plist`, and `semver`. The `minimatch` and `semver` ones match only the vulnerable ranges, because older packages in the tree need the old `minimatch` API. When electron-builder 27 is stable, remove the overrides it no longer needs, and check with `npm audit`.

## Issues

- Search the existing issues first.
- Use the issue templates. For bugs, include your OS, the app version or commit, and the AI provider you use.
- Never paste API keys in issues or logs.
- Issues in English or Portuguese are both fine.

## Pull requests

1. Open an issue first for anything bigger than a small fix, so we can agree on the approach.
2. Create a branch from `main`, for example `feat/avatar-hit-test` or `fix/ws-reconnect`.
3. Keep each pull request focused on one change.
4. Add or update tests for the behavior you change.
5. Make sure lint, type checks, and tests pass for every part you touched.
6. Update the docs in the same pull request when behavior changes.

### Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):

```text
feat(core): add sentence splitter for streaming TTS
fix(desktop): keep click-through when the avatar is hidden
docs: explain the provider settings
```

Common types: `feat`, `fix`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`. The scope is usually `core`, `desktop`, or `spikes`.

## Architecture decisions

Significant technical decisions are recorded as ADRs in [`docs/adr`](docs/adr). If your change alters one of them, add a new ADR that explains what changed and why.

## Code and docs language

Code, comments, commit messages, and docs are written in English. The app's own text is in English for now, and a Brazilian Portuguese translation is welcome. The README has a [Portuguese version](README.pt-BR.md): when you change one, change the other.
