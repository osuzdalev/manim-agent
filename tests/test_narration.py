"""Test the optional voice workflow with deterministic PCM, no model files."""

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
sys.path.insert(0, str(SKILL / "scripts"))
import narrate


class Guide:
    def get_voices(self):
        return ["af_heart", "bf_emma"]

    def create(self, text, voice, speed, lang):
        t = np.arange(6000) / 24000
        return np.sin(2 * np.pi * 440 * t), 24000


class BassGuide(Guide):
    def get_voices(self):
        return ["bass"]

    def create(self, text, voice, speed, lang):
        if (voice, lang) != ("bass", "en-gb"):
            raise AssertionError("Wrong language or preset")
        t = np.arange(6000) / 24000
        return 0.45 * np.sin(2 * np.pi * 74 * t) + 0.24 * np.sin(2 * np.pi * 148 * t), 24000


class NarrationTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.source = Path(self.home.name) / "Example.json"
        self.out = self.source.parent / "voice"
        self.source.write_text(
            json.dumps({"duration": 2, "lines": [[0, 0.5, "[Quiet piano]"], [1, 1.9, "A test."]]})
        )

    def tearDown(self):
        self.home.cleanup()

    def test_exact_alignment_brackets_and_no_overwrite(self):
        f = narrate.narrate(self.source, self.out, Guide(), "af_heart", 1.0)
        with wave.open(str(f)) as audio:
            self.assertEqual(audio.getnframes(), 48000)
            self.assertEqual(audio.getframerate(), 24000)
            pcm = np.frombuffer(audio.readframes(48000), dtype="<i2")
        self.assertFalse(pcm[:24000].any())
        self.assertTrue(pcm[24000:30000].any())
        self.assertFalse(pcm[30000:].any())
        self.assertEqual(len(json.loads(f.with_suffix(".json").read_text())["timing"]), 1)
        original = f.read_bytes()
        with self.assertRaises(ValueError):
            narrate.narrate(self.source, self.out, Guide(), "bf_emma", 1.0)
        self.assertEqual(f.read_bytes(), original)

    def test_rejects_rushed_cues_and_unsupported_voices(self):
        for voice in ["invalid", "af_heart"]:
            self.source.write_text(json.dumps({"duration": 2, "lines": [[0, 0.01, "Too brief."]]}))
            with self.assertRaises(ValueError):
                narrate.narrate(self.source, self.out, Guide(), voice, 1.0)
            self.assertFalse(self.out.exists())

    def test_bass_is_aligned_has_headroom_and_leaves_music_gaps_alone(self):
        path = narrate.narrate(self.source, self.out, BassGuide(), "bass", 0.96)
        with wave.open(str(path)) as audio:
            self.assertEqual(
                (audio.getframerate(), audio.getnchannels(), audio.getnframes()), (24000, 1, 48000)
            )
            raw = np.frombuffer(audio.readframes(48000), dtype="<i2") / 32768
        self.assertFalse(raw[:24000].any())
        self.assertFalse(raw[30000:].any())
        self.assertLess(float(np.max(np.abs(raw))), 0.8)
        self.assertGreater(float(np.std(raw)), 0.03)
        self.assertEqual(json.loads(path.with_suffix(".json").read_text())["voice"], "bass")

    def test_bass_pitch_setting_precedes_the_vocoder_and_compensates_duration(self):
        voice = narrate.BassVoice.__new__(narrate.BassVoice)
        self.assertAlmostEqual(sum(weight for _, weight in voice.weights), 1)
        self.assertLess(voice.pitch_ratio, 0.8)
        voice.engine = mock.Mock()
        voice.engine.create_timed.return_value = (np.ones(2300, dtype=np.float32), 24000, [])
        voice.style = np.array([1.0])
        out, rate = voice.create("One.", "bass", 0.96, "en-gb")
        self.assertEqual((len(out), rate), (2500, 24000))
        self.assertAlmostEqual(voice.engine.create_timed.call_args.kwargs["speed"], 0.96 * 25 / 23)
        with self.assertRaises(ValueError):
            voice.create("One.", "bass", 1.0, "en-us")

    def test_word_times_follow_the_phonemes(self):
        sounds = [("w", 0.1, 0.2), ("ʌ", 0.2, 0.3), (" ", 0.3, 0.4), ("t", 0.4, 0.5), ("u", 0.5, 0.7), (".", 0.7, 0.9)]
        self.assertEqual(narrate.spoken_words("One two.", sounds, 0.1, 1.0), [["One", 0.0, 0.2], ["two.", 0.3, 0.6]])
        engine = mock.Mock()
        engine.engine.tokenizer.phonemize.side_effect = lambda w, lang: {"12": "ten two", "go.": "go"}[w]
        three = [("a", 0, 1), (" ", 1, 1), ("b", 1, 2), (" ", 2, 2), ("c", 2, 3)]
        self.assertEqual(narrate.spoken_words("12 go.", three, 0, 3, engine), [["12", 0.0, 2.0], ["go.", 2.0, 3.0]])

    def test_voice_eq_keeps_length_and_silence(self):
        x = np.zeros(4800)
        np.testing.assert_array_equal(narrate.finish_bass(x, 24000), x)
        t = np.arange(24000) / 24000
        voiced = narrate.finish_bass(np.sin(2 * np.pi * 72 * t), 24000)
        self.assertEqual(len(voiced), len(t))
        self.assertTrue(np.all(np.isfinite(voiced)))
        self.assertEqual(int(np.argmax(abs(np.fft.rfft(voiced)))), 72)

    def test_retry_tries_the_speed_limit_before_rejecting(self):
        class Quantized(Guide):
            def create(self, text, voice, speed, lang):
                n = 5900 if speed >= 1.14 else 6002
                return np.full(n, 0.1), 24000

        sound, speed = narrate.say(Quantized(), "Test", "af_heart", 0.96, 0.25)
        self.assertEqual(speed, 1.14)
        self.assertEqual(len(sound), 11800)

    def test_invalid_json_and_empty_narration(self):
        for lines in ([], [[0, 1, "[No speech]"]], [[0, 1, "A"], [0.5, 2, "B"]]):
            self.source.write_text(json.dumps({"duration": 2, "lines": lines}))
            with self.assertRaises(ValueError):
                narrate.read_script(self.source)
