# ADR 0006: Voices that say Portuguese and English alike

- **Status:** accepted
- **Date:** 2026-12-23
- **Changes:** section 3 of [ADR 0004](0004-voice-with-a-hotkey.md), and the choice of voices in [ADR 0005](0005-conversation-mode.md)

## Context

The teacher mixes Portuguese and English in one answer. With Kokoro there were two ways to say it, and neither sounded like one person:

- the Portuguese voice says the English words too, but its tone changes in English;
- a native English voice takes over for the English parts, so a second person seems to speak.

Kokoro also has only three Portuguese voices, and its default one, Dora, sounded robotic to the maintainer.

## Decisions

### 1. Supertonic 3 for the teacher's voice, next to Kokoro

[Supertonic 3](https://huggingface.co/Supertone/supertonic-3) says Portuguese and English in the same voice, in one pass. It runs on the CPU with ONNX Runtime, as Kokoro does, so the GPU stays with Whisper. On the maintainer's computer, 2 seconds of speech took about 0.5 seconds with 4 threads, and longer with one thread per processor.

The settings offer its ten voices, F1 to F5 and M1 to M5. F3 is the default and M1 is the recommended male voice. In a comparison over the script of the demo, Whisper understood every word of both, and they were among the most varied in intonation. The maintainer then confirmed them by ear.

Kokoro stays for Dora, Alex, and the native English voices. Who already saved the settings keeps their voice.

### 2. Words of one language are said together

The answer streams a word or less at a time. The core used to turn each of those pieces into phonemes on its own, so every word came out stressed, and "é" became the name of the letter, "e agudo". It now joins the pieces of one language first.

### 3. Even pauses

A short sentence, such as "Claro!", waits for the next one, and they go out together. Alone, it ended before the next sentence was ready, which left a long silence. The core cuts the silence around each part, and adds its own: 0.4 seconds after a sentence, and less after a comma or a colon.

## Consequences

- The first download grows by 400 MB, to about 2.4 GB. The files are pinned and checked by SHA-256, like the others.
- Supertonic's weights are under OpenRAIL-M, which is not an open source license: it forbids some uses, such as passing generated speech off as a person's. The code stays MIT, and the weights are downloaded, not shipped. See [third-party notices](../../THIRD_PARTY_NOTICES.md#speech-models).
- Supertonic refuses characters it does not know, so the core leaves them out of the speech. They still show in the bubble.
- Supertonic speaks other languages too, which makes it easier to teach more of them later.
