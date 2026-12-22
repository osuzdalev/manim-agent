"""Camera grammar in CE 0.22 (Cairo): establish, exponential push-in, hold, dim-to-focus, restore;
plus an eased 3D orbit with depth-correct points and camera-facing labels."""
import numpy as np
from manim import *

Text.set_default(font="sans-serif")


def zoom_to(frame, width, center=None, about=None, **kwargs):
    """Exponential zoom of a MovingCamera frame to `width`: constant perceived speed.

    Give `about` to keep that point fixed on screen (push in on a subject), or `center`
    for the frame's final centre (e.g. a return to a saved view). The fixed point is then
    solved from c(a) = p + (c0 - p) k^a. Use rate_func=linear for long zooms."""
    w0, c0 = frame.width, frame.get_center().copy()
    k = width / w0
    if about is None:
        target = c0 if center is None else np.asarray(center, dtype=float)
        about = c0 if np.isclose(k, 1) else (target - k * c0) / (1 - k)
    return UpdateFromAlphaFunc(
        frame, lambda m, a: m.set(width=w0 * k ** a).move_to(about + (c0 - about) * k ** a), **kwargs)


class PushInReveal(MovingCameraScene):
    """sin(x) looks smooth from afar; a push-in reveals a small high-frequency term."""

    def construct(self):
        frame = self.camera.frame
        W0 = frame.width
        frame.save_state()
        self.add(frame)  # required before the frame-dependent updaters below can tick

        axes = Axes(x_range=[-6, 6, 1], y_range=[-1.6, 1.6, 1], x_length=12, y_length=4.2,
                    tips=False, axis_config={"color": WHITE})
        curve = axes.plot(lambda x: np.sin(x) + 0.004 * np.sin(40 * x), x_range=[-6, 6, 0.005],
                          color=BLUE)
        # Cairo strokes are in world units: they thicken as the camera zooms in. Compensate.
        for m, w in ((curve, 4), (axes, 2)):
            m.add_updater(lambda mob, w=w: mob.set_stroke(width=w * frame.width / W0))

        caption = Text("y = sin x … or is it?", font_size=32).to_corner(UL)
        off, cw = caption.get_center() - frame.get_center(), caption.width

        def pin(m):  # 2D 'fixed in frame': rescale and re-place relative to the moving frame
            s = frame.width / W0
            m.set(width=cw * s).move_to(frame.get_center() + off * s)

        caption.add_updater(pin)

        # 1. Establish the whole picture, then hold for reading.
        self.play(Create(axes), Create(curve), FadeIn(caption), run_time=2)
        self.pause(1)
        # 2. Motivated push-in about the point of interest: exponential, linear rate.
        x0 = PI / 2  # the crest: zero slope, so the hidden term dominates when magnified
        p = axes.c2p(x0, np.sin(x0) + 0.004 * np.sin(40 * x0))
        self.play(zoom_to(frame, W0 / 40, about=p, run_time=3, rate_func=linear))
        self.pause(1)  # 3. Hold: the camera stops before anything else changes.
        # 4. Focus by dimming, not by another move.
        wiggle = Text("+ 0.004 sin 40x", font_size=30, color=PURE_YELLOW)
        wiggle.add_updater(lambda m: m.set(width=wiggle_w * frame.width / W0)
                           .next_to(caption, DOWN, buff=0.25 * frame.width / W0, aligned_edge=LEFT))
        wiggle_w = wiggle.width
        self.play(axes.animate.set_opacity(0.3), FadeIn(wiggle))
        self.pause(1.5)
        # 5. Restore the establishing view (exponential again, smooth ends for a short return).
        self.play(zoom_to(frame, W0, center=frame.saved_state.get_center(), run_time=2.5,
                             rate_func=smooth), axes.animate.set_opacity(1))
        self.pause(1)


class EasedOrbit(ThreeDScene):
    """Orbit with eased theta tracker (ambient rotation cannot ease); phi kept in a comfortable band."""

    def construct(self):
        axes = ThreeDAxes(x_range=[-3, 3, 1], y_range=[-3, 3, 1], z_range=[-1, 2, 1],
                          x_length=6, y_length=6, z_length=3, tips=False,
                          axis_config={"color": WHITE})
        g = lambda u, v: np.exp(-(u * u + v * v) / 2)
        surface = Surface(lambda u, v: axes.c2p(u, v, g(u, v)), u_range=[-3, 3], v_range=[-3, 3],
                          resolution=(24, 24), fill_opacity=0.75,
                          checkerboard_colors=[BLUE_D, BLUE_E], stroke_width=0.3, stroke_color=BLUE_B)
        # Dot3D is depth-sorted; a flat Dot would draw on top of the surface from any angle.
        peak = Dot3D(axes.c2p(0, 0, 1), radius=0.08, color=PURE_YELLOW)
        labels = VGroup(*[MathTex(s, font_size=36).move_to(axes.c2p(*pos))
                          for s, pos in (("x", (3.4, 0, 0)), ("y", (0, 3.4, 0)), ("z", (0, 0, 2.3)))])
        title = Text("Gaussian bump: an eased quarter orbit", font_size=28).to_corner(UL)

        self.set_camera_orientation(phi=65 * DEGREES, theta=-60 * DEGREES, zoom=0.9)
        self.add_fixed_orientation_mobjects(*labels)  # stay at 3D positions, face the camera
        self.add_fixed_in_frame_mobjects(title)       # pinned to the screen; registered, then animated
        self.remove(title, *labels)
        self.play(Create(axes), FadeIn(labels), FadeIn(title))
        self.play(Create(surface), FadeIn(peak), run_time=2)
        self.pause(0.5)
        # Eased orbit through the camera's own tracker; <= 90 degrees, phi untouched.
        self.play(self.camera.theta_tracker.animate.increment_value(PI / 2), run_time=5,
                  rate_func=smooth)
        self.pause(1)
