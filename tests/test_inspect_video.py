import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import av
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/manim-agent/skills/manim/scripts/inspect_video.py"
spec = importlib.util.spec_from_file_location("inspect_video", SCRIPT)
inspector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspector)


class InspectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.video = self.root / "video with spaces.mp4"
        with av.open(str(self.video), "w") as output:
            stream = output.add_stream("libx264", rate=10)
            ctx = stream.codec_context
            ctx.width, ctx.height, ctx.pix_fmt = 64, 48, "yuv420p"
            for i in range(10):
                frame = av.VideoFrame.from_image(Image.new("RGB", (64, 48), (i * 25, 30, 100)))
                for packet in stream.encode(frame):
                    output.mux(packet)
            for packet in stream.encode():
                output.mux(packet)

    def tearDown(self):
        self.tmp.cleanup()

    def test_decodes_and_samples_complete_movie(self):
        out = self.root / "review with spaces"
        info = inspector.inspect(self.video, out, count=3)
        self.assertEqual(info["decoded_frames"], 10)
        self.assertEqual((info["width"], info["height"]), (64, 48))
        self.assertAlmostEqual(info["duration_estimate_seconds"], 1)
        self.assertFalse(info["has_audio_stream"])
        self.assertEqual(len(info["samples"]), 3)
        self.assertAlmostEqual(info["samples"][-1]["actual_seconds"], 0.9)
        self.assertTrue((out / "contact-sheet.jpg").is_file())
        self.assertEqual(json.loads((out / "inspection.json").read_text())["decoded_frames"], 10)

    def test_explicit_time_uses_first_frame_at_or_after_target(self):
        info = inspector.inspect(self.video, self.root / "exact", times=[0.25, 0])
        self.assertEqual([s["actual_seconds"] for s in info["samples"]], [0, 0.3])

    def test_rejects_out_of_range_before_creating_output(self):
        for time in (-1, 5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                inspector.inspect(self.video, self.root / "invalid", times=[time])
            self.assertFalse((self.root / "invalid").exists())

    def test_preserves_existing_output(self):
        out = self.root / "existing"
        out.mkdir()
        sentinel = out / "keep.txt"
        sentinel.write_text("keep")
        with self.assertRaises(ValueError):
            inspector.inspect(self.video, out)
        self.assertEqual(sentinel.read_text(), "keep")

    def test_invalid_video_fails_without_output(self):
        broken = self.root / "broken.mp4"
        broken.write_bytes(b"not video")
        with self.assertRaises(av.FFmpegError):
            inspector.inspect(broken, self.root / "broken-review")
        self.assertFalse((self.root / "broken-review").exists())


if __name__ == "__main__":
    unittest.main()
