"""The voices that say Portuguese and English alike, from Supertonic 3, on this computer.

Kokoro has few Portuguese voices, and each changes its tone in English. These are one voice in
both languages, so a sentence that mixes them is said in one pass.
"""

from pathlib import Path
from typing import Any

import numpy as np

from professor_core.protocol import SpokenLanguage

# The app's names for the voices, and the names of their files.
BILINGUAL_VOICES = {
    name: name.upper() for name in ["f1", "f2", "f3", "f4", "f5", "m1", "m2", "m3", "m4", "m5"]
}
# More steps sound cleaner and take longer. 8 is the library's default.
STEPS = 8
SPEED = 1.05
# Faster than one per processor: 0.5 s for 2 s of speech on 12 processors, against 0.8 s.
THREADS = 4


class BilingualSpeech:
    """Speaks with Supertonic, at the sample rate the app plays."""

    def __init__(self, tts: Any, sample_rate: int) -> None:
        self._tts = tts
        self._sample_rate = sample_rate
        self._styles = {
            name: tts.get_voice_style(file_name) for name, file_name in BILINGUAL_VOICES.items()
        }

    @classmethod
    def load(cls, folder: Path, sample_rate: int) -> "BilingualSpeech":
        from supertonic import TTS

        # The core downloads the files itself, and checks them.
        tts = TTS(
            model="supertonic-3",
            model_dir=folder,
            auto_download=False,
            intra_op_num_threads=THREADS,
        )
        return cls(tts, sample_rate)

    def say(self, text: str, voice: str, lang: SpokenLanguage) -> np.ndarray:
        """Blocks while the model runs, so call it from a thread."""
        import soxr

        samples, _ = self._tts.synthesize(
            self._readable(text),
            voice_style=self._styles[voice],
            lang=lang,
            total_steps=STEPS,
            speed=SPEED,
        )
        return soxr.resample(
            np.asarray(samples[0], dtype=np.float32), self._tts.sample_rate, self._sample_rate
        )

    def _readable(self, text: str) -> str:
        """Without the characters the model does not know, such as symbols, which it refuses."""
        _, unknown = self._tts.model.text_processor.validate_text(text)
        return "".join(" " if letter in unknown else letter for letter in text)
