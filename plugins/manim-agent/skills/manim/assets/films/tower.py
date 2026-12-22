"""A doubly ruled hyperboloid, built from straight segments.

Join points on equal rings, twisting the upper endpoints by 120 degrees.
Let t be the signed fraction of the half-height, with t=0 at the waist.
The horizontal projection is a chord with midpoint at distance 1 and
half-length sqrt(3). Hence r(t)^2=1+3t^2. The opposite twist has the
same radius at every level. Continuous rotations give the full surface.
"""

import manim as m
import numpy as np
from film_tools import Score, fit, label, light, segments, title, until

C = 2.37 * m.LEFT
R, H = 2.0, np.sqrt(3.0)
TWIST = 2 * np.pi / 3
SIDE = 70 * m.DEGREES
N = 72
COOL, WARM, MARK = m.BLUE_B, m.GOLD_B, m.YELLOW_A
DURATION = 96


def radial(theta):
    return np.stack((np.cos(theta), np.sin(theta), np.zeros_like(theta)), axis=-1)


def endpoints(beta, twist=TWIST, hand=1):
    """The base stays fixed throughout the twist. beta labels the final midpoint."""
    angle = np.asarray(beta) - np.pi / 2 - hand * TWIST / 2
    bottom = C + R * radial(angle) + H * m.IN
    top = C + R * radial(angle + hand * twist) + H * m.OUT
    return bottom, top


def section(t, hand=1, beta=0):
    lo, hi = endpoints(beta, hand=hand)
    return lo + (1 + t) * (hi - lo) / 2


def radius(t):
    return np.sqrt(1 + 3 * t**2)


def thread(hand=1, color=MARK):
    lo, hi = endpoints(0, hand=hand)
    return m.VGroup(
        m.Line(lo, hi, color=color, stroke_width=11, stroke_opacity=0.16),
        m.Line(lo, hi, color=color, stroke_width=3.7),
        *[m.Dot3D(pt, radius=0.055, color=color, resolution=(5, 6)) for pt in (lo, hi)],
    )


def hoop(z, radius=R, color=m.BLUE_A):
    loc = C + z * m.OUT
    return m.VGroup(
        m.Circle(radius=radius, stroke_width=9, stroke_opacity=0.105, color=color).move_to(loc),
        m.Arc(
            radius=radius,
            start_angle=0,
            angle=np.pi,
            stroke_width=2.2,
            stroke_opacity=0.48,
            arc_center=loc,
            color=color,
        ),
        m.Arc(radius=radius, start_angle=np.pi, angle=np.pi, stroke_width=3.1, arc_center=loc, color=color),
    )


class Family(m.VGroup):
    """Group collinear pieces by depth for inexpensive shading in Cairo."""

    def __init__(self, hand=1, twist=TWIST):
        super().__init__()
        self.hand = hand
        self.phases = np.arange(N) * m.TAU / N
        self.cuts = np.linspace(0, 1, 23)[None, :, None]
        stops = (
            [m.BLUE_E, m.BLUE_D, m.BLUE_B, m.TEAL_A]
            if hand == 1
            else [m.MAROON_E, m.GOLD_E, m.GOLD_B, m.YELLOW_A]
        )
        for k, color in enumerate(m.color_gradient(stops, 14)):
            u = k / 13
            self.add(
                m.VMobject(stroke_color=color, stroke_width=1.6 + 0.75 * u, stroke_opacity=0.25 + 0.69 * u)
            )
        self.draw_at(twist)

    def draw_at(self, twist=TWIST, rotation=0):
        bottom, top = endpoints(self.phases + rotation, twist, self.hand)
        xyz = bottom[:, None, :] + self.cuts * (top - bottom)[:, None, :]
        a = xyz[:, :-1].reshape(-1, 3)
        b = xyz[:, 1:].reshape(-1, 3)
        # Fragment depth approximates lighting. Coordinates remain exactly
        # on the lines. The camera, rather than a 2D warp, does the projection.
        level = np.clip((0.5 - (a[:, 1] + b[:, 1]) / (4 * R)) * len(self), 0, len(self) - 1).astype(int)
        for k, band in enumerate(self):
            mask = level == k
            segments(band, a[mask], b[mask])
        return self


