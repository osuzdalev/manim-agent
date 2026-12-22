"""Lorenz sensitivity: CE 0.22, shared physical time, Community colors.

From the workspace root:
uv run python -m manim --config_file examples/lorenz/manim.cfg -ql examples/lorenz/lorenz.py LorenzSensitivity
"""
from functools import lru_cache

import numpy as np
from manim import *
from scipy.integrate import solve_ivp

END_TIME = 16.0
TIMES = np.linspace(0, END_TIME, 3201)
STARTS = np.array([[10., 10., 10.], [10., 10., 10.001]])


def lorenz_rhs(t, state):
    x, y, z = state
    return np.array([10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z])


def integrate(start, *, tighter=False):
    solution = solve_ivp(
        lorenz_rhs, (0, END_TIME), start, t_eval=TIMES, method="DOP853",
        rtol=1e-13 if tighter else 1e-11,
        atol=1e-15 if tighter else 1e-13,
        max_step=0.01 if tighter else 0.02,
    )
    if not solution.success or solution.y.shape != (3, len(TIMES)):
        raise RuntimeError(f"Integration failed: {solution.message}")
    if not np.isfinite(solution.y).all():
        raise RuntimeError("Nonfinite trajectory")
    return solution.y.T


@lru_cache(maxsize=1)
def trajectories():
    return np.stack([integrate(start) for start in STARTS])


def at_time(points, time):
    return np.array([np.interp(time, TIMES, points[:, axis]) for axis in range(3)])


