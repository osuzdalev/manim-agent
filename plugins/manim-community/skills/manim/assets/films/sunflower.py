"""Two spiral families, one divergence angle. A Vogel model, not a growth law.

The angle between seeds n and n + k is k times the golden angle, modulo
one turn. Label the signed remainder, trace *one* residue class, then draw
the k disjoint classes. Every luminous marker lands on an actual seed.
"""

import manim as m
import numpy as np
from film_tools import Score, fit, label, light, ramp, title, until

N = 610
ANGLE = np.pi * (3 - np.sqrt(5))
ORIGIN = m.LEFT * 2.95
COLUMN = 3.62
RADIUS = 3.34


def pitch(count):
    # The outermost seed has a semimajor axis of 0.73 grid units.
    return RADIUS / (np.sqrt(max(5, count) - 0.5) + 0.73)


STEP = pitch(N)
GOLD, SKY = m.GOLD_A, m.TEAL_A
DURATION = 51.4


def shift_for(stride):
    angle = stride * ANGLE
    turns = round(angle / m.TAU)
    return turns, angle - turns * m.TAU


def polar(angle):
    return np.stack((np.cos(angle), np.sin(angle), np.zeros_like(angle)), axis=-1)


def seed(index, scale=STEP):
    n = np.asarray(index)
    return ORIGIN + scale * np.sqrt(n[..., None] + 0.5) * polar(n * ANGLE)


def arm(start, stride, t):
    """Continuous guide interpolating the discrete seeds, using the small turn."""
    _, drift = shift_for(stride)
    t = np.asarray(t)
    return ORIGIN + STEP * np.sqrt(start + stride * t[..., None] + 0.5) * polar(start * ANGLE + drift * t)


def layout(obj, y=0, width=5.8):
    return fit(obj, width).move_to([COLUMN, y, 0])


def lines(*words, size=44):
    return m.VGroup(*(title(word, size=size) for word in words)).arrange(m.DOWN, buff=0.16)


def sprout(index, scale):
    return m.Dot(seed(index, scale), radius=0.24, color=m.BLUE_B).set_z_index(2)


class Disk(m.VGroup):
    """A small number of vector batches. Keep the seeds sharp at any resolution."""

    def __init__(self):
        super().__init__()
        n = np.arange(N)
        self.sites = seed(n, 1) - ORIGIN
        self.bands = []
        # Elliptical kernels, gently lit at top left. The colour and size
        # describe position only. The stride is introduced as a brighter line.
        shape = m.Circle(radius=1, num_components=5).points
        theta = n * ANGLE
        along, across = polar(theta), polar(theta + m.PI / 2)
        offsets = (
            0.73 * shape[None, :, :1] * along[:, None, :] + 0.63 * shape[None, :, 1:2] * across[:, None, :]
        )
        stops = [m.TEAL_D, m.BLUE_D, m.BLUE_C, m.TEAL_C, m.BLUE_D, m.BLUE_E]
        colors = m.color_gradient(stops, 18)
        for i, ids in enumerate(np.array_split(n, len(colors))):
            body = m.VMobject(stroke_width=0, fill_opacity=1, fill_color=colors[i])
            sheen = m.VMobject(
                stroke_width=0, fill_opacity=0.45, fill_color=m.interpolate_color(colors[i], m.BLUE_A, 0.85)
            )
            self.add(body, sheen)
            self.bands.append((body, sheen, ids, offsets[ids]))
        self.grow(N)

    def grow(self, visible):
        # A camera pullback expressed in scene coordinates, leaving type fixed.
        scale = pitch(visible)
        size = min(scale, 0.36 + 0.35 * ramp(visible, 5, 28))
        for body, sheen, ids, kernels in self.bands:
            if ids[0] >= visible:
                body.clear_points()
                sheen.clear_points()
                continue
            # Skip unborn seeds altogether. Even zero-area paths can enlarge
            # the computed bounds and mislead a later auto-zoom or alignment.
            active = int(np.searchsorted(ids, visible, side="left"))
            ids, kernels = ids[:active], kernels[:active]
            centers = self.sites[ids, None, :]
            progress = ramp(visible - ids)[:, None, None]
            base = ORIGIN + scale * centers
            body.set_points((base + size * kernels * progress).reshape(-1, 3))
            offset = 0.64 * kernels + np.array([-0.10, 0.12, 0])
            sheen.set_points((base + size * offset * progress).reshape(-1, 3))


