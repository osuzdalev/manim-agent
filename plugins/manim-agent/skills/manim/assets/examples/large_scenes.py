"""Engine-neutral heavy scenes: MANIM_ENGINE=gx uses ManimGX, anything else Manim CE."""
import os

if os.environ.get("MANIM_ENGINE") == "gx":
    from manimgx import *
else:
    from manim import *
import numpy as np


class DenseChords(Scene):
    """2000 chords in one VMobject, rebuilt every frame for 5 s."""

    def construct(self):
        n, r = 2000, 3.5
        k = ValueTracker(2)
        ang = PI + TAU * np.arange(n) / n

        def chords():
            kv = k.get_value()
            m = VMobject(stroke_color=BLUE, stroke_width=0.6, stroke_opacity=0.6)
            j = (np.arange(n) * kv) % n
            b = PI + TAU * j / n
            for a0, b0 in zip(ang, b):
                m.start_new_path(r * np.array([np.cos(a0), np.sin(a0), 0]))
                m.add_line_to(r * np.array([np.cos(b0), np.sin(b0), 0]))
            return m

        lines = chords()
        lines.add_updater(lambda m: m.become(chords()))
        self.add(Circle(radius=r, color=WHITE), lines)
        self.play(k.animate.set_value(7), run_time=5, rate_func=linear)


class BigSurface(ThreeDScene):
    """100x100 surface, camera orbit for 5 s."""

    def construct(self):
        self.set_camera_orientation(phi=65 * DEGREES, theta=-45 * DEGREES)
        s = Surface(lambda u, v: np.array([u, v, 0.8 * np.sin(u) * np.cos(v)]),
                    u_range=[-3, 3], v_range=[-3, 3], resolution=(100, 100),
                    fill_opacity=0.9, checkerboard_colors=[BLUE, BLUE_E], stroke_width=0.3)
        self.add(s)
        self.begin_ambient_camera_rotation(rate=0.6)
        self.wait(5)


class ManyDots(Scene):
    """2500 separate Dot mobjects, lagged animation for 5 s."""

    def construct(self):
        dots = VGroup(*[Dot(radius=0.04, color=PURE_YELLOW) for _ in range(2500)])
        dots.arrange_in_grid(50, 50, buff=0.08).scale_to_fit_height(7)
        self.add(dots)
        self.play(LaggedStart(*[d.animate.shift(0.3 * UP).set_color(BLUE) for d in dots], lag_ratio=0.002), run_time=5)
