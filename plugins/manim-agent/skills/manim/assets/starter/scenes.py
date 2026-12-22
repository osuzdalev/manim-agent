"""Independent Manim CE lessons. Only EquationTransform requires LaTeX."""

import manim as m
import numpy as np


def words(text, size=28, color=m.WHITE, *, book=False):
    return m.Text(text, font="serif" if book else "sans-serif", font_size=size, color=color)


def heading(text):
    return words(text, 40, book=True).set_y(3.24)


def slope(h):
    """The simplified difference quotient at x=1, valid here for h>0."""
    if h <= 0:
        raise ValueError("This construction uses a strictly positive step")
    return 2 + h


class SecantToTangent(m.Scene):
    """Keep the finite triangle visible until its limiting tangent is justified."""

    def construct(self):
        title = heading("How steep is the curve at x = 1?")
        axes = m.Axes(
            x_range=[-2.25, 2.25, 1],
            y_range=[-0.15, 4.35, 1],
            x_length=5.72,
            y_length=5.72,
            tips=False,
            axis_config={"color": m.GREY_B, "stroke_width": 2.2, "tick_size": 0.06},
        )
        axes.move_to(3.14 * m.LEFT + 0.33 * m.DOWN)
        pt = axes.c2p
        labels = m.VGroup(words("x", 23).next_to(axes.x_axis.get_end(), m.RIGHT, buff=0.1))
        for x in (-2, -1, 1, 2):
            labels.add(words(str(x), 19).next_to(pt(x, 0), m.DOWN, buff=0.13))
        for y in (1, 2, 3, 4):
            labels.add(words(str(y), 19).next_to(pt(0, y), m.LEFT, buff=0.12))
        graph = axes.plot(lambda x: x * x, x_range=(-2.07, 2.07, 0.04), color=m.BLUE_B, stroke_width=4)
        function = words("f(x) = x²", 39, m.BLUE_B).move_to([3.18, 2.02, 0])
        fixed = m.Dot(pt(1, 1), color=m.WHITE, radius=0.078).set_z_index(5)
        moving = m.Dot(pt(2, 4), color=m.RED_B, radius=0.085).set_z_index(4)
        h = m.ValueTracker(1)
        run, rise = m.Line(color=m.YELLOW_A, stroke_width=4.4), m.Line(color=m.TEAL_B, stroke_width=4.4)
        secant = m.Line(color=m.RED_B, stroke_width=3.1)
        run_name = words("run", 22, m.YELLOW_A)
        rise_name = words("rise", 22, m.TEAL_B)
        note = words("Measure between two points.", 26).move_to([3.18, -2.13, 0])
        unit = 5.72 / 4.5
        row = (
            m.VGroup(words("rise", 27, m.TEAL_B), words("run", 27, m.YELLOW_A))
            .arrange(m.DOWN, buff=0.39)
            .move_to([1.22, 0.59, 0])
        )
        bars = m.VGroup(
            *[
                m.Line(m.LEFT * 0.66, m.RIGHT * 0.66, stroke_width=2.2).move_to([x, 0.59, 0])
                for x in (1.22, 3.18)
            ]
        )
        equals = m.VGroup(*[words("=", 29).move_to([x, 0.59, 0]) for x in (2.20, 4.19)])
        values = m.VGroup(
            *[
                m.DecimalNumber(v, mob_class=m.Text, num_decimal_places=digits, font_size=32, color=color)
                for v, digits, color in [(3, 4, m.TEAL_B), (1, 2, m.YELLOW_A), (3, 2, m.WHITE)]
            ]
        )

        # Fill the right column at full precision for the hundredth-spaced
        # input. The triangle and the quotient use the same h on every frame.
        def update(_):
            step = round(h.get_value(), 2)
            q = slope(step)
            corner = pt(1 + step, 1)
            end = pt(1 + step, (1 + step) ** 2)
            moving.move_to(end)
            run.put_start_and_end_on(pt(1, 1), corner)
            rise.put_start_and_end_on(corner, end)
            secant.put_start_and_end_on(pt(1 - 1 / q, 0), pt(1 + 3.2 / q, 4.2))
            run_name.next_to(run, m.DOWN, buff=0.13).set_opacity(np.clip((step * unit - 0.48) * 5, 0, 1))
            rise_name.next_to(rise, m.RIGHT, buff=0.12).set_opacity(
                np.clip((q * step * unit - 0.43) * 5, 0, 1)
            )
            for val, n, x, y in zip(
                values,
                [step * q, step, q],
                [3.18, 3.18, 5.13],
                [row[0].get_y(), row[1].get_y(), 0.59],
                strict=True,
            ):
                val.set_value(n).move_to([x, y, 0])

        triangle = m.VGroup(secant, run, rise, run_name, rise_name, moving, values)
        update(triangle)
        self.add(title, axes, labels)
        self.play(m.Create(graph), m.FadeIn(function), run_time=1.6)
        self.play(m.FadeIn(fixed, moving, note), run_time=0.8)
        self.play(m.Create(run), m.FadeIn(run_name, row[1]), run_time=0.8)
        self.play(m.Create(rise), m.FadeIn(rise_name, row[0]), run_time=0.8)
        self.play(m.Create(secant), m.FadeIn(bars, values, equals), run_time=1.2)
        self.wait(1.2)
        formula = words("Slope = 2 + run", 30).move_to([3.18, -0.78, 0])
        question = words("What value does the slope approach?", 25).move_to(note)
        self.play(m.FadeOut(note), m.FadeIn(formula), run_time=0.8)
        triangle.add_updater(update)
        self.add(triangle)
        self.play(m.FadeIn(question), h.animate.set_value(0.5), run_time=1.6)
        self.wait(0.6)
        self.play(h.animate.set_value(0.01), run_time=3.0, rate_func=m.smooth)
        triangle.clear_updaters()
        self.wait(1.25)
        # The analytic tangent is separate. A coincident pair cannot define
        # a secant, and no zero denominator is evaluated.
        tangent = m.Line(pt(0.5, 0), pt(2.6, 4.2), color=m.RED_B, stroke_width=4)
        reply = words("Tangent slope = 2", 34, m.RED_B).move_to([3.18, 0.37, 0])
        limit = words("The run approaches zero.", 25).move_to([3.18, -0.5, 0])
        self.play(
            m.FadeOut(run, rise, run_name, rise_name, moving, values, bars, row, equals, question, formula),
            m.Transform(secant, tangent),
            run_time=0.8,
        )
        self.play(m.FadeIn(reply, limit), run_time=0.8)
        self.wait(2.4)