def family(stride, color, start=0, width=1.6):
    """One smooth guide for every possible remainder modulo stride."""
    result = m.VGroup()
    for i in range(stride):
        first = (i + start) % stride
        count = (N - 1 - first) // stride
        path = m.VMobject(stroke_color=color, stroke_width=width, stroke_opacity=0.68)
        path.set_points_smoothly(arm(first, stride, np.linspace(0, count, 3 * count + 1)))
        result.add(path)
    return result


def trail(stride, color, numbers=None):
    """Follow a single strand with a light. Integer t is an exact seed."""
    last = (N - 1) // stride
    line = m.VMobject(stroke_width=4, stroke_color=color).set_z_index(3)
    head = light(seed(0), color, 0.076).set_z_index(5)
    visits = m.VGroup(*[m.Dot(seed(i), color=color, radius=0.081) for i in range(0, N, stride)]).set_z_index(
        4
    )
    track = m.VGroup(line, visits, head)

    def progress(alpha):
        # Slow down for the first three hops while their indices light up.
        if numbers is None:
            return alpha * last
        return alpha * 3 / 0.45 if alpha <= 0.45 else 3 + (last - 3) * (alpha - 0.45) / 0.55

    def mark_numbers(obj, alpha):
        for i, term in enumerate(obj):
            term.set_color(color if progress(alpha) >= i / 2 else m.GREY_B)

    def follow(_, alpha):
        t = progress(alpha)
        coords = arm(0, stride, np.linspace(0, t, 110))
        line.set_points_as_corners(coords)
        for i, visit in enumerate(visits):
            visit.set_opacity(float(ramp(t - i, -0.2, 0.05)))
        head.move_to(coords[-1])

    follow(track, 0)
    move = m.UpdateFromAlphaFunc(track, follow)
    if numbers is not None:
        mark_numbers(numbers, 0)
        return track, m.AnimationGroup(move, m.UpdateFromAlphaFunc(numbers, mark_numbers))
    return track, move


def music():
    s = Score(DURATION)
    # Keep one interval for each counting direction. They finally coexist.
    gold, green = (52, 59), (54, 61)
    s.harmony(0.06, gold, duration=3.5, pan=-0.22)
    s.harmony(1.8, green, duration=2.5, pan=0.22)
    s.harmony(7.0, (47, 54), duration=1.5, level=0.062)
    s.harmony(15.4, (40, 52, 59, 66), duration=2.2, level=0.075)
    s.harmony(23.62, gold, duration=1.6, level=0.07)
    for onset, strand, side in [(28.0, gold, -0.22), (36.0, green, 0.22)]:
        s.harmony(onset, strand, duration=1.7, pan=side)
        s.harmony(onset + 2.8, (40, 47, *strand), duration=2.5, level=0.082, pan=side)
    s.harmony(46.4, (40, 47, *gold, *green), duration=4.8, level=0.092)
    return s


