import asyncio
from types import SimpleNamespace
from typing import Any, get_args

import numpy as np
import pytest
from voice_fakes import FakeKokoro

from professor_core.bilingual import BILINGUAL_VOICES, BilingualSpeech
from professor_core.markup import TextPiece
from professor_core.protocol import (
    VOICE_OFF,
    AudioKind,
    CoreMessage,
    NativeVoice,
    SpeechEnd,
    SpeechSegment,
    SpeechStart,
    TeacherVoice,
    decode_audio,
)
from professor_core.speaking import (
    FRAME_SAMPLES,
    HISS_WINDOW,
    KOKORO_TEACHER_VOICES,
    NATIVE_ENGLISH_VOICE,
    NATIVE_VOICES,
    SPEECH_SAMPLE_RATE,
    TEACHER_VOICE,
    Piece,
    SentenceSplitter,
    Speaker,
    Voices,
    guess_language,
    pcm_frames,
    render_sentence,
    voices_for,
    with_even_pause,
    without_final_hiss,
)


def texts(sentences: list[list[Piece]]) -> list[str]:
    return ["".join(piece.text for piece in sentence) for sentence in sentences]


def test_hands_out_whole_sentences_as_the_text_streams() -> None:
    splitter = SentenceSplitter()
    text = "Essa é uma boa pergunta! Usamos since em inglês. O resto"
    sentences: list[list[Piece]] = []
    for letter in text:
        sentences += splitter.feed([Piece(letter, "pt")])

    assert texts(sentences) == ["Essa é uma boa pergunta! ", "Usamos since em inglês. "]
    assert texts([splitter.flush()]) == ["O resto"]


def test_a_short_sentence_is_said_with_the_next_one() -> None:
    splitter = SentenceSplitter()
    assert splitter.feed([Piece("Claro! ", "pt")]) == []
    assert texts(splitter.feed([Piece("Usamos since aqui. ", "pt")])) == [
        "Claro! Usamos since aqui. "
    ]
    # It does not wait for ever.
    splitter.feed([Piece("Tchau!", "pt")])
    assert texts([splitter.flush()]) == ["Tchau!"]


def test_sentences_that_go_out_together_keep_a_pause_between_them() -> None:
    kokoro = FakeKokoro()
    parts = render_sentence(kokoro, [Piece("Claro! Usamos since aqui. ", "pt")], "teacher")
    assert [part.text for part in parts] == ["Claro!", "Usamos since aqui."]


