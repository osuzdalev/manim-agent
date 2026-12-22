"""Hear equal-amplitude sinusoids first, then explain their changing amplitude.

In a frame rotating with the lower tone, the complex amplitude of the sum
is 1 + exp(2πi Δf t). Only its length matters. The moving arrow, trace and
actual PCM samples use the same frequencies. No carrier is animated at
220 frames per second on a 30 fps display.
"""

import manim as m
import numpy as np
from film_tools import BAD, FOCUS, LABEL, MAIN, TINT, Score, label, light, ramp, segments, title

LOW, HIGH, SUM = MAIN, BAD, FOCUS
BASE = 220
FIRST, SECOND = 1, 2
REAL_TIME = [(32.6, FIRST), (40.6, SECOND)]
DURATION = 49.0


def signal(t, hz):
    return np.sin(m.TAU * hz * t)


def pair(t, difference):
    return signal(t, BASE) + signal(t, BASE + difference)


def amplitude(t, difference):
    """Amplitude divided by the maximum possible value for two equal tones."""
    return np.abs(np.cos(np.pi * difference * t))


def music():
    s = Score(DURATION)

    # No accompaniment under the demonstrations. Use the same signal in
    # both ears. Panning one frequency to each ear would change the experiment.
    def play_note(start, length, f):
        t = np.arange(round(length * s.rate)) / s.rate
        env = ramp(t, 0, 0.045) * ramp(length - t, 0, 0.07)
        s.mix(start, env * f(t))

    play_note(0, 4, lambda t: 0.155 * pair(t, FIRST) * (0.25 + 0.75 * ramp(t, 0.75, 1.15)))
    play_note(6.2, 1.6, lambda t: 0.215 * signal(t, BASE))
    play_note(9, 1.6, lambda t: 0.215 * signal(t, BASE + FIRST))
    for start, diff in REAL_TIME:
        play_note(start, 4, lambda t, diff=diff: 0.16 * pair(t, diff))
    return s


def point(phi):
    return np.array([np.cos(phi), np.sin(phi), 0])


def line(points, color, width=3, opacity=1):
    return m.VMobject(stroke_color=color, stroke_width=width, stroke_opacity=opacity).set_points_as_corners(
        points
    )


class Envelope(m.VGroup):
    """One linear time scale, reused unchanged when the frequency gap doubles."""

    def __init__(self, x=-0.42, width=6.62, base=-1.38, height=2.28):
        super().__init__()
        self.zero = x * m.RIGHT + base * m.UP
        self.span, self.gain = width, height
        axes = m.VGroup(
            m.Line(self.zero, self.zero + width * m.RIGHT, stroke_width=2),
            m.Line(self.zero, self.zero + height * m.UP, stroke_width=2),
        )
        ticks = m.VGroup()
        for i in range(5):
            p = self.zero + m.RIGHT * i * width / 4
            ticks.add(
                m.Line(p - 0.07 * m.UP, p + 0.07 * m.UP, stroke_width=2),
                label(str(i) if i < 4 else "4 s", 22).move_to(p + 0.31 * m.DOWN),
            )
        mid = self.zero + width / 2 * m.RIGHT
        guide = m.DashedLine(
            self.zero + height * m.UP,
            self.zero + width * m.RIGHT + height * m.UP,
            dash_length=0.075,
            color=LABEL,
            stroke_width=1.35,
        )
        self.add(
            axes, ticks, guide, label("Combined amplitude", 25, SUM).move_to(mid + (height + 0.49) * m.UP)
        )

    def pos(self, t, diff):
        t = np.asarray(t)
        return (
            self.zero
            + (self.span * t / 4)[..., None] * m.RIGHT
            + (self.gain * amplitude(t, diff))[..., None] * m.UP
        )


def opening():
    """The mirrored outlines bound the oscillation. The thin bars show its extent."""
    x = np.linspace(-5.95, 5.95, 401)
    time = np.linspace(0, 4, len(x))
    extent = 1.55 * amplitude(time, FIRST)
    a = np.column_stack((x, extent, np.zeros_like(x)))
    b = a * np.array([1, -1, 1])
    stripes = m.VMobject(stroke_color=SUM, stroke_opacity=0.5, stroke_width=1.8)
    segments(stripes, a[::2], b[::2])
    contour = m.VGroup(line(a, SUM, 2.8), line(b, SUM, 2.8), stripes)
    ghosts = m.VGroup(*[line(points, SUM, 12, 0.16) for points in (a, b)])
    axis = m.Line(6.23 * m.LEFT, 6.23 * m.RIGHT, color=LABEL, stroke_width=1.5)
    cursor = m.VGroup(
        m.Line(2 * m.DOWN, 2 * m.UP, stroke_width=2.5), light(m.ORIGIN, SUM), light(m.ORIGIN, SUM)
    )

    def scan(group, alpha):
        x0 = (2 * alpha - 1) * 5.95 * m.RIGHT
        edge = 1.55 * amplitude(4 * alpha, FIRST) * m.UP
        group[0].move_to(x0)
        group[1].move_to(x0 + edge)
        group[2].move_to(x0 - edge)

    scan(cursor, 0)
    return m.VGroup(axis, ghosts, contour), cursor, m.UpdateFromAlphaFunc(cursor, scan, rate_func=m.linear)


