"""Small independent CE scenes. Render an explicitly selected class."""
from manim import *
import numpy as np

INK = "#e9edf4"
MUTED = "#aab8cc"
CURVE = "#65c5ea"
ACCENT = "#f2be66"

# Pango's generic family is portable; an empty family can fall back to serif.
Text.set_default(font="sans-serif")


class SecantToTangent(Scene):
    """For f(x)=x² at x=1, the secant slope is exactly 2+h."""

    def construct(self):
        title = Text("How does a secant become a tangent?", font_size=34, color=INK).to_edge(UP)
        subtitle = Text("Bring the second point closer to the first.", font_size=22, color=MUTED)
        subtitle.next_to(title, DOWN, buff=0.22)
        # Equal data-unit scales: slope and apparent angle stay consistent.
        axes = Axes(x_range=[0, 3, 1], y_range=[0, 5, 1], x_length=3.3, y_length=5.5,
                    tips=False, axis_config={"color": MUTED}).shift(LEFT * 2.5 + DOWN * 0.3)
        labels = VGroup(Text("x", font_size=24).next_to(axes.x_axis.get_end(), RIGHT),
                        Text("f(x)", font_size=24).next_to(axes.y_axis.get_end(), UP))
        for x in (1, 2):
            labels.add(Text(str(x), font_size=18, color=MUTED).next_to(axes.c2p(x, 0), DOWN, buff=0.12))
        for y in (1, 3, 5):
            labels.add(Text(str(y), font_size=18, color=MUTED).next_to(axes.c2p(0, y), LEFT, buff=0.12))
        curve = axes.plot(lambda x: x*x, x_range=[0, 2.12], color=CURVE)
        fixed = Dot(axes.c2p(1, 1), color=ACCENT)
        h = ValueTracker(1.0)
        moving = Dot(color=CURVE)
        moving.add_updater(lambda m: m.move_to(axes.c2p(1+h.get_value(), (1+h.get_value())**2)))
        secant = always_redraw(lambda: Line(
            axes.c2p(0.65, 1+(2+h.get_value())*(-0.35)),
            axes.c2p(2.05, 1+(2+h.get_value())*1.05), color=ACCENT))
        panel = VGroup(Text("f(x) = x²", font_size=34, color=CURVE),
                       Text("At x = 1", font_size=26, color=INK),
                       Text("Secant slope = 2 + h", font_size=27, color=INK)).arrange(DOWN, buff=0.35)
        panel.move_to(RIGHT * 2.4 + UP * 0.9)
        h_label = Text("h =", font_size=28, color=MUTED).move_to(RIGHT*1.7 + DOWN*0.65)
        number = DecimalNumber(1, num_decimal_places=2, mob_class=Text, font_size=28, color=ACCENT)
        number.add_updater(lambda m: m.set_value(h.get_value()).next_to(h_label, RIGHT, buff=0.15))
        note = Text("Approach zero; do not divide by zero.", font_size=20, color=MUTED)
        note.move_to(RIGHT*2.4 + DOWN*1.55)
        self.play(FadeIn(title, subtitle), Create(axes), FadeIn(labels), run_time=1.2)
        self.play(Create(curve), FadeIn(panel), run_time=1.3)
        self.add(secant, fixed, moving, number)
        self.play(FadeIn(h_label, note), run_time=0.5)
        self.wait(1)
        self.play(h.animate.set_value(0.05), run_time=4, rate_func=linear)
        self.wait(0.8)
        # Explicitly replace the finite secant by the analytic limiting tangent.
        secant.clear_updaters()
        moving.clear_updaters()
        number.clear_updaters()
        tangent = Line(axes.c2p(0.65, 0.3), axes.c2p(2.05, 3.1), color=ACCENT)
        conclusion = Text("In the limit: tangent slope = 2", font_size=25, color=ACCENT)
        conclusion.move_to(RIGHT*2.4 + DOWN*0.65)
        self.play(Transform(secant, tangent), FadeOut(moving, h_label, number, note), FadeIn(conclusion), run_time=1.1)
        self.wait(2)


class EquationTransform(Scene):
    def construct(self):
        title = Text("Keep the same operation on both sides", font_size=34, color=INK).to_edge(UP)
        first = MathTex("x", "+", "1", "=", "3", font_size=72)
        second = MathTex("x", "=", "3", "-", "1", font_size=72)
        last = MathTex("x", "=", "2", font_size=72)
        for equation in (first, second, last):
            equation.set_color_by_tex("x", CURVE)
        caption = Text("Subtract 1 from each side, then simplify.", font_size=27, color=MUTED).shift(DOWN*1.6)
        self.add(title)
        self.play(Write(first), run_time=1)
        self.play(FadeIn(caption), run_time=0.4)
        self.wait(0.8)
        self.play(TransformMatchingTex(first, second, path_arc=PI/2), run_time=1.2)
        self.wait(0.8)
        self.play(TransformMatchingTex(second, last), run_time=1.2)
        self.wait(1.5)


class SurfaceDemo(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=65*DEGREES, theta=-45*DEGREES)
        axes = ThreeDAxes(x_range=[-2, 2], y_range=[-2, 2], z_range=[-1, 1],
                         x_length=5, y_length=5, z_length=2.5)
        surface = Surface(lambda u, v: axes.c2p(u, v, 0.5*np.cos(u)*np.sin(v)),
                          u_range=[-2, 2], v_range=[-2, 2], resolution=(18, 18),
                          checkerboard_colors=[BLUE_D, TEAL_D], fill_opacity=0.85)
        title = Text("A function of two variables", font_size=32, color=INK).to_edge(UP)
        self.add_fixed_in_frame_mobjects(title)
        self.play(Create(axes), FadeIn(surface), run_time=1.5)
        self.begin_ambient_camera_rotation(rate=0.2)
        self.wait(2)
        self.stop_ambient_camera_rotation()
        self.wait(0.5)


class CameraDemo(MovingCameraScene):
    def construct(self):
        self.camera.frame.save_state()
        circle = Circle(radius=2, color=CURVE)
        point = Dot(circle.point_at_angle(PI/4), color=ACCENT)
        label = Text("A closer look", font_size=28, color=INK).next_to(point, UR, buff=0.3)
        self.play(Create(circle), FadeIn(point, label))
        self.play(self.camera.frame.animate.set(width=6).move_to(point), run_time=1.5)
        self.wait(0.7)
        self.play(Restore(self.camera.frame), run_time=1.5)
        self.wait(0.5)