class SunflowerTurns(m.Scene):
    def construct(self):
        music().play(self)
        self.next_section("Which way?")
        disk = Disk()
        first, follow = trail(21, GOLD)
        second, follow_other = trail(34, SKY)
        question = layout(lines("Which way do", "the spirals turn?", size=47), 0.45)
        model = layout(label("A sunflower model", 26, m.BLUE_B), -1.02)
        self.add(disk, question, model)
        self.play(follow, run_time=1.8)
        self.play(follow_other, run_time=1.8)
        self.wait(0.6)
        self.next_section("One rule")
        self.play(m.FadeOut(disk, first, second, question, model), run_time=0.6)
        scale = pitch(5)
        direction = m.ValueTracker(0)
        origin = m.Dot(ORIGIN, color=m.WHITE, radius=0.052)
        arm_line = m.Line(ORIGIN, ORIGIN + m.RIGHT * 2.85, color=m.GREY_B, stroke_width=1.9)
        arm_line.add_updater(
            lambda line: line.put_start_and_end_on(ORIGIN, ORIGIN + 2.85 * polar(direction.get_value()))
        )
        previous = arm_line.copy().clear_updaters().set_stroke(m.BLUE_D)
        sprouted = m.VGroup(*[sprout(i, scale) for i in range(5)])
        one = layout(lines("Turn by the", "golden angle."), 1.45)
        alpha = layout(m.MathTex(r"\alpha", r"\approx", r"137.508^\circ", font_size=60), -0.02)
        alpha[0].set_color(GOLD)
        next_seed = layout(label("Place the next seed farther out.", 25), -1.32)
        self.play(m.FadeIn(origin, arm_line, sprouted[0], one), run_time=0.6)
        self.add(previous)
        arc = m.Arc(radius=0.47, start_angle=0, angle=ANGLE, arc_center=ORIGIN, color=GOLD, stroke_width=4)
        glyph = m.MathTex(r"\alpha", color=GOLD, font_size=38).move_to(ORIGIN + 0.97 * polar(ANGLE / 2))
        self.play(direction.animate.set_value(ANGLE), m.Create(arc), m.FadeIn(alpha), run_time=1.6)
        self.play(m.FadeIn(sprouted[1], glyph, next_seed), run_time=0.6)
        self.play(m.FadeOut(glyph), run_time=0.4)
        for n in (2, 3, 4):
            self.play(
                m.Rotate(arc, angle=ANGLE, about_point=ORIGIN),
                m.Rotate(previous, angle=ANGLE, about_point=ORIGIN),
                direction.animate.set_value(n * ANGLE),
                run_time=0.8,
            )
            self.play(m.FadeIn(sprouted[n]), run_time=0.2)
        arm_line.clear_updaters()
        self.next_section("Scale up")
        disk.grow(5)
        how = layout(lines("Every step turns", "the same way."), 1.45)
        why = layout(lines("Why do we see", "two directions?", size=35), -1.52)
        self.play(
            m.FadeOut(arc, previous, origin, arm_line, one, next_seed),
            m.ReplacementTransform(
                sprouted, m.VGroup(*[m.Dot(seed(i, scale), radius=0.24, color=m.TEAL_D) for i in range(5)])
            ),
            run_time=0.6,
        )
        # Switch to a batched view before hundreds of points appear.
        self.clear()
        self.add(alpha, disk)
        self.play(
            m.FadeIn(how),
            m.UpdateFromAlphaFunc(disk, lambda obj, u: obj.grow(5 * (N / 5) ** u), rate_func=m.smooth),
            run_time=3.8,
        )
        self.play(m.FadeIn(why), run_time=1)

        # The disk stays pixel-for-pixel stationary for both counting rules.
        self.play(
            m.FadeOut(how, why), alpha.animate.set_y(2.84).scale(0.7), disk.animate.fade(0.40), run_time=0.6
        )
        self.next_section("Find a near return")
        center = np.array([COLUMN, -0.04, 0])
        base = m.DashedLine(
            ORIGIN, ORIGIN + (RADIUS + 0.18) * m.RIGHT, color=m.WHITE, dash_length=0.065, stroke_width=2.1
        )
        compass = m.Circle(radius=1.43, stroke_color=m.BLUE_B, stroke_width=2).move_to(center)
        guide = m.DashedLine(
            center, center + 1.77 * m.RIGHT, dash_length=0.07, stroke_width=1.8, color=m.WHITE
        )
        direction_label = layout(label("Starting direction", 25), 1.77)
        start_dot = light(seed(0), m.WHITE, 0.065)
        until(self, 18.2, m.Create(base), m.Create(guide), m.FadeIn(start_dot, direction_label))
        until(self, 19.54, m.Create(compass))
        theta = 20 * ANGLE
        spoke = m.Line(center, center + 1.43 * polar(theta), color=GOLD, stroke_width=4)
        hand = m.VGroup(spoke, light(spoke.get_end(), GOLD, 0.066))
        spot = light(seed(20), GOLD, 0.075)
        twenty = layout(label("20 steps", 29), -2.12)
        until(self, 20.86, m.FadeIn(spot, twenty, hand))
        until(self, 22.09)
        count = layout(label("21 steps", 29, GOLD), -2.12)

        # The inset shows direction only. The seed marker also moves outward.
        def next_position(obj, u):
            obj.move_to(ORIGIN + STEP * np.sqrt(20.5 + u) * polar(theta + u * ANGLE))

        until(
            self,
            23.62,
            m.Rotate(hand, angle=ANGLE, about_point=center),
            m.UpdateFromAlphaFunc(spot, next_position),
            m.FadeOut(twenty),
        )
        small_angle = m.Arc(
            radius=1.0, start_angle=0, angle=shift_for(21)[1], arc_center=center, color=GOLD, stroke_width=5
        )
        remainder = layout(m.MathTex(r"+7.66^\circ", color=GOLD, font_size=41), -2.88)
        until(self, 24.36, m.Create(small_angle), m.FadeIn(count, remainder))
        until(self, 25.71)
        until(
            self,
            26.4,
            m.FadeOut(
                spot, count, remainder, small_angle, hand, base, start_dot, direction_label, compass, guide
            ),
        )
        for k, color in [(21, GOLD), (34, SKY)]:
            self.next_section(f"Count by {k}")
            turns, delta = shift_for(k)
            sign = "+" if delta > 0 else "-"
            way = "counterclockwise" if delta > 0 else "clockwise"
            ordinal = "21st" if k == 21 else "34th"
            phrase = layout(title(f"Every {ordinal} seed", size=41), 1.73)
            expr = layout(
                m.MathTex(
                    rf"{k}\alpha",
                    r"\approx",
                    rf"{turns}\ \text{{turns}}",
                    sign,
                    rf"{abs(np.degrees(delta)):.2f}^\circ",
                    font_size=39,
                ),
                0.75,
            )
            expr[0].set_color(color)
            expr[3:].set_color(color)
            how_far = layout(
                m.MathTex(
                    "0", r"\to", str(k), r"\to", str(2 * k), r"\to", str(3 * k), r"\to\cdots", font_size=36
                ),
                -0.21,
            )
            step = layout(label(way.capitalize(), 30, color), -1.42)
            family_label = layout(label(f"{k} possible starts", 25), -2.35)
            trace, draw = trail(k, color, numbers=how_far)
            paths = family(k, color)
            self.play(m.FadeIn(phrase, how_far), run_time=0.8)
            self.play(m.FadeIn(expr), run_time=0.8)
            self.play(draw, m.FadeIn(step), run_time=2.2)
            self.wait(0.6)
            self.play(
                m.LaggedStart(*[m.Create(p) for p in paths[1:]], lag_ratio=0.04),
                m.FadeIn(family_label),
                run_time=1.6,
            )
            self.wait(1.2)
            self.play(m.FadeOut(paths[1:], trace, phrase, how_far, expr, step, family_label), run_time=0.8)

        self.next_section("Both directions")
        heading = layout(lines("One pattern,", "two directions."), 1.62)
        sign21 = layout(
            m.MathTex(r"21\ \text{steps}", r"\longrightarrow", r"+7.66^\circ", color=GOLD, font_size=43), 0.12
        )
        sign34 = layout(
            m.MathTex(r"34\ \text{steps}", r"\longrightarrow", r"-4.74^\circ", color=SKY, font_size=43), -0.8
        )
        takeaway = layout(lines("All we changed was", "how we counted.", size=33), -2.20)
        a, b = family(21, GOLD, width=1.12), family(34, SKY, width=1.12)
        a.set_stroke(opacity=0.38)
        b.set_stroke(opacity=0.38)
        self.play(m.FadeOut(alpha), m.FadeIn(heading), run_time=0.8)
        _, paint = trail(21, GOLD)
        _, paint2 = trail(34, SKY)
        self.play(paint, m.FadeIn(sign21), run_time=1.6)
        self.play(paint2, m.FadeIn(sign34), run_time=1.6)
        self.play(m.FadeIn(takeaway), m.Create(a), m.Create(b), run_time=2.4)
        self.wait(2.6)
