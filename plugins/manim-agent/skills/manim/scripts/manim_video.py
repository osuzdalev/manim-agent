"""Run Manim's own command, with colours that survive the video file.

Manim hands RGB frames to the encoder, which converts them with the BT.601 matrix and writes no colour tags.
Players take untagged video for BT.709, so yellow turns orange, red turns pink and greys come out lighter.
Here every frame is converted with BT.709, and the file says so.
"""

import sys

from av.video.reformatter import ColorPrimaries, ColorRange, Colorspace, ColorTrc
from manim.scene import scene_file_writer
from manim.scene.video_segment_encoder import VideoSegmentEncoder


class Rec709:
    """A video stream that converts each frame before encoding it."""

    def __init__(self, stream):
        self.stream = stream
        self.options = {"format": stream.pix_fmt, "dst_colorspace": Colorspace.ITU709, "dst_color_range": ColorRange.MPEG}

    def encode(self, frame=None):
        return self.stream.encode(None if frame is None else frame.reformat(**self.options))


class Encoder(VideoSegmentEncoder):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.spec.pixel_format.startswith("yuv"):
            context = self._stream.codec_context
            context.colorspace, context.color_range = Colorspace.ITU709, ColorRange.MPEG
            context.color_primaries, context.color_trc = ColorPrimaries.BT709, ColorTrc.IEC61966_2_1
            self._stream = Rec709(self._stream)


if __name__ == "__main__":
    from manim.__main__ import main

    scene_file_writer.VideoSegmentEncoder = Encoder
    sys.argv[0] = "manim"
    sys.path[0] = ""  # a film may have its own settings.py or voice.py, as with python -m manim
    main()