def tone_row(hz, y, color):
    center = np.array([-4.67, y, 0])
    x0 = -2.96
    t = np.linspace(0, 0.018, 361)
    amp = 0.73
    xy = np.column_stack((x0 + t * 490, y + amp * signal(t, hz), np.zeros_like(t)))
    trace = line(xy, color, 3.8)
    axis = m.Line([x0, y, 0], [xy[-1, 0], y, 0], color=LABEL, stroke_width=1.6)
    disk = m.Circle(radius=amp, color=color, stroke_width=2.5).move_to(center)
    name = m.MathTex(str(hz), r"\ \text{Hz}", color=color, font_size=36).move_to(center + 1.03 * m.UP)
    return m.VGroup(axis, disk, name), trace, center


def orbit(center, hz, color):
    """Rotate exactly one cycle. The projection is the matching point on the wave."""
    arm = m.Arrow(center, center + 0.73 * m.RIGHT, buff=0, color=color, stroke_width=4)
    guide = m.Line(center, center + m.RIGHT, stroke_width=1.35, color=LABEL)
    dot = light(center, color, 0.054)
    cursor = m.VGroup(arm, guide, dot)

    def advance(_, alpha):
        tip = center + 0.73 * point(m.TAU * alpha)
        p = np.array([-2.96 + 490 * alpha / hz, tip[1], 0])
        arm.put_start_and_end_on(center, tip)
        guide.put_start_and_end_on(tip, p)
        dot.move_to(p)

    advance(cursor, 0)
    return cursor, m.UpdateFromAlphaFunc(cursor, advance, rate_func=m.linear)


class Phasors(m.VGroup):
    """A fixed arrow and a rotating one. The yellow length drives the graph."""

    def __init__(self):
        super().__init__()
        unit = 1.52
        self.hinge = 3.90 * m.LEFT + 0.18 * m.DOWN
        self.left = self.hinge + unit * m.LEFT
        self.unit = unit
        ring = m.Circle(radius=unit, stroke_color=LABEL, stroke_width=1.8).move_to(self.hinge)
        ticks = np.arange(60) * m.TAU / 60
        radial = np.stack([point(a) for a in ticks])
        scale = np.where(np.arange(60) % 5 == 0, 0.11, 0.05)
        dial = segments(
            m.VMobject(stroke_color=LABEL, stroke_width=1.7),
            self.hinge + radial * unit,
            self.hinge + radial * (unit + scale[:, None]),
        )
        blue = m.Arrow(
            self.left, self.hinge, color=LOW, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.14
        )
        self.red = m.Arrow(
            self.hinge,
            self.hinge + unit * m.RIGHT,
            color=HIGH,
            buff=0,
            stroke_width=5,
            max_tip_length_to_length_ratio=0.14,
        )
        self.span = m.VMobject(stroke_color=SUM, stroke_width=10).set_z_index(-1)  # under the arrows, so hues never mix
        self.tip = light(self.hinge, SUM, 0.061)
        self.add(ring, dial, self.span, blue, self.red, m.Dot(self.hinge, radius=0.045), self.tip)
        self.turn(0)

    def turn(self, cycles):
        p = self.hinge + self.unit * point(m.TAU * cycles)
        self.red.put_start_and_end_on(self.hinge, p)
        segments(self.span, self.left[None, :], p[None, :])
        self.tip.move_to(p)


def demonstration(dial, chart, diff, seconds, start=0):
    """Reveal the trace from the same clock that updates the two-tone sum."""
    path = m.VMobject(stroke_color=SUM, stroke_width=4.2)
    under = m.VMobject(stroke_width=0, fill_color=SUM, fill_opacity=TINT)
    trace = m.VGroup(under, path, light(m.ORIGIN, SUM, 0.066))

    def update(group, alpha):
        t = start + alpha * seconds
        ts = np.linspace(0, t, max(2, round(160 * t) + 1))
        points = chart.pos(ts, diff)
        group[0].set_points_as_corners(
            np.vstack((chart.zero, points, [points[-1, 0], chart.zero[1], 0], chart.zero))
        )
        group[1].set_points_as_corners(points)
        group[2].move_to(points[-1])

    update(trace, 0)
    return trace, (
        m.UpdateFromAlphaFunc(trace, update, rate_func=m.linear),
        m.UpdateFromAlphaFunc(dial, lambda d, u: d.turn((start + u * seconds) * diff), rate_func=m.linear),
    )


def difference_equation(diff):
    parts = m.MathTex(str(BASE + diff), "-", str(BASE), "=", str(diff), r"\ \text{Hz}", font_size=45)
    parts[0].set_color(HIGH)
    parts[2].set_color(LOW)
    parts[4:].set_color(SUM)
    return parts.move_to([-3.90, -2.43, 0])