def music():
    s = Score(DURATION)
    # Interior changes get sparse, related voicings. Leave the proof quiet.
    s.harmony(0.07, (43, 50, 57, 59, 66), duration=4.8, level=0.078)
    s.harmony(13.9, (48, 55, 62), duration=2.9)
    s.harmony(21.05, (48, 55, 62, 64, 71), duration=3.8, level=0.095)
    s.harmony(35.38, (52, 59), duration=2.3)
    s.harmony(55.2, (50, 57, 64, 66), duration=3.35)
    s.harmony(60.4, (45, 52, 59, 62), duration=2.4, level=0.064)
    s.harmony(87.32, (48, 55, 62), duration=2.85, pan=-0.16)
    s.harmony(92.28, (43, 50, 57, 59, 66), duration=3.7, level=0.094)
    return s


class StraightLines(m.ThreeDScene):
    def legend(self, obj, y=0, width=5.94):
        fit(obj, width).move_to([3.48, y, 0])
        self.add_fixed_in_frame_mobjects(obj)
        self.remove(obj)
        return obj

    def words(self, *lines, y=0, size=45):
        return self.legend(
            m.VGroup(*(title(line, size=size) for line in lines)).arrange(m.DOWN, buff=0.16), y
        )

    def construct(self):
        music().play(self)
        # A long lens gives an effectively orthographic plan view. Theta is
        # fixed, so the common ring axis stays registered as the camera tilts.
        self.set_camera_orientation(phi=SIDE, theta=-m.PI / 2, zoom=1.34, focal_distance=1e6)
        cam = self.camera
        self.next_section("The curve")
        rings = m.VGroup(hoop(-H), hoop(H))
        blue, amber = Family(), Family(-1)
        hero = self.words("How can straight", "lines make", "a curve?", y=0.34, size=48)
        self.add(blue, amber, rings, hero)
        # Turn both families through a small angle while maintaining exact depth.
        until(
            self,
            4.65,
            m.UpdateFromAlphaFunc(blue, lambda mob, u: mob.draw_at(rotation=0.67 * u)),
            m.UpdateFromAlphaFunc(amber, lambda mob, u: mob.draw_at(rotation=0.67 * u)),
        )
        until(self, 5.32)
        until(self, 6.35, m.FadeOut(blue, amber, hero))
        self.next_section("Build it")
        initial = self.words("Two rings", y=1.03)
        dim = self.legend(m.MathTex("R", "=", "2", color=COOL, font_size=54), -0.07)
        top_radius = m.Line(C + H * m.OUT, C + H * m.OUT + R * m.RIGHT, color=COOL, stroke_width=3.6)
        bottom_radius = top_radius.copy().shift(2 * H * m.IN)
        until(self, 8.29, m.FadeIn(initial), m.Create(top_radius), m.Create(bottom_radius))
        until(self, 9.5, m.FadeIn(dim))
        until(self, 10.36, m.FadeOut(top_radius, bottom_radius))
        lines = Family(twist=0)
        first = m.Line(*endpoints(0, 0), color=MARK, stroke_width=4)
        connect = self.legend(label("Connect matching points.", 26), -1.32)
        until(self, 11.46, m.Create(first), m.FadeIn(connect))
        until(self, 13.9, m.FadeIn(lines))
        until(self, 14.96, m.FadeOut(connect, initial, dim))
        rotate = self.words("Slide the", "top ends.", y=1.22)
        turn = self.legend(m.MathTex(r"\frac{1}{3}\ \text{turn}", "=", r"120^\circ", font_size=45), -0.32)
        turn[2].set_color(MARK)
        _, hi = endpoints(0, 0)
        handle = m.Dot3D(hi, radius=0.07, resolution=(5, 6), color=MARK)
        until(self, 16.72, m.FadeIn(rotate, handle))
        base_angle = -m.PI / 2 - TWIST / 2
        arc = m.Arc(
            radius=2,
            start_angle=base_angle,
            angle=TWIST,
            arc_center=C + H * m.OUT,
            color=MARK,
            stroke_width=5,
        )

        def twist_one(obj, u):
            obj.put_start_and_end_on(*endpoints(0, TWIST * u))

        until(
            self,
            21.05,
            m.UpdateFromAlphaFunc(lines, lambda obj, u: obj.draw_at(TWIST * u)),
            m.UpdateFromAlphaFunc(first, twist_one),
            m.UpdateFromAlphaFunc(handle, lambda dot, u: dot.move_to(endpoints(0, TWIST * u)[1])),
            m.Create(arc),
            m.FadeIn(turn),
        )
        until(self, 22.22, m.FadeOut(handle, arc, first))
        waist = hoop(0, 1, MARK)
        until(self, 24.3, m.FadeIn(waist), m.FadeOut(rotate, turn))
        ask = self.words("How narrow is", "the waist?", y=1.04)
        unknown = self.legend(m.MathTex("R=2", r"\qquad", "r=?", font_size=53), -0.43)
        unknown[0].set_color(COOL)
        unknown[2].set_color(MARK)
        until(self, 26.95, m.FadeIn(ask, unknown))
        until(self, 30.26)

        self.next_section("From above")
        strand = thread()
        until(self, 31.7, m.FadeIn(strand), m.FadeOut(lines, waist))
        until(self, 32.25, m.FadeOut(ask, unknown))
        until(self, 35.4, cam.phi_tracker.animate.set_value(0))
        overhead = self.words("From above", y=2.22, size=41)
        until(self, 36.57, m.FadeIn(overhead))
        # The chord of length 2 sqrt(3) is horizontal and one unit below C.
        p, q = C + m.DOWN + H * m.LEFT, C + m.DOWN + H * m.RIGHT
        mid = C + m.DOWN
        legs = m.VGroup(*[m.Line(C, loc, color=COOL, stroke_width=3.0) for loc in (p, q)])
        center = m.Dot(C, radius=0.041)
        r_label = m.MathTex("2", font_size=29, color=COOL).move_to(C + [1.01, -0.28, 0])
        until(self, 39.37, m.FadeIn(center), m.Create(legs), m.FadeIn(r_label))
        full_angle = m.Arc(
            radius=0.56, start_angle=base_angle, angle=TWIST, arc_center=C, stroke_width=2.5, color=m.WHITE
        )
        full = m.MathTex(r"120^\circ", font_size=28).move_to(C + 0.35 * m.UP)
        until(self, 42.64, m.Create(full_angle), m.FadeIn(full))
        pivot = light(mid, MARK, 0.055)
        until(self, 44.65, m.FadeIn(pivot))
        half = m.Arc(
            radius=0.54, start_angle=-m.PI / 2, angle=TWIST / 2, arc_center=C, color=MARK, stroke_width=3
        )
        sixty = m.MathTex(r"60^\circ", font_size=26, color=MARK).move_to(C + [0.38, -0.61, 0])
        normal = m.Line(C, mid, stroke_width=3.1, color=MARK)
        right = m.RightAngle(m.Line(mid, C), m.Line(mid, q), length=0.15, color=m.WHITE, stroke_width=1.9)
        r = m.MathTex("r", color=MARK, font_size=31).move_to(mid + [-0.20, 0.42, 0])
        until(self, 46.14, m.FadeOut(full, full_angle))
        until(self, 47.53, m.Create(normal), m.FadeIn(right, r))
        until(self, 49.14, m.Create(half), m.FadeIn(sixty), legs[0].animate.set_opacity(0.28))
        angle = self.legend(m.MathTex(r"120^\circ", r"\div\,2", "=", r"60^\circ", font_size=47), 1.01)
        angle[3].set_color(MARK)
        until(self, 50.94, m.FadeIn(angle))
        proof = self.legend(m.MathTex("r", "=", "2", r"\cos 60^\circ", "=", "1", font_size=52), -0.07)
        proof[0].set_color(MARK)
        proof[2].set_color(COOL)
        proof[5].set_color(MARK)
        until(self, 54.45, m.FadeIn(proof[:4]))
        until(self, 55.33, m.FadeIn(proof[4:]))
        until(self, 56.11, m.FadeOut(legs, right, center, r, r_label, sixty, half, angle))
        until(self, 58.55, m.FadeIn(lines))
        self.bring_to_front(strand, normal, pivot)
        until(self, 60.42, m.FadeIn(waist))
        until(self, 61.92, m.FadeOut(normal, pivot, proof, overhead))

        self.next_section("Every height")
        why = self.words("What happens", "above the waist?", y=1.68, size=41)
        until(self, 64.9, cam.phi_tracker.animate.set_value(SIDE))
        until(self, 66.87, m.FadeIn(why))
        fraction = self.legend(m.MathTex(r"0\leq", "t", r"\leq 1", font_size=43), 0.42)
        fraction[1].set_color(m.RED_B)
        slice_ring = hoop(0, 1, m.RED_B)
        marker = m.Dot3D(section(0), radius=0.064, resolution=(6, 8), color=m.RED_B)
        t = 0.68
        # A fixed height ruler links the red slice, its fraction and the
        # projection. Its world-space tick lies in the central y=0 plane.
        foot = C + 2.38 * m.RIGHT
        cap = foot + H * m.OUT
        guide = m.VGroup(
            m.Line(foot, cap, stroke_width=1.6, color=m.GREY_B),
            *[
                m.Line(k - 0.075 * m.RIGHT, k + 0.075 * m.RIGHT, color=m.GREY_A, stroke_width=2)
                for k in (foot, cap)
            ],
        )
        tick = m.Line(foot - 0.12 * m.RIGHT, foot + 0.12 * m.RIGHT, color=m.RED_B, stroke_width=4)
        scale_labels = m.VGroup(
            *[
                m.MathTex(text, font_size=27, color=color).move_to(cam.project_point(pos) + 0.27 * m.RIGHT)
                for text, color, pos in [
                    ("0", m.WHITE, foot),
                    ("1", m.WHITE, cap),
                    ("t", m.RED_B, foot + t * H * m.OUT),
                ]
            ]
        )
        self.add_fixed_in_frame_mobjects(scale_labels)
        self.remove(scale_labels)

        def rise(obj, u):
            # A horizontal section of the real surface. All radii are equal
            # at this height, including between the animated endpoints.
            obj.become(hoop(H * t * u, radius(t * u), m.RED_B))

        until(self, 67.52, m.FadeIn(marker, fraction, guide, tick, scale_labels[:2]))
        until(
            self,
            70.34,
            m.UpdateFromAlphaFunc(slice_ring, rise),
            marker.animate.move_to(section(t)),
            tick.animate.shift(H * t * m.OUT),
            m.FadeIn(scale_labels[2]),
        )
        until(self, 71.19, m.FadeOut(lines, slice_ring, waist, guide, tick, scale_labels))
        until(self, 73.96, cam.phi_tracker.animate.set_value(0))
        horizontal = m.Line(mid, mid + H * t * m.RIGHT, color=m.RED_B, stroke_width=4.9)
        hyp = m.Line(C, horizontal.get_end(), color=m.TEAL_A, stroke_width=3.5)
        one = m.MathTex("1", color=MARK, font_size=28).move_to(C + [-0.19, -0.57, 0])
        width = m.MathTex(r"\sqrt{3}\,t", color=m.RED_B, font_size=28).move_to(mid + [0.58, -0.26, 0])
        radial_name = m.MathTex("r", color=m.TEAL_A, font_size=32).move_to(C + [0.72, -0.31, 0])
        half_length = self.legend(
            m.MathTex(r"\text{Half-chord}", r"=\sqrt{2^2-1^2}", r"=\sqrt3", font_size=38), -0.63
        )
        until(
            self,
            75.62,
            m.Create(normal),
            m.FadeIn(center, right, one),
            m.Create(horizontal),
            m.FadeIn(half_length),
        )
        until(self, 77.72, m.Create(hyp), m.FadeIn(width, radial_name))
        eq = self.legend(m.MathTex("r^2", "=", "1", "+", r"(\sqrt3\,t)^2", font_size=46), -1.83)
        eq[0].set_color(m.TEAL_A)
        eq[2].set_color(MARK)
        eq[4].set_color(m.RED_B)
        until(self, 80.67, m.FadeIn(eq))
        until(self, 82.38, m.Indicate(eq[4], color=m.RED_A))
        other = self.legend(m.MathTex("r^2", "=", "1", "+", r"(-\sqrt3\,t)^2", font_size=46), -2.80)
        other[0].set_color(m.TEAL_A)
        other[2].set_color(MARK)
        other[4].set_color(m.RED_B)
        reflected = m.VGroup(
            m.Line(mid, mid - H * t * m.RIGHT, color=m.RED_B, stroke_width=4.9),
            m.Line(C, mid - H * t * m.RIGHT, color=m.TEAL_A, stroke_width=3.5),
        )
        until(self, 84.48, m.FadeIn(reflected, other))
        until(self, 86.41, m.Indicate(other[4], color=m.RED_A))
        until(
            self,
            87.49,
            m.FadeOut(
                eq,
                other,
                reflected,
                center,
                normal,
                right,
                hyp,
                horizontal,
                radial_name,
                one,
                width,
                marker,
                fraction,
                half_length,
                why,
                strand,
            ),
        )
        self.next_section("Same surface")
        rule = self.legend(m.MathTex("r^2", "=", "1+3t^2", font_size=56), -0.35)
        rule[0].set_color(m.TEAL_A)
        until(self, 88.53, m.FadeIn(lines, rule))
        until(self, 90.84, cam.phi_tracker.animate.set_value(SIDE))
        reverse = Family(-1)
        together = self.words("Two families,", "one surface.", y=1.44)
        until(self, 92.4, m.FadeIn(reverse, together))
        name = self.legend(label("A hyperboloid of one sheet", 27, m.BLUE_A), -1.62)
        until(self, 94.58, m.FadeIn(name), m.FadeIn(waist))
        until(self, DURATION)
