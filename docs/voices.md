# Voices

The teacher speaks on your computer, with [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) (OpenRAIL-M) or [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0). Supertonic's license forbids some uses, such as passing its speech off as a person's: if you publish a recording, say that the voice is generated. This guide shows how to change the voice, and how to add another one to the app.

Voice needs the core's `voice` extra and an NVIDIA graphics card: see [`core/README.md`](../core/README.md#voice).

## Change the voice

Open the settings window (tray menu > **Settings and credits**), and turn voice on. With **Speak the answers** on, you can choose:

- **Teacher's voice:** who speaks Portuguese, and also English unless you choose a native voice.
- **English words in the answers:** in the teacher's voice, or in a native English voice, which says English phrases and whole sentences. With F1 to F5 and M1 to M5, keep the teacher's voice, so one person says everything.
- **Native English voice:** who that is.

| Setting                                             | Voices                                                                                         |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Teacher's voice, the same in Portuguese and English | **F3** (female, the default), M1 (male, recommended), F1, F2, F4, F5 (female), M2 to M5 (male) |
| Teacher's voice, with another tone in English       | Dora (female), Alex (male)                                                                     |
| Native English voice                                | **Heart** (female, the default), Bella (female), Michael, Fenrir, Puck, Adam (male)            |

The voice and the avatar are separate settings. Professora goes with F3, and Professor goes with M1: see [avatars](avatars.md).

## Downloads

You do not download voices one by one. The first time you turn voice on, the core downloads about 2.4 GB of speech models, and all 54 Kokoro voices come in one of those files, `kokoro-v1.0/voices-v1.0.bin`. It goes to `~/.local/share/professor-agent/models`, or to the folder in `PROFESSOR_CORE_MODELS`.

The ten bilingual voices are in the `supertonic-3` folder.

The settings offer eight of Kokoro's. To use another one, add it to the app as below.

## Listen to a voice

To hear the bilingual voices, play the [demo](../apps/desktop/README.md#demo) with them, in `apps/desktop`. It does not change your settings:

```bash
npm run demo -- --teacher=f1 --student=m3
```

For the other voices, Kokoro lists [every voice, with a quality grade](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md). The first letter of the name is the language and the second is `f` for female or `m` for male: `pf_dora` is a Portuguese female voice, and `af_nicole` is an American one.

Turn voice on in the app once, so the models are there. Then, from the root of the repository:

```bash
uv run --project core --extra voice python spikes/voice-choices/generate.py --voice af_nicole
```

It writes a WAV file to `spikes/voice-choices/output`. A Portuguese voice says the whole answer, as the teacher. Any other voice says the English phrase, after Dora. Without `--voice`, the script renders the eight Kokoro voices the app offers.

## Add a Kokoro voice to the app

The name must be in four files. This example adds `af_nicole` as a native English voice. For a teacher's voice, use `TeacherVoice`, and `KOKORO_TEACHER_VOICES` in the core and `TEACHER_VOICES` and `TEACHER_VOICE_NAMES` in the desktop.

1. [`core/src/professor_core/protocol.py`](../core/src/professor_core/protocol.py): add `"nicole"` to `NativeVoice`.
2. [`core/src/professor_core/speaking.py`](../core/src/professor_core/speaking.py): add `"nicole": "af_nicole"` to `NATIVE_VOICES`.
3. [`apps/desktop/src/shared/core-protocol.ts`](../apps/desktop/src/shared/core-protocol.ts): add `'nicole'` to `NATIVE_VOICES`.
4. [`apps/desktop/src/renderer/src/settings-form.ts`](../apps/desktop/src/renderer/src/settings-form.ts): add `nicole: 'Nicole (female)'` to `NATIVE_VOICE_NAMES`.

Then add it to the list in [`protocol.md`](protocol.md) and to the table above, and run the checks of the core and the desktop. They fail when one of the first two files, or one of the last two, misses the voice. Restart the core and the app to use it.

A Kokoro teacher's voice must be a Portuguese one (`pf_` or `pm_`), because it reads Portuguese. Kokoro has three: Dora, Alex, and `pm_santa`, a Santa Claus character.

## Change the default voice

Change `teacherVoice` or `nativeVoice` in `DEFAULT_VOICE`, in [`apps/desktop/src/main/settings.ts`](../apps/desktop/src/main/settings.ts). It applies to new installs. Who already saved the settings keeps their voice.

## What is not supported yet

- **Voices from outside Kokoro and Supertonic**, such as cloned voices or other voice packs. The app has no import for them. Do not replace `voices-v1.0.bin`: when its size changes, the core downloads the original again.
- **Other languages.** The teacher speaks Brazilian Portuguese and English, although Supertonic and Kokoro also speak Spanish, French, Italian, Japanese, and others.