def test_cuts_the_hiss_after_a_vowel_only() -> None:
    time = np.arange(SPEECH_SAMPLE_RATE // 2) / SPEECH_SAMPLE_RATE
    vowel = (0.3 * np.sin(2 * np.pi * 200 * time)).astype(np.float32)
    hiss = (0.05 * np.sin(2 * np.pi * 6000 * time[:2400])).astype(np.float32)
    said = np.concatenate([vowel, hiss])

    assert abs(len(without_final_hiss(said, "bˈɔɾæ!")) - len(vowel)) <= HISS_WINDOW
    assert len(without_final_hiss(said, "nˈɔsʊs livɾʊs.")) == len(said)
    assert len(without_final_hiss(vowel, "bˈɔɾæ!")) == len(vowel)


def test_an_even_pause_replaces_the_silence_around_the_speech() -> None:
    speech = np.full(SPEECH_SAMPLE_RATE, 0.5, dtype=np.float32)
    silence = np.zeros(SPEECH_SAMPLE_RATE, dtype=np.float32)
    said = np.concatenate([silence, speech, silence])

    def seconds(text: str) -> float:
        return round(len(with_even_pause(said, text)) / SPEECH_SAMPLE_RATE, 1)

    assert seconds("Claro!") == 1.4
    assert seconds("Por exemplo:") == 1.1
    assert seconds("Usamos") == 1.1
    assert len(with_even_pause(silence, "...")) == len(silence)


def test_keeps_numbers_and_languages_together() -> None:
    splitter = SentenceSplitter()
    sentences = splitter.feed(
        [
            Piece("Custa 3.5 reais e se diz ", "pt"),
            Piece("three point five", "en"),
            Piece(". Ok", "pt"),
        ]
    )
    assert texts(sentences) == ["Custa 3.5 reais e se diz three point five. "]
    assert [piece.lang for piece in sentences[0]] == ["pt", "en", "pt"]


def test_the_first_sentence_can_stop_at_a_long_first_clause() -> None:
    splitter = SentenceSplitter()
    assert splitter.feed([Piece("Em inglês, usamos", "pt")]) == []
    first = splitter.feed([Piece(" o present perfect com since, e o passado com", "pt")])
    assert texts(first) == ["Em inglês, usamos o present perfect com since, "]
    # Only the first sentence stops at commas.
    assert splitter.feed([Piece(" ago, veja", "pt")]) == []


def test_drops_a_leftover_without_words() -> None:
    splitter = SentenceSplitter()
    splitter.feed([Piece("Essa foi uma ótima pergunta! ", "pt")])
    splitter.feed([Piece(" ", "pt")])
    assert splitter.flush() == []


def test_the_teachers_voice_renders_a_mixed_sentence_in_one_pass() -> None:
    kokoro = FakeKokoro()
    sentence = [Piece("Usamos ", "pt"), Piece("since", "en"), Piece(" aqui.", "pt")]

    parts = render_sentence(kokoro, sentence, "teacher")

    assert kokoro.calls == [
        {
            "text": "<pt-br:Usamos> <en-us:since> <pt-br:aqui.>",
            "voice": TEACHER_VOICE,
            "lang": "en-us",
            "is_phonemes": True,
        }
    ]
    assert [(part.text, part.lang) for part in parts] == [("Usamos since aqui.", "pt")]


def test_words_that_stream_one_by_one_are_pronounced_together() -> None:
    kokoro = FakeKokoro()
    words = ["Agora ", "é ", "com ", "você."]
    render_sentence(kokoro, [Piece(word, "pt") for word in words], "teacher")
    assert [call["text"] for call in kokoro.calls] == ["<pt-br:Agora é com você.>"]


def test_an_accented_letter_alone_is_not_read_as_its_name() -> None:
    kokoro = FakeKokoro()
    kokoro.tokenizer = SimpleNamespace(phonemize=lambda text, lang: "ˌɛaɡˈudʊ, sˈiŋ")
    render_sentence(kokoro, [Piece("É, sim", "pt")], "teacher")
    assert [call["text"] for call in kokoro.calls] == ["ˈɛ, sˈiŋ"]


def test_the_native_voice_says_longer_english_runs() -> None:
    kokoro = FakeKokoro()
    sentence = [
        Piece("Em inglês dizemos ", "pt"),
        Piece("I have been living here", "en"),
        Piece(".", "pt"),
    ]

    parts = render_sentence(kokoro, sentence, "native")

    assert [(call["text"], call["voice"], call["lang"]) for call in kokoro.calls] == [
        ("<pt-br:Em inglês dizemos>", TEACHER_VOICE, "en-us"),
        ("I have been living here", NATIVE_ENGLISH_VOICE, "en-us"),
    ]
    assert [(part.text, part.lang) for part in parts] == [
        ("Em inglês dizemos", "pt"),
        ("I have been living here", "en"),
    ]


def test_the_native_voice_leaves_single_english_words_to_the_teacher() -> None:
    kokoro = FakeKokoro()
    sentence = [Piece("Usamos ", "pt"), Piece("since", "en"), Piece(" aqui.", "pt")]

    parts = render_sentence(kokoro, sentence, "native")

    # One pass, as in the teacher's voice, so the Portuguese around the word keeps its pace.
    assert [(call["text"], call["voice"]) for call in kokoro.calls] == [
        ("<pt-br:Usamos> <en-us:since> <pt-br:aqui.>", TEACHER_VOICE)
    ]
    assert [(part.text, part.lang) for part in parts] == [("Usamos since aqui.", "pt")]


def test_the_native_voice_says_a_whole_english_sentence_however_short() -> None:
    kokoro = FakeKokoro()

    parts = render_sentence(kokoro, [Piece("Great job!", "en")], "native")

    assert [(call["text"], call["voice"]) for call in kokoro.calls] == [
        ("Great job!", NATIVE_ENGLISH_VOICE)
    ]
    assert [(part.text, part.lang) for part in parts] == [("Great job!", "en")]


def test_a_space_between_two_english_spans_is_kept() -> None:
    sentence = [
        Piece("since", "en"),
        Piece(" ", "pt"),
        Piece("for", "en"),
        Piece(" são diferentes.", "pt"),
    ]

    native = FakeKokoro()
    parts = render_sentence(native, sentence, "native")
    assert [call["text"] for call in native.calls] == ["<en-us:since for> <pt-br:são diferentes.>"]
    assert [part.text for part in parts] == ["since for são diferentes."]

    teacher = FakeKokoro()
    parts = render_sentence(teacher, sentence, "teacher")
    assert [part.text for part in parts] == ["since for são diferentes."]


def test_speaks_with_the_chosen_voices() -> None:
    sentence = [Piece("Em inglês dizemos ", "pt"), Piece("I have been living here", "en")]
    voices = Voices(teacher="pm_alex", native="am_michael")

    teacher = FakeKokoro()
    render_sentence(teacher, sentence, "teacher", voices)
    assert [call["voice"] for call in teacher.calls] == ["pm_alex"]

    native = FakeKokoro()
    render_sentence(native, sentence, "native", voices)
    assert [call["voice"] for call in native.calls] == ["pm_alex", "am_michael"]


def bilingual_speech() -> tuple[BilingualSpeech, list[dict[str, Any]]]:
    calls: list[dict[str, Any]] = []

    class FakeSupertonic:
        sample_rate = 44_100
        model = SimpleNamespace(
            text_processor=SimpleNamespace(
                validate_text=lambda text: ("→" not in text, [c for c in "→" if c in text])
            )
        )

        def get_voice_style(self, name: str) -> str:
            return name

        def synthesize(self, text: str, **options: Any) -> tuple[np.ndarray, np.ndarray]:
            calls.append({"text": text, **options})
            return np.full((1, 44_100), 0.5, dtype=np.float32), np.array([1.0])

    return BilingualSpeech(FakeSupertonic(), SPEECH_SAMPLE_RATE), calls


def test_a_bilingual_voice_says_a_mixed_sentence_in_one_pass() -> None:
    speech, calls = bilingual_speech()
    voices = voices_for(VOICE_OFF.model_copy(update={"teacher_voice": "f3"}), speech)
    sentence = [Piece("Usamos → ", "pt"), Piece("a piece of cake", "en"), Piece(" aqui.", "pt")]

    parts = render_sentence(FakeKokoro(), sentence, "teacher", voices)

    # The model refuses characters it does not know, so they are left out of the speech only.
    assert [(call["text"], call["voice_style"], call["lang"]) for call in calls] == [
        ("Usamos   a piece of cake aqui.", "F3", "pt")
    ]
    assert [part.text for part in parts] == ["Usamos → a piece of cake aqui."]
    # One second of speech at the rate the app plays, and the pause after it.
    assert abs(len(parts[0].samples) / SPEECH_SAMPLE_RATE - 1.4) < 0.05

    render_sentence(FakeKokoro(), [Piece("Great job!", "en")], "teacher", voices)
    assert calls[-1]["lang"] == "en"


def test_a_bilingual_voice_can_still_leave_english_to_a_native_one() -> None:
    speech, calls = bilingual_speech()
    kokoro = FakeKokoro()
    voices = voices_for(VOICE_OFF.model_copy(update={"teacher_voice": "m2"}), speech)
    sentence = [Piece("Em inglês dizemos ", "pt"), Piece("I have been living here", "en")]
    render_sentence(kokoro, sentence, "native", voices)
    assert [call["voice_style"] for call in calls] == ["M2"]
    assert [call["voice"] for call in kokoro.calls] == [NATIVE_ENGLISH_VOICE]


def test_every_voice_in_the_protocol_exists() -> None:
    assert {*KOKORO_TEACHER_VOICES, *BILINGUAL_VOICES} == set(get_args(TeacherVoice))
    assert set(NATIVE_VOICES) == set(get_args(NativeVoice))
    config = VOICE_OFF.model_copy(update={"teacher_voice": "alex", "native_voice": "puck"})
    assert voices_for(config) == Voices(teacher="pm_alex", native="am_puck")


def test_sends_speech_as_short_16_bit_frames() -> None:
    frames = pcm_frames(np.array([0.5, -2.0] + [0.0] * FRAME_SAMPLES, dtype=np.float32))
    assert [len(frame) for frame in frames] == [FRAME_SAMPLES * 2, 4]
    assert np.frombuffer(frames[0][:4], dtype="<i2").tolist() == [16383, -32767]


class Wire:
    """Everything the speaker sends, messages and audio, in order."""

    def __init__(self) -> None:
        self.sent: list[Any] = []

    async def send(self, message: CoreMessage) -> None:
        self.sent.append(message)

    async def send_audio(self, frame: bytes) -> None:
        self.sent.append(decode_audio(frame))

    def kinds(self) -> list[str]:
        return [item.type if hasattr(item, "type") else "audio" for item in self.sent]


def speaker(wire: Wire, kokoro: FakeKokoro, english_voice: str = "teacher") -> Speaker:
    return Speaker(
        "q1",
        kokoro,
        main_language="pt",
        english_voice=english_voice,  # type: ignore[arg-type]
        send=wire.send,
        send_audio=wire.send_audio,
    )


@pytest.mark.anyio
async def test_speaks_each_sentence_with_its_subtitle_first() -> None:
    wire = Wire()
    voice = speaker(wire, FakeKokoro())
    voice.add([TextPiece("Essa é uma boa pergunta! Usamos ", None), TextPiece("since", "en")])
    voice.add([TextPiece(".", None)])
    voice.finish()
    await voice.done()

    kinds = wire.kinds()
    assert kinds[0] == "speech.start"
    assert kinds[-1] == "speech.end"
    segments = [item for item in wire.sent if isinstance(item, SpeechSegment)]
    assert [(s.index, s.text, s.lang) for s in segments] == [
        (0, "Essa é uma boa pergunta!", "pt"),
        (1, "Usamos since.", "pt"),
    ]
    # Audio follows the segment it belongs to.
    assert kinds.index("audio") > kinds.index("speech.segment")
    assert all(item[0] == AudioKind.SPEECH for item in wire.sent if isinstance(item, tuple))
    assert wire.sent[0] == SpeechStart(id="q1", sample_rate=24_000)
    assert wire.sent[-1] == SpeechEnd(id="q1", reason="complete")
    assert voice.first_audio_at is not None


@pytest.mark.anyio
async def test_stops_speaking_when_interrupted() -> None:
    wire = Wire()
    voice = speaker(wire, FakeKokoro())
    voice.add([TextPiece("Primeira frase. Segunda frase. ", None)])
    await asyncio.sleep(0.05)
    voice.stop()
    await voice.done()
    sent_before = len(wire.sent)
    await asyncio.sleep(0.05)

    assert wire.sent[-1] == SpeechEnd(id="q1", reason="cancelled")
    assert len(wire.sent) == sent_before


@pytest.mark.anyio
async def test_says_nothing_for_an_empty_answer() -> None:
    wire = Wire()
    voice = speaker(wire, FakeKokoro())
    voice.finish()
    await voice.done()
    assert wire.sent == []


def test_guesses_the_language_of_a_typed_question() -> None:
    assert guess_language("Qual a diferença entre since e for?") == "pt"
    assert guess_language("What is the difference between since and for?") == "en"
    assert guess_language("since?") is None
