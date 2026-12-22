"""An elliptical mirror. Once-reflected light travels the same distance from focus to focus.

Use constant *distance*, even across a bounce. In the last shot the moving
front is the locus of rays that have travelled the same distance. The drawn
rays sample the mirror uniformly in its parameter, not in optical power.
"""

import manim as m
import numpy as np
from film_tools import Score, label, light, segments, title

MAJOR, MINOR = 4.8, 2.36
C = np.sqrt(MAJOR**2 - MINOR**2)
CENTER = m.UP * 0.06
A, B = CENTER + C * m.LEFT, CENTER + C * m.RIGHT
INCOMING, OUTGOING, SPOT = m.BLUE_B, m.GOLD_B, m.YELLOW_A
RULER = 2.83 * m.DOWN
DURATION = 35.0


def boundary(theta):
    t = np.asarray(theta)
    return CENTER + np.stack((MAJOR * np.cos(t), MINOR * np.sin(t), np.zeros_like(t)), axis=-1)


def outward(p):
    normal = (p - CENTER) / np.array([MAJOR**2, MINOR**2, 1])
    return normal / np.linalg.norm(normal, axis=-1, keepdims=True)


def at_distance(hits, distance):
    """Exact unit-speed travel along A → P → B for one or many mirror points."""
    d = np.clip(distance, 0, 2 * MAJOR)
    first = np.linalg.norm(hits - A, axis=-1, keepdims=True)
    second = np.linalg.norm(B - hits, axis=-1, keepdims=True)
    return A + np.minimum(1, d / first) * (hits - A) + np.clip((d - first) / second, 0, 1) * (B - hits)


def flash_rays(hits, dense=False):
    """Tail intervals split at the mirror. No shortcut through the corner."""
    hits = np.atleast_2d(hits)
    d1 = np.linalg.norm(hits - A, axis=1, keepdims=True)
    length = 2 * MAJOR
    parts = 9
    tail = 1.65 if dense else 1.25
    trails = m.VGroup()
    for i in range(parts):
        k = 1 - i / parts
        color = m.interpolate_color(m.BLUE_D, SPOT, k**2.5) if dense else SPOT
        trails.add(
            m.VMobject(
                stroke_color=color,
                stroke_opacity=k * (0.8 if dense else 1),
                stroke_width=(1.8 if dense else 6.0) * (0.4 + k * 0.6),
            )
        )
    if dense:
        heads = m.VGroup(
            m.VMobject(stroke_color=m.GOLD_B, stroke_width=10, stroke_opacity=0.16),
            m.VMobject(stroke_color=m.YELLOW_A, stroke_width=3.0),
        )
    else:
        heads = m.VGroup(*[light(A, SPOT, 0.064) for _ in hits])
    group = m.VGroup(trails, heads).set_z_index(4)

    def update(_, alpha):
        d = length * alpha
        front = at_distance(hits, d)
        right = front
        for i, band in enumerate(trails):
            lo = d - (i + 1) * tail / parts
            hi = lo + tail / parts
            left = at_distance(hits, lo)
            # If a bounce falls in this interval, break the segment into two.
            vertex = np.where(d1 < lo, left, np.where(d1 > hi, right, hits))
            segments(band, np.vstack((left, vertex)), np.vstack((vertex, right)))
            right = left
        if dense:
            for head in heads:
                segments(head, at_distance(hits, d - 0.055), front)
        else:
            for head, pt in zip(heads, front, strict=True):
                head.move_to(pt)

    update(group, 0)
    return m.UpdateFromAlphaFunc(group, update, rate_func=m.linear), group


def proof_angle(p):
    normal = outward(p)
    tangent = np.array([-normal[1], normal[0], 0])
    line = m.Line(p - 1.17 * tangent, p + 1.17 * tangent, stroke_width=2.2)
    guide = m.DashedLine(
        p + normal * 0.37, p - normal * 2.18, dash_length=0.095, stroke_width=2, color=m.GREY_B
    )

    def angle(v):
        return np.arctan2(v[1], v[0])

    n = angle(-normal)
    pieces = m.VGroup()
    for v in (A - p, B - p):
        delta = (angle(v) - n + np.pi) % m.TAU - np.pi
        arc = m.Arc(radius=0.7, start_angle=n, angle=delta, arc_center=p, color=m.YELLOW, stroke_width=3.6)
        mid = n + delta / 2
        text = m.MathTex(r"\theta", font_size=36, color=m.YELLOW)
        text.move_to(p + 1.05 * np.array([np.cos(mid), np.sin(mid), 0]))
        pieces.add(arc, text)
    return m.VGroup(line, guide), pieces