class LorenzSensitivity(ThreeDScene):
    def construct(self):
        Text.set_default(font="sans-serif", color=WHITE)
        paths = trajectories()
        distances = np.linalg.norm(paths[0] - paths[1], axis=1)
        clock = ValueTracker(0)

        self.set_camera_orientation(phi=67 * DEGREES, theta=-48 * DEGREES,
                                    focal_distance=1000)
        # Place the world-space diagram in the screen's right-hand region.
        # A long focal distance gives an almost orthographic comparison.
        rotation = self.camera.generate_rotation_matrix()
        offset = rotation.T @ np.array([2.4, 0., 0.])
        axes = ThreeDAxes(
            x_range=[-25, 25, 10], y_range=[-25, 25, 10], z_range=[0, 50, 10],
            x_length=5, y_length=5, z_length=5,
            axis_config={"color": WHITE, "stroke_width": 1.3,
                         "include_ticks": False, "tip_width": 0.1, "tip_height": 0.1},
        )
        axes.shift(-axes.c2p(0, 0, 25) + offset)
        axes.set_opacity(0.6)
        world_points = [np.array([axes.c2p(*p) for p in path]) for path in paths]
        full_curves = [VMobject().set_points_as_corners(points) for points in world_points]
        colors = (BLUE, RED)
        trails, markers = [], []
        for full, path, color in zip(full_curves, paths, colors):
            trail = VMobject(stroke_color=color, stroke_width=3, stroke_opacity=1)
            # Equal-time samples form one cubic line segment per interval.
            # Partial curve index and interpolation therefore share physical time.
            trail.add_updater(lambda mob, full=full: mob.pointwise_become_partial(
                full, 0, max(clock.get_value() / END_TIME, 1e-8)))
            dot = Dot3D(point=axes.c2p(*path[0]), radius=0.065,
                        color=color, resolution=(6, 6))
            dot.add_updater(lambda mob, path=path: mob.move_to(
                axes.c2p(*at_time(path, clock.get_value()))))
            trails.append(trail)
            markers.append(dot)

        axis_labels = VGroup(*[
            Text(name, font_size=22).move_to(axis.get_end() + shift)
            for name, axis, shift in [
                ("x", axes.x_axis, RIGHT * 0.2),
                ("y", axes.y_axis, UP * 0.2),
                ("z", axes.z_axis, OUT * 0.2),
            ]
        ])
        self.add_fixed_orientation_mobjects(*axis_labels)

        title = Text("The Lorenz attractor", font_size=40).to_edge(UP, buff=0.3)
        equations = MathTex(
            r"\dot x &= 10(y-x)\\",
            r"\dot y &= x(28-z)-y\\",
            r"\dot z &= xy-\tfrac83z",
            font_size=32, color=WHITE,
        ).move_to([-4.6, 1.75, 0])
        initials = VGroup(
            VGroup(Dot(color=BLUE, radius=0.055), Text("A: (10, 10, 10)", font_size=21)).arrange(RIGHT, buff=0.15),
            VGroup(Dot(color=RED, radius=0.055), Text("B: (10, 10, 10.001)", font_size=21)).arrange(RIGHT, buff=0.15),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([-4.5, 0.2, 0])
        timer_label = Text("Simulation time", font_size=21).move_to([-5, -0.65, 0])
        timer = DecimalNumber(0, num_decimal_places=2, font_size=24, color=WHITE, mob_class=Text)

        def update_timer(mob):
            # set_value rebuilds glyph children; refresh Cairo's fixed family.
            self.camera.remove_fixed_in_frame_mobjects(mob)
            mob.set_value(clock.get_value()).next_to(timer_label, RIGHT, buff=0.18)
            self.camera.add_fixed_in_frame_mobjects(mob)

        timer.add_updater(update_timer)
        timer.update(0)
        separator = Line([-1.75, 2.6, 0], [-1.75, -3.0, 0], color=WHITE, stroke_width=1).set_opacity(0.35)

        chart = Axes(x_range=[0, 16, 8], y_range=[-3, 2, 1], x_length=3.6,
                     y_length=1.25, tips=False,
                     axis_config={"color": WHITE, "stroke_width": 1, "include_ticks": False})
        chart.move_to([-4.45, -2.4, 0])
        chart_title = Text("Separation (log scale)", font_size=22).next_to(chart, UP, buff=0.22)
        chart_labels = VGroup()
        for y, tex in [(-3, r"10^{-3}"), (0, "1"), (2, r"10^2")]:
            chart_labels.add(MathTex(tex, font_size=19, color=WHITE).next_to(chart.c2p(0, y), LEFT, buff=0.1))
        for t in (0, 8, 16):
            chart_labels.add(Text(str(t), font_size=17).next_to(chart.c2p(t, -3), DOWN, buff=0.12))
        distance_curve = VMobject().set_points_as_corners([
            chart.c2p(t, np.log10(d)) for t, d in zip(TIMES, distances)
        ])
        distance_trail = VMobject(stroke_color=PURE_YELLOW, stroke_width=2)
        distance_trail.add_updater(lambda mob: mob.pointwise_become_partial(
            distance_curve, 0, max(clock.get_value() / END_TIME, 1e-8)))
        distance_dot = Dot(color=PURE_YELLOW, radius=0.04)
        distance_dot.add_updater(lambda mob: mob.move_to(chart.c2p(
            clock.get_value(), np.log10(np.interp(clock.get_value(), TIMES, distances)))))

        caption = Text("Same equations. Initial positions only 0.001 apart.", font_size=26).to_edge(DOWN, buff=0.23)
        fixed = [title, equations, initials, timer_label, timer, separator,
                 chart, chart_title, chart_labels, distance_trail, distance_dot, caption]
        self.add_fixed_in_frame_mobjects(*fixed)
        self.add(axes, *trails, *markers)
        self.wait(2)
        self.play(clock.animate.set_value(6), run_time=6, rate_func=linear)
        next_caption = Text("At first they nearly overlap; later their paths separate.", font_size=26).move_to(caption)
        self.add_fixed_in_frame_mobjects(next_caption)
        self.remove(next_caption)
        self.play(Succession(FadeOut(caption), FadeIn(next_caption)), run_time=0.7)
        self.camera.remove_fixed_in_frame_mobjects(caption)
        caption = next_caption
        self.play(clock.animate.set_value(END_TIME), run_time=10, rate_func=linear)
        for mob in [*trails, *markers, timer, distance_trail, distance_dot]:
            mob.clear_updaters()
        final_caption = Text("Deterministic equations can be sensitive to initial conditions.", font_size=26).move_to(caption)
        self.add_fixed_in_frame_mobjects(final_caption)
        self.remove(final_caption)
        self.play(Succession(FadeOut(caption), FadeIn(final_caption)), run_time=0.8)
        self.camera.remove_fixed_in_frame_mobjects(caption)
        self.wait(3)
