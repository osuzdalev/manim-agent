import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
sys.path.insert(0, str(SKILL / "scripts"))
import inspect_video


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "script.json"
        self.info = {
            "duration_estimate_seconds": 9,
            "last_frame_seconds": 8.95,
            "nominal_fps": 20,
            "notes": [],
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_cue_times_and_word_counts(self):
        self.file.write_text(
            json.dumps(
                {
                    "duration": 9,
                    "lines": [[0, 2, "Watch the pattern."], [2, 6, "[Three notes]"], [6, 8, "What changed?"]],
                }
            )
        )
        report, times = inspect_video.timing_report(self.file, self.info)
        self.assertEqual(report["spoken_words_estimate"], 5)
        self.assertEqual(report["long_gaps_or_sound_cues"], [[2, 6]])
        self.assertEqual(times, [0.0, 1, 4, 7, 8.95])

    def test_overlapping_nonfinite_and_malformed_cues(self):
        for lines in (
            [],
            [[0, 1, "A"], [0.5, 2, "B"]],
            [[0, float("nan"), "A"]],
            [[0, 13, "A"]],
            [[0, 1, ""]],
            [[0, 1]],
            [[False, 1, "A"]],
        ):
            self.file.write_text(json.dumps({"duration": 9, "lines": lines}))
            with self.assertRaises(ValueError):
                inspect_video.timing_report(self.file, self.info)

    def test_long_script_is_bounded_and_duration_mismatch_reported(self):
        self.file.write_text(
            json.dumps({"duration": 10, "lines": [[i / 10, (i + 1) / 10, "A line."] for i in range(100)]})
        )
        report, times = inspect_video.timing_report(self.file, self.info)
        self.assertLessEqual(len(times), 24)
        self.assertEqual(times[0], 0)
        self.assertAlmostEqual(times[-1], 8.95)
        self.assertTrue(self.info["notes"])
        self.assertEqual(len(report["caption_cues_above_20_chars_per_second"]), 100)

    def test_pcm_levels_and_silence(self):
        path = self.file.with_suffix(".wav")
        for level in (0, 0.5):
            t = np.arange(24000) / 24000
            samples = (32767 * level * np.sin(2 * np.pi * 240 * t)).astype("<i2")
            with wave.open(str(path), "wb") as handle:
                handle.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                handle.writeframes(samples.tobytes())
            stats = inspect_video.audio_scan(path, 0)
            self.assertEqual(stats["silent"], level == 0)
            self.assertEqual(stats["duration_seconds"], 1)
            if level:
                self.assertAlmostEqual(stats["sample_peak_dbfs"], -6.02, delta=0.02)
                self.assertAlmostEqual(stats["rms_dbfs"], -9.03, delta=0.02)
            else:
                self.assertIsNone(stats["sample_peak_dbfs"])