def music():
    s = Score(DURATION)
    # The same two pitches travel from left to right. Only the arrivals
    # resolve them. Leave the reflection argument in quiet.
    s.harmony(0.04, (48, 55, 62, 67), duration=3.0, level=0.064)
    s.harmony(2.6, (55, 62), duration=1.6, pan=-0.42)
    s.harmony(6.2, (55, 62, 69, 71), duration=2.15, level=0.105, pan=0.42)
    s.harmony(10.8, (50, 57, 64), duration=1.9, level=0.070)
    s.harmony(24.6, (55, 62, 69, 71), duration=1.6, pan=0.42)
    s.harmony(27, (55, 62), duration=2.4, pan=-0.42)
    s.harmony(31.8, (43, 55, 62, 69, 71), duration=3.1, level=0.105, pan=0.42)
    return s


class EllipticMirror(m.Scene):
    def construct(self):
        music().play(self)
        self.next_section("The race")
        glass = m.Ellipse(width=2 * MAJOR, height=2 * MINOR, stroke_width=2.7, color=m.BLUE_A).move_to(CENTER)
        rim = glass.copy().set_stroke(m.BLUE_D, width=11, opacity=0.22)
        edge = glass.copy().scale(1.026).set_stroke(m.BLUE_D, width=1.3, opacity=0.65)
        mirror = m.VGroup(rim, edge, glass)
        pins = m.VGroup(light(A, SPOT), light(B, SPOT)).set_z_index(6)
        names = m.VGroup(
            *[
                m.MathTex(name, font_size=38).move_to(pt + 0.48 * m.DOWN + 0.44 * inward)
                for pt, name, inward in [(A, "A", m.RIGHT), (B, "B", m.LEFT)]
            ]
        ).set_z_index(6)
        question = title("Which ray reaches B first?")
        prompt = label("A and B are the foci of this elliptical mirror.", 27).set_y(-3.1)
        theta0 = 2.05
        hits = boundary([theta0, 3.76, 5.86])
        paths = m.VGroup(
            *[
                m.VMobject(stroke_color=color, stroke_opacity=0.86, stroke_width=2.8).set_points_as_corners(
                    [A, hit, B]
                )
                for hit, color in zip(hits, (m.BLUE_B, m.TEAL_B, m.GOLD_B), strict=True)
            ]
        )
        self.add(mirror, pins, names, question)
        self.play(
            m.LaggedStart(*[m.Create(p) for p in paths], lag_ratio=0.34), m.FadeIn(prompt), run_time=1.6
        )
        self.wait(1)
        race, sparks = flash_rays(hits)
        self.play(race, run_time=3.6)
        answer = title("All three arrive together.")
        self.remove(sparks)
        self.play(
            m.Flash(B, color=SPOT, flash_radius=0.38, line_length=0.18),
            m.FadeOut(prompt, question),
            run_time=0.4,
        )
        self.play(m.FadeIn(answer), run_time=0.6)

        self.next_section("Unfold the path")
        p = hits[0]
        leg_a, leg_b = (
            m.Line(A, p, color=INCOMING, stroke_width=4.5),
            m.Line(p, B, color=OUTGOING, stroke_width=4.5),
        )
        point = light(p, m.WHITE, 0.059).set_z_index(5)
        name = m.MathTex("P", font_size=35).move_to(p + 0.32 * outward(p))
        self.play(m.FadeOut(paths[1], paths[2]), m.FadeIn(point, name), run_time=1)
        self.remove(paths[0])
        self.add(leg_a, leg_b)
        formula = m.MathTex("AP", "+", "PB", "=", r"\text{width of the ellipse}", font_size=47)
        formula[0].set_color(INCOMING)
        formula[2].set_color(OUTGOING)
        formula.set_y(3.28)
        self.play(m.FadeOut(answer), run_time=0.4)
        self.play(m.FadeIn(formula[:3]), m.FadeOut(names), run_time=0.6)
        left_end, right_end = RULER + MAJOR * m.LEFT, RULER + MAJOR * m.RIGHT
        d1 = np.linalg.norm(p - A)
        joint = left_end + m.RIGHT * d1
        measure = m.VGroup(leg_a.copy(), leg_b.copy()).set_z_index(3)

        def unfold(ruler, alpha):
            # Rotate each piece about the shared hinge, preserving both lengths.
            pivot = (1 - alpha) * p + alpha * joint
            for line, v, target in zip(ruler, (A - p, B - p), (-np.pi, 0), strict=True):
                angle = (1 - alpha) * np.arctan2(v[1], v[0]) + alpha * target
                direction = np.array([np.cos(angle), np.sin(angle), 0])
                line.put_start_and_end_on(pivot, pivot + np.linalg.norm(v) * direction)

        self.play(m.UpdateFromAlphaFunc(measure, unfold), run_time=1.6)
        mark = m.Line(0.13 * m.DOWN, 0.13 * m.UP, stroke_width=3.4).move_to(joint).set_z_index(4)
        guides = m.VGroup(
            *[
                m.DashedLine(
                    x * m.RIGHT + CENTER,
                    RULER + x * m.RIGHT,
                    color=m.GREY_B,
                    dash_length=0.07,
                    stroke_width=1.4,
                )
                for x in (-MAJOR, MAJOR)
            ]
        )
        rule = label("Move P. What one segment gains, the other loses.", 24).set_y(-3.36)
        self.play(m.Create(guides), m.FadeIn(mark, formula[3:], rule, names), run_time=1)
        angle = m.ValueTracker(theta0)

        def redraw(_):
            x = boundary(angle.get_value())
            cut = left_end + m.RIGHT * np.linalg.norm(x - A)
            point.move_to(x)
            name.move_to(x + 0.32 * outward(x))
            leg_a.put_start_and_end_on(A, x)
            leg_b.put_start_and_end_on(x, B)
            measure[0].put_start_and_end_on(cut, left_end)
            measure[1].put_start_and_end_on(cut, right_end)
            mark.move_to(cut)

        # Make every changing element a member of the updated group, including
        # the lines, so Cairo will not cache any of them as a static background.
        moving = m.VGroup(leg_a, leg_b, measure, point, name, mark)
        moving.add_updater(redraw)
        self.add(moving)
        self.play(angle.animate.set_value(0.36), run_time=3.2)
        self.play(angle.animate.set_value(2.32), run_time=2.8)
        moving.clear_updaters()
        self.next_section("Why reflection works")
        p = boundary(angle.get_value())
        guide, equal = proof_angle(p)
        law = title("Why does the ray turn toward B?", size=42)
        note = label("The dashed normal at P splits the angle in half.", 27).set_y(-3.04)
        self.play(m.FadeOut(formula, rule, measure, mark, guides, name), run_time=0.6)
        self.play(m.FadeIn(law), run_time=0.4)
        self.play(m.Create(guide), m.FadeIn(note), run_time=1.2)
        self.play(m.Create(equal[0]), m.FadeIn(equal[1]), run_time=0.6)
        self.play(m.Create(equal[2]), m.FadeIn(equal[3]), run_time=0.6)
        self.wait(0.4)
        bounce = label("Light reflects at that same angle.", 27).set_y(-3.04)
        self.play(m.FadeOut(note), run_time=0.4)
        one, pulse = flash_rays(p)
        self.play(one, m.FadeIn(bounce), run_time=2.6)
        self.remove(pulse)
        self.play(
            m.Flash(B, color=SPOT, flash_radius=0.32),
            m.FadeOut(law, guide, equal, bounce, leg_a, leg_b, point),
            run_time=1,
        )

        self.next_section("Every path")
        fan = boundary(np.linspace(0.012, m.TAU + 0.012, 180, endpoint=False))
        faint_a = segments(
            m.VMobject(stroke_width=1.25, stroke_opacity=0.32, stroke_color=m.BLUE_C),
            np.broadcast_to(A, fan.shape),
            fan,
        )
        faint_b = segments(
            m.VMobject(stroke_width=1.25, stroke_opacity=0.3, stroke_color=m.TEAL_B),
            fan,
            np.broadcast_to(B, fan.shape),
        )
        finale = title("What if we send out 180 rays?", size=43)
        self.play(m.FadeIn(faint_a, faint_b, finale), m.FadeOut(names), run_time=1.4)
        wave, packet = flash_rays(fan, dense=True)
        self.play(wave, run_time=4.8)
        self.remove(packet)
        reason = title("Every reflected ray arrives together.", size=42)
        summary = label("At a fixed speed, equal distances take equal time.", 26).set_y(-3.09)
        self.play(
            m.Flash(B, color=SPOT, flash_radius=0.55, line_length=0.35, num_lines=22, line_stroke_width=3),
            m.FadeOut(finale),
            run_time=0.6,
        )
        self.play(m.FadeIn(reason, summary), run_time=0.6)
        self.wait(2)
