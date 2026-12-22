"""Scalar line integral as a curtain that unrolls into an ordinary area (CE 0.22, Cairo)."""
import numpy as np
from manim import *

Text.set_default(font="sans-serif")


def f(x, y):
    """Positive scalar field, so every curtain panel stands upright."""
    return 1.2 + 0.5 * np.sin(x) * np.cos(y)


def r(t):
    """Half ellipse in the xy-plane, t in [0, pi]."""
    return np.array([2.2 * np.cos(t), 1.6 * np.sin(t)])


T0, T1 = 0.0, PI


class LineIntegralCurtain(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes(x_range=[-3, 3, 1], y_range=[-2.5, 2.5, 1], z_range=[0, 2.5, 1],
                          x_length=6, y_length=5, z_length=2.5, tips=False,
                          axis_config={"color": WHITE})
        self.set_camera_orientation(phi=65 * DEGREES, theta=-60 * DEGREES, zoom=1.2)

        surface = Surface(lambda u, v: axes.c2p(u, v, f(u, v)),
                          u_range=[-2.6, 2.6], v_range=[-0.4, 2.0], resolution=(20, 12),
                          fill_opacity=0.4, checkerboard_colors=[BLUE_D, BLUE_E],
                          stroke_width=0.3, stroke_color=BLUE_B)
        curve = ParametricFunction(lambda t: axes.c2p(*r(t), 0), t_range=[T0, T1],
                                   color=PURE_YELLOW, stroke_width=5)

        def curtain(n):
            """n panels; panel i spans r(t_i)..r(t_{i+1}), height f at the parameter midpoint."""
            ts = np.linspace(T0, T1, n + 1)
            panels = VGroup()
            for a, b in zip(ts[:-1], ts[1:]):
                p, q = r(a), r(b)
                h = f(*r((a + b) / 2))
                panels.add(Polygon(axes.c2p(*p, 0), axes.c2p(*q, 0),
                                   axes.c2p(*q, h), axes.c2p(*p, h)))
            panels.set_color_by_gradient(GREEN_E, GREEN_C)
            return panels.set_style(fill_opacity=0.8, stroke_width=0.6, stroke_color=WHITE)

        def unrolled(n, y=-2.4):
            """Same panels laid side by side: width = chord length ds_i, height unchanged."""
            ts = np.linspace(T0, T1, n + 1)
            ds = [np.linalg.norm(r(b) - r(a)) for a, b in zip(ts[:-1], ts[1:])]
            s = np.concatenate([[0], np.cumsum(ds)]) - sum(ds) / 2
            panels = VGroup()
            for i, (a, b) in enumerate(zip(ts[:-1], ts[1:])):
                h = f(*r((a + b) / 2))
                panels.add(Polygon(axes.c2p(s[i], y, 0), axes.c2p(s[i + 1], y, 0),
                                   axes.c2p(s[i + 1], y, h), axes.c2p(s[i], y, h)))
            panels.set_color_by_gradient(GREEN_E, GREEN_C)
            return panels.set_style(fill_opacity=0.8, stroke_width=0.6, stroke_color=WHITE)

        title = MathTex(r"\int_C f(x,y)\,ds", font_size=44).to_corner(UL)
        self.add_fixed_in_frame_mobjects(title)
        self.play(Create(axes), Create(curve), Write(title))
        self.play(FadeIn(surface))

        # Raise panels from the plane: squash, remember full height, restore with a lag.
        panels = curtain(8)
        floor = axes.c2p(0, 0, 0)
        for p in panels:
            p.save_state()
            p.stretch(0.01, 2, about_point=floor)
        self.add(panels)
        self.play(LaggedStart(*[Restore(p) for p in panels], lag_ratio=0.15, run_time=2))

        for n in (16, 40):  # Transform aligns differing submobject counts.
            self.play(Transform(panels, curtain(n)), run_time=1.2)

        caption = Text("Unroll the curve: widths become ds", font_size=26).to_corner(UR)
        self.add_fixed_in_frame_mobjects(caption)
        self.play(FadeOut(surface), FadeIn(caption))
        self.play(Transform(panels, unrolled(40)), run_time=2.5)
        self.move_camera(phi=90 * DEGREES, theta=-90 * DEGREES, run_time=2)
        self.wait()