class HearingBeats(m.Scene):
    def construct(self):
        music().play(self, under_voice=0.84)
        self.next_section("Listen")
        headline = title("Can you hear the pulse?")
        waves, cursor, glide = opening()
        prompt = label("Two steady tones, played together.", 28).set_y(-2.87)
        self.add(headline, waves, prompt)
        self.play(glide, run_time=4)
        self.play(m.FadeOut(headline, waves, cursor, prompt), run_time=0.6)
        self.next_section("One turn per cycle")
        low, low_trace, center_a = tone_row(BASE, 1.05, LOW)
        high, high_trace, center_b = tone_row(BASE + FIRST, -1.35, HIGH)
        heading = title("The two notes on their own", size=43)
        foot = label("18 milliseconds of sound", 24, LABEL).move_to([1.45, -2.85, 0])
        self.play(m.FadeIn(heading, low, foot), run_time=0.6)
        self.wait(1)
        self.play(m.Create(low_trace, rate_func=m.linear), run_time=1.6)
        self.play(m.FadeIn(high), run_time=1.2)
        self.play(m.Create(high_trace, rate_func=m.linear), run_time=1.6)
        new_heading = title("One cycle is one turn.", size=43)
        self.play(m.FadeOut(heading), run_time=0.4)
        self.play(m.FadeIn(new_heading), run_time=0.4)
        a, blue_move = orbit(center_a, BASE, LOW)
        b, red_move = orbit(center_b, BASE + FIRST, HIGH)
        self.play(blue_move, red_move, run_time=3.2)

        self.next_section("Follow the lower frequency")
        dial, chart = Phasors(), Envelope()
        equation = difference_equation(FIRST)
        take = title("Turn with the blue arrow.", size=43)
        legend = label("Slow motion", 24, LABEL).set_y(2.42)
        self.play(m.FadeOut(foot, high_trace, low_trace, low, high, new_heading, a[1:], b[1:]), run_time=0.6)
        # Establish head-to-tail addition with a static example. It is
        # otherwise easy to mistake the amplitude for the red arrow alone.
        add = title("Add the two arrows tip to tail.", size=43)
        distance = label("Length of the sum", 30, SUM).move_to([2.5, 0.63, 0])
        amplitude_label = label("=  combined amplitude", 30).move_to([2.95, -0.07, 0])
        dial.turn(0.23)
        self.play(
            m.ReplacementTransform(a[0], dial[3]),
            m.ReplacementTransform(b[0], dial.red),
            m.FadeIn(add),
            run_time=1.4,
        )
        self.play(m.Create(dial.span), m.FadeIn(dial.tip, distance), run_time=0.8)
        self.play(m.FadeIn(amplitude_label), run_time=0.8)
        self.wait(1.6)
        self.play(m.FadeOut(add, distance, amplitude_label), run_time=0.6)
        self.add(dial)
        self.play(
            m.FadeIn(take, legend, equation),
            m.UpdateFromAlphaFunc(dial, lambda d, u: d.turn(0.23 * (1 - u))),
            run_time=1.8,
        )
        self.play(m.FadeIn(chart), run_time=0.4)
        partial, show_half = demonstration(dial, chart, FIRST, 0.5)
        self.play(*show_half, run_time=4)
        cancelled = label("The arrows cancel.", 26, SUM).move_to([2.9, -2.43, 0])
        self.play(m.FadeIn(cancelled), run_time=0.6)
        self.play(m.FadeOut(cancelled), run_time=0.4)
        trace, complete = demonstration(dial, chart, FIRST, 0.5, start=0.5)
        self.remove(partial)
        self.play(*complete, run_time=4)

        self.next_section("Real time")
        one = title("One extra turn per second", size=43)
        now = label("Real time", 24, LABEL).set_y(2.42)
        self.play(m.FadeOut(legend, take, trace), run_time=0.4)
        self.play(m.FadeIn(one, now), run_time=0.6)
        for start, diff in REAL_TIME:
            if abs(self.time - start) > 0.085:
                raise ValueError(f"Audio and visual clocks differ at {self.time:.3f}. Expected {start} s.")
            trace, draw = demonstration(dial, chart, diff, 4)
            self.play(*draw, run_time=4)
            if diff == FIRST:
                query = title("What if we raise the second note?", size=41)
                equation2 = difference_equation(SECOND)
                self.play(m.FadeOut(one, now, trace), run_time=0.4)
                self.play(m.FadeIn(query), m.TransformMatchingTex(equation, equation2), run_time=1.4)
                self.wait(1)
                self.play(m.FadeOut(query), run_time=0.6)
                two = title("Two extra turns per second", size=43)
                self.play(m.FadeIn(two, now), run_time=0.6)
        formula = m.MathTex(
            r"f_{\mathrm{beat}}", "=", r"\lvert", "f_2", "-", "f_1", r"\rvert", font_size=56
        ).set_y(2.82)
        formula[0].set_color(SUM)
        formula[3].set_color(HIGH)
        formula[5].set_color(LOW)
        result = label("Two beats per second", 27, SUM).move_to([2.9, -2.43, 0])
        self.play(m.FadeOut(two, now), run_time=0.4)
        self.play(m.FadeIn(formula, result), run_time=0.8)
        self.wait(3.2)