class EquationTransform(m.Scene):
    """Subtract from both sides before simplifying either side."""

    def construct(self):
        self.add(heading("What keeps an equation balanced?"))
        first = m.MathTex("x", "+", "1", "=", "3", font_size=72)
        first[0].set_color(m.BLUE_B)
        both = m.MathTex("x", "+", "1", "-1", "=", "3", "-1", font_size=72)
        both[0].set_color(m.BLUE_B)
        both[3].set_color(m.YELLOW_A)
        both[6].set_color(m.YELLOW_A)
        last = m.MathTex("x", "=", "2", font_size=72)
        last[0].set_color(m.BLUE_B)
        self.play(m.Write(first))
        self.wait(0.8)
        reason = words("Subtract one from each side.").set_y(-1.72)
        self.play(
            m.FadeIn(reason),
            *[m.ReplacementTransform(first[i], both[j]) for i, j in enumerate((0, 1, 2, 4, 5))],
        )
        self.play(m.FadeIn(both[3], both[6], shift=0.2 * m.UP))
        self.wait(1)
        zero = m.Brace(both[1:4], m.DOWN, color=m.YELLOW_A)
        note = m.MathTex("0", color=m.YELLOW_A, font_size=42).next_to(zero, m.DOWN, buff=0.1)
        self.play(m.FadeOut(reason), m.Create(zero), m.FadeIn(note))
        self.wait(0.9)
        self.play(
            m.FadeOut(zero, note, both[1:4]),
            m.ReplacementTransform(both[0], last[0]),
            m.ReplacementTransform(both[4], last[1]),
            m.FadeTransform(both[5:], last[2]),
            run_time=1.3,
        )
        self.wait(1.7)


