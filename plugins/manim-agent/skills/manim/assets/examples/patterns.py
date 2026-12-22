"""Parameter-driven motion, sweeps, and a seamless loop zoom (CE 0.22, Cairo)."""
import numpy as np
from manim import *

Text.set_default(font="sans-serif")


class RollingCycloid(Scene):
    """Rolling without slipping: rebuild the wheel from one angle tracker, trace the rim."""

    def construct(self):
        r, x0 = 0.8, -5.0
        ground = Line([x0 - 0.5, -1.5, 0], [x0 + 4 * PI * r + 0.5, -1.5, 0], color=WHITE)
        ticks = VGroup(*[Line(UP * 0.1, DOWN * 0.1).move_to([x0 + 2 * PI * r * k, -1.5, 0])
                         for k in range(3)])
        theta = ValueTracker(0)

        base_center = np.array([x0, -1.5 + r, 0])
        base = VGroup(Circle(radius=r, color=BLUE).move_to(base_center),
                      Line(base_center, base_center + DOWN * r, color=WHITE),
                      Dot(base_center + DOWN * r, color=PURE_YELLOW))
        wheel = base.copy()

        def roll(m):
            th = theta.get_value()
            # Clockwise turn by th about the centre, then translate by arc length r*th.
            m.become(base.copy().rotate(-th, about_point=base_center).shift(RIGHT * r * th))

        wheel.add_updater(roll)
        trace = TracedPath(wheel[2].get_center, stroke_color=PURE_YELLOW, stroke_width=4)
        formula = MathTex(r"P(\theta) = r(\theta - \sin\theta,\ 1 - \cos\theta)",
                          font_size=36).to_edge(UP)

        self.add(ground, ticks, wheel, trace)
        self.play(Write(formula))
        # linear: the trace speed should reflect uniform rolling, not presentation easing.
        self.play(theta.animate.set_value(4 * PI), run_time=6, rate_func=linear)
        wheel.clear_updaters()
        self.wait()


class TimesTableSweep(Scene):
    """Chords i -> k*i (mod N) on a circle; k sweeps continuously, one VMobject holds all chords."""

    def construct(self):
        n, radius = 200, 3.0
        k = ValueTracker(2)
        circle = Circle(radius=radius, color=WHITE).shift(LEFT * 2.6)
        center = circle.get_center()

        def point(i):
            a = PI + TAU * i / n  # start at the left so k=2 gives an upright cardioid
            return center + radius * np.array([np.cos(a), np.sin(a), 0])

        def chords():
            m = VMobject(stroke_color=BLUE, stroke_width=1.2, stroke_opacity=0.8)
            kv = k.get_value()
            for i in range(n):
                m.start_new_path(point(i))
                m.add_line_to(point((i * kv) % n))
            return m

        lines = chords()
        lines.add_updater(lambda m: m.become(chords()))

        label = Text("k =", font_size=36)
        value = DecimalNumber(2, num_decimal_places=2, mob_class=Text, font_size=36, color=PURE_YELLOW)
        value.next_to(label, RIGHT, buff=0.2)
        note = VGroup(Text(f"{n} points on a circle", font_size=22),
                      Text(f"chord: i to k·i (mod {n})", font_size=22)).arrange(DOWN, aligned_edge=LEFT)
        panel = VGroup(VGroup(label, value), note).arrange(DOWN, aligned_edge=LEFT, buff=0.5)
        panel.to_edge(RIGHT, buff=0.8)
        # Updater only changes the value; the anchor is fixed so the digits never wander.
        value.add_updater(lambda d: d.set_value(k.get_value()).next_to(label, RIGHT, buff=0.2))

        self.add(circle, lines, panel)
        self.wait(0.5)
        for target in (3, 4, 5):  # integer stops: cardioid, nephroid, 3-cusp epicycloid...
            self.play(k.animate.set_value(target), run_time=3, rate_func=smooth)
            self.wait(0.5)


def sierpinski(a, b, c, depth):
    """Corner triangles at `depth`, plus the next level's central holes, each as ONE VMobject."""
    tris = [(np.array(a), np.array(b), np.array(c))]
    for _ in range(depth):
        nxt = []
        for p, q, s in tris:
            pq, qs, sp = (p + q) / 2, (q + s) / 2, (s + p) / 2
            nxt += [(p, pq, sp), (pq, q, qs), (sp, qs, s)]
        tris = nxt

    def polys(triples, color):
        m = VMobject(fill_color=color, fill_opacity=1, stroke_width=0)
        for p, q, s in triples:  # one subpath per triangle: thousands of shapes, one mobject
            m.start_new_path(p)
            m.add_line_to(q)
            m.add_line_to(s)
            m.add_line_to(p)
        return m

    holes = [((p + q) / 2, (q + s) / 2, (s + p) / 2) for p, q, s in tris]
    return polys(tris, PURE_YELLOW), polys(holes, BLACK)


class SierpinskiLoopZoom(MovingCameraScene):
    """Zoom x2 about the fixed point of one similarity map. The next level's holes fade in
    (black on the black background) during the zoom, so the last frame equals the first exactly."""

    def construct(self):
        h0 = config.frame_height
        side = 0.95 * h0 * 2 / np.sqrt(3)
        # Base flush with the frame's bottom edge and zoom about the apex C (fixed point of
        # p -> C + (p - C) / 2). With a wide frame, any other choice lets a neighbouring
        # sub-triangle into the final frame, so it would not match the first one.
        A = np.array([-side / 2, -h0 / 2, 0])
        B = A + RIGHT * side
        C = A + np.array([side / 2, side * np.sqrt(3) / 2, 0])
        # Depth from output resolution: finest triangles ~6 px tall, so they stay crisp.
        depth = max(4, int(np.log2(0.95 * config.pixel_height / 6)))
        solid, holes = sierpinski(A, B, C, depth)
        s = ValueTracker(0)
        holes.add_updater(lambda m: m.set_fill(opacity=s.get_value()))
        self.add(solid, holes)

        frame = self.camera.frame
        c0 = frame.get_center().copy()
        # Exponential zoom: constant perceived speed, so the loop seam has no speed jump.
        frame.add_updater(lambda f: f.set(height=h0 * 2 ** -s.get_value())
                          .move_to(C + (c0 - C) * 2 ** -s.get_value()))
        self.add(frame)  # the frame is not a scene member by default; its updater would never run
        self.play(s.animate.set_value(1), run_time=4, rate_func=linear)