class SurfaceDemo(m.ThreeDScene):
    """An edge-on view turns a surface slice into a familiar graph."""

    def construct(self):
        self.set_camera_orientation(phi=62 * m.DEGREES, theta=-49 * m.DEGREES, focal_distance=1e6)
        self.add_fixed_in_frame_mobjects(heading("What shape is a slice of this surface?"))
        axes = m.ThreeDAxes(
            x_range=[-3.2, 3.2, 1],
            y_range=[-2, 2, 1],
            z_range=[-1.6, 1.6, 1],
            x_length=7.6,
            y_length=4.2,
            z_length=3.4,
            tips=False,
        )
        surface = m.Surface(
            lambda x, y: axes.c2p(x, y, np.cos(x) * np.sin(y)),
            u_range=[-m.PI, m.PI],
            v_range=[-1.85, 1.85],
            resolution=(26, 15),
            checkerboard_colors=[m.BLUE_D, m.BLUE_E],
            fill_opacity=0.77,
            stroke_width=0.6,
            stroke_color=m.BLUE_B,
        )
        y = m.ValueTracker(0)
        trace = m.VMobject(stroke_color=m.YELLOW_A, stroke_width=5)
        xs = np.linspace(-m.PI, m.PI, 161)

        def slice_at(curve):
            level = y.get_value()
            curve.set_points_as_corners(np.array([axes.c2p(x, level, np.cos(x) * np.sin(level)) for x in xs]))

        slice_at(trace)
        self.play(m.Create(axes), m.FadeIn(surface), run_time=1.3)
        self.play(m.Create(trace))
        trace.add_updater(slice_at)
        self.play(y.animate.set_value(m.PI / 2), run_time=2.2)
        trace.clear_updaters()
        self.wait(0.8)
        self.play(m.FadeOut(surface), run_time=0.8)
        self.move_camera(phi=m.PI / 2, theta=-m.PI / 2, run_time=2.1)
        self.add_fixed_in_frame_mobjects(
            words("At y = π/2, the slice is a cosine.", 27, m.YELLOW_A).set_y(-2.44)
        )
        self.wait(2.1)


class CameraDemo(m.MovingCameraScene):
    """Magnification reveals how closely a circle follows its tangent."""

    def construct(self):
        frame = self.camera.frame
        frame.save_state()
        point = 1.5 * m.UP
        circle = m.Circle(radius=2.2, color=m.BLUE_B).shift(0.7 * m.DOWN)
        line = m.Line(point + 2.8 * m.LEFT, point + 2.8 * m.RIGHT, color=m.GOLD_B)
        marker = m.Dot(point, radius=0.052)
        query = heading("Can a circle look straight?")
        self.add(query)
        self.play(m.Create(circle), m.FadeIn(marker))
        self.play(m.Create(line))
        self.wait(0.8)
        self.add(frame)
        full_width = frame.width

        def scale_strokes(_):
            k = frame.width / full_width
            circle.set_stroke(width=4.2 * k)
            line.set_stroke(width=3 * k)
            marker.scale_to_fit_width(0.104 * k)

        group = m.VGroup(circle, line, marker)
        group.add_updater(scale_strokes)
        self.add(group)
        self.play(m.FadeOut(query), run_time=0.5)
        initial = frame.get_center().copy()
        self.play(
            m.UpdateFromAlphaFunc(
                frame,
                lambda f, u: f.set(width=full_width * 14**-u).move_to(point + (initial - point) * 14**-u),
            ),
            run_time=3.2,
        )
        self.wait(1.3)
        self.play(m.Restore(frame), run_time=1.9)
        group.clear_updaters()
        self.add(heading("A tangent is a local approximation."))
        self.wait(2)
