"""When code stops being the bottleneck. Seven chapters that follow one change.

Yellow is always the change. Blue is work an agent does. Green, with a person
icon, is a human decision. Red, with a cross, is a failure or a violation.
Every animation is anchored to a spoken line through the "keys" in each JSON.
"""

import manim as m
import numpy as np
from film_tools import SERIF, Chapter, cross, heading, light, mono, page, person, seat, tick, words

CHANGE, AGENT, HUMAN, BAD, DIM = m.YELLOW_A, m.BLUE_B, m.GREEN_B, m.RED_B, m.GREY_B

# Illustrative durations in weeks. The article gives no such figures.
WEEKS = {"Plan": 3, "Design": 2, "Build": 4, "Test": 1.5, "Deploy": 1.5}
SPEEDUP = 10
BUILD_FAST = WEEKS["Build"] / SPEEDUP
AROUND = sum(WEEKS.values()) - WEEKS["Build"]
OPENED, REVIEWED, DAYS = 12, 4, 10

STAGES = ["Plan", "Design", "Build", "Test", "Deploy", "Maintain"]
FILES = ["intent.md", "spec.md", "plan.md", "code + tests", "PR + review", "incident log"]


def pipeline(build=WEEKS["Build"], y=0.0, left=-6.0, height=1.0):
    """Five blocks, one unit of width per week, resting on a shared start line."""
    group, x = m.VGroup(), left
    for name, w in WEEKS.items():
        w = build if name == "Build" else w
        color = AGENT if name == "Build" else m.GREY_B
        box = m.Rectangle(width=max(w, 0.001), height=height, color=color, stroke_width=2.5,
                          fill_color=color, fill_opacity=0.34 if name == "Build" else 0.16)
        box.move_to([x + w / 2, y, 0])
        text = words(name, 28, AGENT if name == "Build" else m.WHITE).move_to(box)
        seat(text, y)
        if w < 1:
            text.next_to(box, m.UP, buff=0.16)
        group.add(m.VGroup(box, text))
        x += w
    return group


class WhereTheTimeGoes(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(0.2, (50, 57, 64), duration=3.6, level=0.07)
        s.harmony(at("shrink") + 0.3, (57, 64), duration=2.2, level=0.08)
        s.harmony(at("total", 0.12), (50, 57, 64, 66), duration=3, level=0.08)
        s.harmony(at("moved", 0.1), (47, 54, 62), duration=3, level=0.08)
        s.play(self)

        y = 1.05
        track = m.Line([-6, y, 0], [6, y, 0], color=m.GREY_C, stroke_width=3)
        dot = light([-6, y, 0], CHANGE, 0.09).set_z_index(5)
        idea = words("idea", 27).next_to([-6, y, 0], m.DOWN, buff=0.35)
        prod = words("production", 27).next_to([6, y, 0], m.DOWN, buff=0.35).shift(0.3 * m.LEFT)
        flag = m.Line([6, y - 0.18, 0], [6, y + 0.18, 0], color=m.WHITE, stroke_width=4)
        self.go(0.1, 0.8, m.FadeIn(dot, idea))
        self.go(at("one", 0.42), 2.6, m.Create(track), m.FadeIn(flag, prod))
        bar = pipeline(y=y)
        title = heading("When does the change arrive?")
        self.go(at("stages"), 2.9, m.FadeOut(track, idea, prod, flag), m.FadeIn(title),
                m.LaggedStart(*[m.FadeIn(b, shift=0.15 * m.UP) for b in bar], lag_ratio=0.45))
        ruler = m.VGroup(m.Line([-6, 0.25, 0], [6, 0.25, 0], color=DIM, stroke_width=2),
                         *[m.Line([x, 0.17, 0], [x, 0.33, 0], color=DIM, stroke_width=2) for x in range(-6, 7)])
        twelve = words("12 weeks", 32).next_to(ruler, m.DOWN, buff=0.18).align_to(ruler, m.LEFT)
        note = words("Illustrative durations", 21, DIM).to_corner(m.DR, buff=0.4)
        self.go(at("stages", 0.68), 1.6, m.Create(ruler), m.FadeIn(twelve, note),
                dot.animate.move_to([6, y, 0]))

        old = bar.copy()
        self.go(at("suppose", 0.3), 0.8, m.FadeOut(dot), m.Indicate(bar[2], color=AGENT, scale_factor=1.05))
        y2 = -1.55
        low = pipeline(y=y2)
        ten = words("10× faster", 32, AGENT).next_to(low[2], m.UP, buff=0.18)
        self.add(old)
        self.go(at("suppose", 0.55), 1.5, m.TransformFromCopy(old, low), old.animate.fade(0.5),
                m.FadeIn(ten))
        ask = words("?", 60, CHANGE, SERIF).move_to([6.45, y2, 0])
        self.go(at("guess"), 0.6, m.FadeIn(ask))

        fast = pipeline(BUILD_FAST, y2)
        ten_small = words("10× faster", 27, AGENT).next_to(fast[2][1], m.UP, buff=0.12)
        self.go(at("shrink", 0.05), 2.0, m.Transform(low, fast), m.Transform(ten, ten_small),
                m.FadeOut(ask))
        self.go(at("shrink", 0.58), 1.4,
                *[m.Indicate(low[i][0], color=m.WHITE, scale_factor=1.03) for i in (0, 1, 3, 4)])
        end = -6 + AROUND + BUILD_FAST
        brace = m.BraceBetweenPoints([-6, y2 - 0.6, 0], [end, y2 - 0.6, 0], color=m.WHITE)
        eight4 = words(f"{AROUND + BUILD_FAST:.1f} weeks", 32).next_to(brace, m.DOWN, buff=0.12)
        self.go(at("total", 0.1), 0.9, m.GrowFromCenter(brace), m.FadeIn(eight4))
        ratio = m.MathTex(r"\frac{12}{8.4}", r"\approx", f"{12 / (AROUND + BUILD_FAST):.1f}", r"\times",
                          font_size=54).move_to([4.6, y2 - 0.1, 0])
        ratio[2:].set_color(CHANGE)
        self.go(at("total", 0.72), 1.0, m.FadeIn(ratio))

        zero = pipeline(0, y2)
        zero[2].set_opacity(0)
        end0 = -6 + AROUND
        brace0 = m.BraceBetweenPoints([-6, y2 - 0.6, 0], [end0, y2 - 0.6, 0], color=m.WHITE)
        eight = words("still 8 weeks", 32, CHANGE).next_to(brace0, m.DOWN, buff=0.12)
        self.go(at("instant", 0.12), 1.3, m.Transform(low, zero), m.Transform(brace, brace0),
                m.FadeOut(ten, ratio), m.FadeTransform(eight4, eight))
        glow = m.VGroup(*[low[i][0].copy().set_stroke(CHANGE, 5).set_fill(CHANGE, 0.14) for i in (0, 1, 3, 4)])
        self.go(at("moved", 0.12), 1.2, m.FadeIn(glow))
        self.leave()


class TheQueue(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(at("ask", 0.8), (50, 57), duration=2, level=0.07)
        s.harmony(at("eighty"), (50, 57, 62, 65), duration=3.2, level=0.09)
        s.harmony(at("answer", 0.1), (50, 57, 64, 66), duration=3.4, level=0.07)
        s.play(self)

        title = heading("What happens in front of the reviewer?")
        ax = m.Axes(x_range=[0, DAYS, 2], y_range=[0, 120, 40], x_length=6.2, y_length=4.5,
                    axis_config={"color": m.GREY_B, "stroke_width": 2.5, "include_tip": False})
        ax.move_to([2.7, -0.35, 0])
        nums = m.VGroup(*[words(str(d), 23, DIM).next_to(ax.c2p(d, 0), m.DOWN, buff=0.16) for d in (0, 5, 10)],
                        *[words(str(v), 23, DIM).next_to(ax.c2p(0, v), m.LEFT, buff=0.16) for v in (40, 80, 120)])
        xl = words("working days", 24, DIM).next_to(ax, m.DOWN, buff=0.45)
        yl = words("changes so far", 24, DIM).next_to(ax.c2p(0, 120), m.UP, buff=0.2)
        reviewer = person(0.95).move_to([-1.65, -2.35, 0])
        rl = words("4 a day", 25, HUMAN).next_to(reviewer, m.DOWN, buff=0.12)
        self.go(0.2, 1.0, m.FadeIn(title))
        self.go(at("fill", 0.3), 1.4, m.FadeIn(ax, nums, xl, yl, reviewer, rl),
                m.FadeIn(words("Illustrative numbers", 21, DIM).to_corner(m.DR, buff=0.3)))

        # Four in, four out.
        def cards(n, color=CHANGE):
            return m.VGroup(*[m.RoundedRectangle(width=0.32, height=0.32, corner_radius=0.05, color=color,
                                                 fill_color=color, fill_opacity=0.5, stroke_width=2) for _ in range(n)])
        four = cards(4).arrange(m.RIGHT, buff=0.1).move_to([-5.4, -2.35, 0])
        flat = m.Line(ax.c2p(0, 0), ax.c2p(DAYS, REVIEWED * DAYS), color=HUMAN, stroke_width=5)
        reviewed_l = words("reviewed", 26, HUMAN).move_to(ax.c2p(7.6, 13))
        four_open = m.DashedLine(ax.c2p(0, 0), ax.c2p(DAYS, 40), color=CHANGE, stroke_width=5, dash_length=0.16)
        self.go(at("flat", 0.08), 0.8, m.FadeIn(four, shift=0.4 * m.RIGHT))
        self.go(at("flat", 0.35), 1.2, four.animate.next_to(reviewer, m.LEFT, buff=0.25))
        self.go(at("flat", 0.58), 0.7, four.animate.move_to(reviewer).set_opacity(0).scale(0.3))
        self.go(at("flat", 0.7), 1.6, m.Create(flat, rate_func=m.linear), m.Create(four_open, rate_func=m.linear),
                m.FadeIn(reviewed_l))
        self.remove(four)

        # Each day adds twelve and removes four, so each row below is one day.
        opened_l = words("opened", 26, CHANGE).move_to(ax.c2p(5.6, 100))
        net = OPENED - REVIEWED
        pile = m.VGroup(*[cards(net).arrange(m.RIGHT, buff=0.1) for _ in range(DAYS)]).arrange(m.UP, buff=0.1)
        pile.next_to(reviewer, m.LEFT, buff=0.35).align_to([0, -2.75, 0], m.DOWN)
        arrive = words("12 a day arrive", 25, AGENT).next_to(pile[0], m.DOWN, buff=0.14)
        waiting = words("waiting", 27).move_to([-4.0, 2.45, 0])
        self.go(at("agents", 0.12), 0.7, m.FadeOut(four_open), m.FadeIn(arrive))
        clock = m.ValueTracker(0.0)
        gap = m.always_redraw(lambda: m.Polygon(
            ax.c2p(0, 0), ax.c2p(max(clock.get_value(), .01), OPENED * clock.get_value()),
            ax.c2p(max(clock.get_value(), .01), REVIEWED * clock.get_value()),
            stroke_width=0, fill_color=CHANGE, fill_opacity=0.17))
        line = m.always_redraw(lambda: m.Line(ax.c2p(0, 0), ax.c2p(max(clock.get_value(), .01),
                               OPENED * max(clock.get_value(), .01)), color=CHANGE, stroke_width=5))
        for i, row in enumerate(pile):
            row.add_updater(lambda r, i=i: r.set_opacity(1).set_fill(opacity=0.5)
                            if clock.get_value() >= i + 0.98 else r.set_opacity(0))
        pile.set_opacity(0)
        self.add(gap, line, pile)
        self.go(at("agents", 0.42), 3.2, clock.animate(rate_func=m.linear).set_value(3), m.FadeIn(opened_l, waiting))
        ask = words("?", 70, CHANGE, SERIF).move_to([-4.0, 1.0, 0])
        ten = m.DashedLine(ax.c2p(DAYS, 0), ax.c2p(DAYS, 120), color=m.WHITE, stroke_width=2)
        self.go(at("ask"), 0.8, m.FadeIn(ask), m.Create(ten))
        self.go(at("ask", 1) + 0.9, 1.85, m.FadeOut(ask), clock.animate(rate_func=m.linear).set_value(DAYS))
        for obj in (gap, line, *pile):
            obj.clear_updaters()
        brace = m.BraceBetweenPoints(ax.c2p(DAYS, 40), ax.c2p(DAYS, 120), color=m.WHITE)
        eighty = m.MathTex(str(net * DAYS), color=CHANGE, font_size=56).next_to(brace, m.RIGHT, buff=0.1)
        count = words(f"{net * DAYS} waiting", 30, CHANGE).move_to(waiting)
        self.go(at("eighty"), 0.7, m.GrowFromCenter(brace), m.FadeIn(eighty), m.ReplacementTransform(waiting, count))

        chart = m.VGroup(ax, nums, xl, yl, flat, reviewed_l, opened_l, ten, brace, eighty, gap, line)
        a = m.VGroup(words("Let the queue build", 30), cross(0.42)).arrange(m.RIGHT, buff=0.35)
        b = m.VGroup(words("Ship it under-reviewed", 30), cross(0.42)).arrange(m.RIGHT, buff=0.35)
        m.VGroup(a, b).arrange(m.DOWN, buff=0.7, aligned_edge=m.LEFT).move_to([3.1, 0.7, 0])
        self.go(at("choice", 0.02), 0.8, m.FadeOut(chart), m.FadeIn(a[0]))
        self.go(at("choice", 0.36), 0.6, m.FadeIn(b[0]))
        self.go(at("choice", 0.8), 0.6, m.Create(a[1]), m.Create(b[1]))
        keep = m.VGroup(words("Same control objectives", 34, HUMAN), words("New enforcement", 34, AGENT)
                        ).arrange(m.DOWN, buff=0.45, aligned_edge=m.LEFT).move_to([3.1, 0.5, 0])
        self.go(at("answer", 0.02), 0.7, m.FadeOut(a, b))
        self.go(at("answer", 0.46), 0.7, m.FadeIn(keep[0]))
        self.go(at("answer", 0.74), 0.7, m.FadeIn(keep[1]))
        self.leave()


def small_file(name, color=CHANGE):
    icon = page(0.42, 0.52, color)
    return m.VGroup(icon, seat(mono(name, 21).next_to(icon, m.DOWN), -0.5))


class OneFileAtATime(Chapter):
    CARD = np.array([0, -1.25, 0])
    COL = -2.75

    def card(self, name, rows):
        """rows: (heading, text) pairs. Returns a sheet whose rows stay addressable."""
        sheet = page(12, 3.9).move_to(self.CARD)
        tab = mono(name, 30, CHANGE).move_to(sheet.get_corner(m.UL) + np.array([0.4, -0.45, 0]), aligned_edge=m.LEFT)
        lines = m.VGroup()
        for i, (k, v) in enumerate(rows):
            y = sheet.get_top()[1] - 1.2 - i * 0.66
            key = seat(words(k, 26, DIM).move_to([-5.6, y, 0], aligned_edge=m.LEFT), y)
            val = words(v, 29)
            val = seat(val.move_to([self.COL, y, 0], aligned_edge=m.LEFT), y) if v else val
            lines.add(m.VGroup(key, val))
        return m.VGroup(sheet, tab, lines)

    def file(self, card, i, start):
        """The finished sheet becomes the icon under its own stage."""
        self.go(start - 0.15, 0.25, m.FadeOut(card[2]))
        self.go(self.time, 0.7, m.ReplacementTransform(card[0], self.files[i][0]),
                m.ReplacementTransform(card[1], self.files[i][1]))

    def construct(self):
        s, at = self.score, self.at
        commits = [at("spec") - 0.75, at("plan") - 0.75, at("rest") - 0.75, at("rest", 0.12), at("rest", 0.42), at("rest", 0.68)]
        # One pitch joins the chord for each record that is committed.
        for i, t in enumerate(commits):
            s.harmony(t + 0.5, (50, 57, 62, 66, 69, 73)[: i + 1], duration=1.9, level=0.09, spread=0.35)
        s.harmony(at("bend", 0.45), (50, 57, 62, 66, 69, 73), duration=3.8, level=0.09, spread=0.4)
        s.play(self)

        xs = [-5.75 + 2.3 * i for i in range(6)]
        names = m.VGroup(*[seat(words(n, 29, font=SERIF).move_to([x, 3.35, 0]), 3.35) for n, x in zip(STAGES, xs)])
        self.files = m.VGroup(*[small_file(n).shift([x, 2.53, 0]) for n, x in zip(FILES, xs)])
        links = m.VGroup(*[m.Arrow([a + 0.45, 2.53, 0], [b - 0.45, 2.53, 0], buff=0, stroke_width=3, color=DIM,
                                   max_tip_length_to_length_ratio=0.13) for a, b in zip(xs, xs[1:])])
        self.go(0.2, 1.2, m.LaggedStart(*[m.FadeIn(n) for n in names], lag_ratio=0.15))
        ghosts = m.VGroup(*[page(0.42, 0.52, m.GREY_D).move_to(f[0]) for f in self.files])
        self.go(at("commit", 0.36), 1.5, m.LaggedStart(*[m.FadeIn(g) for g in ghosts], lag_ratio=0.2))
        self.go(at("commit", 0.6), 1.1, m.LaggedStart(*[m.GrowArrow(a) for a in links], lag_ratio=0.3))

        runner = light([xs[0], 2.53, 0], CHANGE, 0.08).set_z_index(5)
        self.go(self.time, 0.25, m.FadeIn(runner))
        self.go(self.time, 1.5, runner.animate.move_to([xs[-1], 2.53, 0]))
        self.go(self.time, 0.25, m.FadeOut(runner))

        phone = m.VGroup(*[
            m.VGroup(m.RoundedRectangle(width=3.6, height=0.8, corner_radius=0.2, color=m.GREY_B, stroke_width=2),
                     words("Where is my claim?", 27)) for _ in range(3)])
        for i, p in enumerate(phone):
            p.move_to([(-3.9, 0.0, 3.9)[i], (0.0, -1.9, -0.6)[i], 0])
        self.go(at("phone", 0.35), 1.9, m.LaggedStart(*[m.FadeIn(p, shift=0.2 * m.UP) for p in phone], lag_ratio=0.4))

        intent = self.card("intent.md", [
            ("Problem", "Customers phone to ask where their claim is"),
            ("Outcome", "Claim status, next step and date in the portal"),
            ("Constraints", "No new personal data in the portal session"),
            ("Open question", "Do loss adjusters need access too?")])
        talk = m.VGroup(person(1.0), words("idea", 26, HUMAN), m.DoubleArrow([-0.9, 0, 0], [0.9, 0, 0], color=DIM, buff=0, stroke_width=3),
                        words("Claude", 34, AGENT, SERIF))
        talk[1].next_to(talk[0], m.DOWN, buff=0.15)
        talk[0:2].move_to([-2.2, -1.4, 0])
        talk[2].move_to([0, -1.3, 0])
        talk[3].move_to([2.0, -1.3, 0])
        self.go(at("intent"), 0.8, m.FadeOut(phone), m.FadeIn(talk), names[0].animate.set_color(CHANGE))
        self.go(at("intent", 0.42), 0.8, m.FadeOut(talk), m.FadeIn(intent[0], intent[1]))
        self.go(at("intent", 0.62), 0.6, m.FadeIn(intent[2][1]))
        self.go(at("intent", 0.76), 0.6, m.FadeIn(intent[2][0]))
        self.go(at("intent", 0.86), 0.9, m.FadeIn(intent[2][2:]))
        self.file(intent, 0, commits[0])

        spec = self.card("spec.md", [
            ("Requirement", "Show status, next step and expected date"),
            ("Design", "A status panel, matching the approved mock"),
            ("Policies", ""),
            ("Concern", "Loss adjuster access is undecided")])
        chips = m.VGroup()
        for name in ("brand", "security", "compliance", "UX"):
            t = words(name, 24, AGENT)
            chips.add(m.VGroup(m.RoundedRectangle(width=t.width + 0.4, height=0.46, corner_radius=0.12, color=AGENT, stroke_width=2), t))
        chips.arrange(m.RIGHT, buff=0.18).move_to([self.COL, spec[2][2][0].get_y(), 0], aligned_edge=m.LEFT)
        spec[2][2].remove(spec[2][2][1])
        spec[2][3][1].set_color(BAD)
        self.go(at("spec", 0.02), 0.8, m.FadeIn(spec[0], spec[1], spec[2][:2]), names[0].animate.set_color(m.WHITE),
                names[1].animate.set_color(CHANGE))
        self.go(at("spec", 0.27), 1.6, m.FadeIn(spec[2][2]),
                m.LaggedStart(*[m.FadeIn(c, shift=0.5 * m.UP) for c in chips], lag_ratio=0.3))
        self.go(at("spec", 0.62), 0.7, m.FadeIn(spec[2][3]))
        who = m.VGroup(person(0.5), tick(0.34)).arrange(m.RIGHT, buff=0.18).move_to([4.6, spec[2][3].get_y(), 0])
        self.go(at("spec", 0.82), 0.7, m.FadeIn(who), spec[2][3][1].animate.set_color(m.WHITE))
        spec[2].add(chips, who)
        self.file(spec, 1, commits[1])

        plan = self.card("plan.md", [
            ("Files", "StatusPanel.tsx,  status.py,  test_status.py"),
            ("Order", "Endpoint, then panel, then navigation"),
            ("Proof", "Tests cover the four claim states"),
            ("Risk", "The claims API allows 50 requests a second")])
        self.go(at("plan"), 0.6, m.FadeIn(plan[0], plan[1]), names[1].animate.set_color(m.WHITE), names[2].animate.set_color(CHANGE))
        self.go(at("plan", 0.26), 0.6, m.FadeIn(plan[2][0]))
        self.go(at("plan", 0.55), 0.6, m.FadeIn(plan[2][1]))
        self.go(at("plan", 0.74), 0.6, m.FadeIn(plan[2][2]))
        self.go(at("risk", 0.08), 0.7, m.FadeIn(plan[2][3]), plan[2][:3].animate.set_opacity(0.35))
        y = plan[2][3].get_y()
        first = seat(words("50 requests a second, so", 29).move_to([self.COL, y, 0], aligned_edge=m.LEFT), y)
        fixed = m.VGroup(first, seat(words("cache the panel", 29, CHANGE).next_to(first, m.RIGHT, buff=0.14), y))
        self.go(at("risk", 0.73), 0.25, m.FadeOut(plan[2][3][1]))
        self.go(self.time, 0.5, m.FadeIn(fixed))
        cheap = m.VGroup(words("Now: one edit", 27, HUMAN), words("After the code: rework", 27, BAD)).arrange(m.RIGHT, buff=1.4)
        cheap.next_to(plan[0], m.DOWN, buff=0.17)
        self.go(at("cheap", 0.12), 0.6, m.FadeIn(cheap[0]))
        self.go(at("cheap", 0.66), 0.6, m.FadeIn(cheap[1]))
        self.go(commits[2] - 0.15, 0.25, m.FadeOut(plan[2][:3], plan[2][3][0], fixed, cheap))
        self.go(self.time, 0.7, m.ReplacementTransform(plan[0], self.files[2][0]), m.ReplacementTransform(plan[1], self.files[2][1]))
        # A glimpse of each remaining record.
        boxes = m.VGroup(*[m.VGroup(m.RoundedRectangle(width=1, height=1, corner_radius=0.12, color=HUMAN, stroke_width=3), tick(0.55)) for _ in range(4)]).arrange(m.RIGHT, buff=0.3)
        review = m.VGroup(words("agents check", 31, AGENT), tick(0.5, AGENT), person(0.9), words("a person approves", 31, HUMAN)).arrange(m.RIGHT, buff=0.35)
        spark = m.VGroup(m.Line([-3, -0.8, 0], [3, -0.8, 0], color=DIM, stroke_width=2.5),
                         m.VMobject(color=m.WHITE, stroke_width=4).set_points_as_corners(
                             [[-3 + 0.4 * i, v, 0] for i, v in enumerate((-.3, -.1, -.35, -.2, -.3, -.1, -.25, 0, .5, 1, .7, .1, -.2, -.1, -.3, -.2))]))
        glimpses = [m.VGroup(g, words(t, 27, DIM).next_to(g, m.DOWN, buff=0.4)).move_to([0, -0.9, 0]) for g, t in
                    ((boxes, "the diff, with every test passing"), (review, "the pull request and its findings"), (spark, "what happened in production"))]
        shown = None
        for i, g in zip((3, 4, 5), glimpses):
            if shown is not None:
                self.go(commits[i] - 0.25, 0.25, m.FadeOut(shown))
            self.go(commits[i], 0.8, m.FadeIn(self.files[i], shift=0.3 * m.DOWN), names[i - 1].animate.set_color(m.WHITE),
                    names[i].animate.set_color(CHANGE), m.FadeIn(g))
            shown = g
        self.go(at("bend") - 0.45, 0.4, m.FadeOut(shown))
        self.remove(*ghosts, *[g for f in ghosts for g in f])

        # Six stations on a line become six stations on a ring.
        spots = [np.array([4.6 * np.cos(a), 2.55 * np.sin(a), 0]) for a in np.pi / 2 + np.pi / 6 - np.arange(6) * np.pi / 3]
        stations = m.VGroup(*[m.VGroup(n, f) for n, f in zip(names, self.files)])
        ring = m.VGroup()
        for st, p in zip(stations, spots):
            c = st.copy()
            seat(c[0].move_to(p), p[1] + 0.68)
            c[1][0].move_to(p + 0.12 * m.UP)
            seat(c[1][1].move_to(p), p[1] - 0.42)
            ring.add(c)
        for r in ring:
            r[0].set_color(m.WHITE)

        def link(i, j):
            p, q = spots[i], spots[j]
            d = (q - p) / np.linalg.norm(q - p)
            reach = lambda v: min(1.15 / max(abs(v[0]), 1e-6), 0.85 / max(abs(v[1]), 1e-6))
            return m.Arrow(p + d * reach(d), q - d * reach(d), buff=0, stroke_width=4, color=DIM, tip_length=0.2)
        curved = m.VGroup(*[link(i, i + 1) for i in range(5)])
        back = link(5, 0).set_color(CHANGE)
        self.go(at("bend", 0.02), 2.6, *[m.Transform(a, b) for a, b in zip(stations, ring)],
                *[m.Transform(a, b) for a, b in zip(links, curved)])
        self.go(at("bend", 0.62), 1.1, m.GrowArrow(back))
        trail = m.VGroup()
        for i, (q, w, c) in enumerate([("Who asked?", "the intent", CHANGE), ("What was made?", "spec to code", AGENT), ("Who approved?", "the merges", HUMAN)]):
            y = 0.25 - 0.52 * i
            trail.add(m.VGroup(seat(words(q, 27, DIM).move_to([-0.15, y, 0], aligned_edge=m.RIGHT), y), seat(words(w, 27, c).move_to([0.15, y, 0], aligned_edge=m.LEFT), y)))
        head = words("The audit trail", 34, font=SERIF).move_to([0, 0.95, 0])
        self.go(at("trail", 0.06), 1.7, m.FadeIn(head), m.LaggedStart(
            *[m.Indicate(st[1][0], color=m.WHITE, scale_factor=1.25) for st in stations], lag_ratio=0.35))
        for part, row in zip((0.45, 0.61, 0.82), trail):
            self.go(at("trail", part), 0.5, m.FadeIn(row))
        self.leave()


class RedToGreen(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(at("again", 0.75), (57, 64, 69), duration=2.4, level=0.08)
        s.harmony(at("two", 0.9), (50, 57), duration=2, level=0.06)
        s.harmony(at("cheat", 0.6), (50, 56, 62), duration=2.4, level=0.08)
        s.harmony(at("rule", 0.5), (50, 57, 64, 66), duration=3, level=0.08)
        s.play(self)

        title = heading("Who checks the agent’s work?")
        steps = m.VGroup(*[
            m.VGroup(m.RoundedRectangle(width=3.0, height=1.05, corner_radius=0.18, color=AGENT, stroke_width=3), words(t, 30))
            for t in ("write", "run the tests")])
        steps[0].move_to([-3.6, 0.9, 0])
        steps[1].move_to([3.6, 0.9, 0])
        go = m.CurvedArrow(steps[0].get_top() + 0.1 * m.UP, steps[1].get_top() + 0.1 * m.UP, angle=-0.75, color=DIM, stroke_width=4)
        ret = m.CurvedArrow(steps[1].get_bottom() + 0.1 * m.DOWN, steps[0].get_bottom() + 0.1 * m.DOWN, angle=-0.75, color=DIM, stroke_width=4)
        self.go(0.2, 0.8, m.FadeIn(title))
        self.go(at("own", 0.35), 1.6, m.FadeIn(steps), m.Create(go), m.Create(ret))
        states = [(1, 0, 0, 1), (1, 1, 0, 1), (1, 1, 1, 1)]

        def results(state):
            g = m.VGroup()
            for ok in state:
                c = m.GREEN_B if ok else BAD
                box = m.RoundedRectangle(width=0.75, height=0.75, corner_radius=0.1, color=c, fill_color=c, fill_opacity=0.18, stroke_width=3)
                g.add(m.VGroup(box, (tick(0.42, c) if ok else cross(0.42, c)).move_to(box)))
            return g.arrange(m.RIGHT, buff=0.22).move_to([0, -2.0, 0])
        rows = [results(x) for x in states]
        caption = words("four claim states, four tests", 25, DIM).next_to(rows[0], m.DOWN, buff=0.25)
        dot = light(steps[0].get_top() + 0.1 * m.UP, AGENT, 0.085).set_z_index(5)
        self.go(at("again", 0.0), 0.4, m.FadeIn(dot))
        times = (0.07, 0.32, 0.56)
        for i, part in enumerate(times):
            if i:
                self.go(at("again", part) - 0.72, 0.6, m.MoveAlongPath(dot, ret.copy()))
            self.go(at("again", part), 0.8, m.MoveAlongPath(dot, go.copy()))
            shown = m.FadeIn(rows[0], caption) if i == 0 else m.ReplacementTransform(rows[i - 1], rows[i])
            self.go(self.time, 0.3, shown)
        who = person(0.8).next_to(rows[2], m.RIGHT, buff=0.7)
        self.go(at("again", 0.8), 0.6, m.FadeIn(who))

        def snippet(name, text, x):
            sheet = page(5.7, 1.9)
            return m.VGroup(sheet, mono(name, 24, DIM).move_to(sheet.get_corner(m.UL) + np.array([0.3, -0.35, 0]), aligned_edge=m.LEFT),
                            text).move_to([x, 0.85, 0])

        def code(value, color=m.WHITE):
            return m.VGroup(mono("return", 28, AGENT), mono(f'"{value}"', 28, color)).arrange(m.RIGHT, buff=0.22)

        def check(value, color=m.WHITE):
            return m.VGroup(mono("expect", 28, AGENT), mono(f'"{value}"', 28, color)).arrange(m.RIGHT, buff=0.22)
        left, right = snippet("status.py", code("paid").shift(0.25 * m.DOWN), -3.3), snippet("test_status.py", check("approved").shift(0.25 * m.DOWN), 3.3)
        q = heading("Two ways to turn this green")
        red = results((0,)).move_to([0, -1.3, 0])
        self.go(at("two"), 0.9, m.FadeOut(steps, go, ret, dot, rows[2], caption, who), m.FadeOut(title), m.FadeIn(q),
                m.FadeIn(left, right, red))
        good = code("approved", m.GREEN_B).move_to(left[2], aligned_edge=m.LEFT)
        keep = left[2].copy()
        green = results((1,)).move_to(red)
        l1 = words("Fix the code", 30, m.GREEN_B).move_to([-3.3, -0.65, 0])
        self.go(at("two", 0.5), 0.8, m.Transform(left[2], good), m.FadeIn(l1), m.FadeOut(red), m.FadeIn(green))
        ask = words("?", 60, CHANGE, SERIF).move_to([3.3, -0.65, 0])
        red2 = red.copy()
        self.go(at("two", 0.84), 0.8, m.Transform(left[2], keep), m.FadeOut(green), m.FadeIn(red2, ask), l1.animate.set_opacity(0.4))
        bad = check("paid", BAD).move_to(right[2], aligned_edge=m.LEFT)
        green2 = green.copy()
        l2 = words("Change the test", 30, BAD).move_to(ask)
        self.go(at("cheat", 0.1), 0.9, m.Transform(right[2], bad), m.FadeOut(red2, ask), m.FadeIn(green2, l2))
        wrong = words("Green, and still wrong", 28, DIM).next_to(green2, m.DOWN, buff=0.3)
        self.go(self.time, 0.5, m.FadeIn(wrong))

        # The same nine actions meet an instruction, then a hook.
        everything = m.VGroup(left, right, l1, l2, green2, wrong, q)
        lanes_y = (0.85, -1.65)
        t2 = heading("Advice, or a rule?")
        lane_names = m.VGroup(words("Instruction or skill", 29, AGENT).move_to([-6.4, lanes_y[0] + 0.95, 0], aligned_edge=m.LEFT),
                              words("Hook", 29, HUMAN).move_to([-6.4, lanes_y[1] + 0.95, 0], aligned_edge=m.LEFT))
        rails = m.VGroup(*[m.Line([-6.4, y, 0], [6.4, y, 0], color=m.GREY_D, stroke_width=3) for y in lanes_y])
        note = m.VGroup(page(2.7, 1.1, AGENT), words("Fix the code,\nnot the test.", 24)).move_to([0, lanes_y[0] + 1.0, 0])
        note[1].move_to(note[0]).shift(0.08 * m.LEFT)
        self.go(at("advice"), 0.9, m.FadeOut(everything), m.FadeIn(t2, lane_names[0], rails[0]))
        self.go(at("advice", 0.24), 0.7, m.FadeIn(note, shift=0.2 * m.DOWN))
        bar = m.Rectangle(width=0.22, height=1.5, color=HUMAN, fill_color=HUMAN, fill_opacity=0.6, stroke_width=2).move_to([0, lanes_y[1], 0])
        verbs = m.VGroup(*[words(v, 27, c) for v, c in (("allow", m.WHITE), ("ask", HUMAN), ("block", BAD))]).arrange(m.RIGHT, buff=0.55)
        verbs.move_to([0, lanes_y[1] - 1.15, 0])
        self.go(at("hook"), 0.8, m.FadeIn(rails[1], lane_names[1], bar))
        for part, v in zip((0.72, 0.8, 0.9), verbs):
            self.go(at("hook", part), 0.4, m.FadeIn(v))

        kinds = [0, 1, 0, 1, 1, 0, 1, 0, 1]
        slip = 6  # the one violation that gets past advice in this illustration
        go_t = m.ValueTracker(0.0)
        movers = m.VGroup()
        for lane, y in enumerate(lanes_y):
            for k, is_bad in enumerate(kinds):
                mark = (cross(0.4) if is_bad else m.Dot(radius=0.12, color=AGENT)).move_to([-7.6, y, 0])

                def move(o, k=k, y=y, lane=lane, is_bad=is_bad):
                    x = -7.6 - 0.95 * k + 23.2 * go_t.get_value()
                    alpha = 1.0
                    if is_bad and not (lane == 0 and k == slip) and x > -0.4:
                        alpha = max(0.0, 1 - (x + 0.4) / 0.5)
                        x = -0.4
                    o.move_to([x, y, 0]).set_stroke(opacity=alpha)
                    if not is_bad:
                        o.set_fill(opacity=alpha)
                mark.add_updater(move)
                movers.add(mark)
        self.add(movers)
        illus = words("Illustration. Crosses are attempts to edit a test.", 22, DIM).to_corner(m.DR, buff=0.35)
        self.go(at("both"), at("rule") - 0.4 - at("both"), go_t.animate(rate_func=m.linear).set_value(1), m.FadeIn(illus, run_time=0.6))
        movers.clear_updaters()
        self.remove(movers)
        sums = m.VGroup(words("rare", 40, BAD, SERIF).move_to([4.6, lanes_y[0] + 0.6, 0]), words("stopped", 40, HUMAN, SERIF).move_to([4.6, lanes_y[1] + 0.6, 0]))
        self.go(self.time, 0.3, m.FadeIn(sums))
        ends = m.VGroup(words("Knowledge goes here", 30, AGENT).move_to([-3.6, lanes_y[0] - 0.5, 0]),
                        words("Must-hold rules go here", 30, HUMAN).move_to([-3.6, lanes_y[1] - 0.5, 0]))
        self.go(at("rule", 0.1), 0.7, m.FadeOut(illus), m.FadeIn(ends[0]))
        self.go(at("rule", 0.62), 0.7, m.FadeIn(ends[1]))
        self.leave()


class ThePersonAtTheGate(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(at("where"), (50, 57), duration=2.4, level=0.07)
        s.harmony(at("free", 0.72), (50, 55), duration=2, level=0.07)
        s.harmony(at("sign", 0.4), (50, 57, 64, 66), duration=3.2, level=0.09)
        s.play(self)

        title = heading("Where does a person belong?")
        who = person(1.5).move_to([0, 0, 0])
        self.go(0.2, 0.8, m.FadeIn(title, who))

        diff = m.VGroup()
        rng = np.random.default_rng(4)
        for i in range(9):
            c = [m.GREY_B, m.GREEN_B, m.GREEN_B, m.GREY_B, m.RED_B, m.GREEN_B, m.GREY_B, m.GREEN_B, m.GREY_B][i]
            sign = {m.GREEN_B: "+", m.RED_B: "−"}.get(c, " ")
            line = m.Line([0, 0, 0], [rng.uniform(1.6, 3.2), 0, 0], color=c, stroke_width=7, stroke_opacity=0.6).move_to([-5.3, 1.6 - 0.4 * i, 0], aligned_edge=m.LEFT)
            diff.add(line)
            if sign.strip():
                diff.add(mono(sign, 24, c).move_to([-5.6, 1.6 - 0.4 * i, 0]))
        sheet = page(4.3, 4.3).move_to([-3.95, 0, 0])
        tag = words("a change", 26, CHANGE).next_to(sheet, m.DOWN, buff=0.2)
        passes = m.VGroup(*[words(t, 31, AGENT) for t in ("Bugs", "Security", "Matches the spec and plan")])
        passes.arrange(m.DOWN, buff=0.62, aligned_edge=m.LEFT).move_to([0.5, 0.6, 0], aligned_edge=m.LEFT)
        ticks = m.VGroup(*[tick(0.4, AGENT).next_to(p, m.LEFT, buff=0.3) for p in passes])
        agent = words("Agents, on every change", 25, DIM).move_to([-0.05, 2.35, 0], aligned_edge=m.LEFT)
        self.go(at("review"), 0.9, who.animate.scale(0.55).move_to([0.3, -1.75, 0]).set_opacity(0.35), m.FadeIn(sheet, diff, tag))
        self.go(at("review", 0.2), 0.6, m.FadeIn(agent))
        scan = m.Line([-6.0, 1.95, 0], [-1.9, 1.95, 0], color=AGENT, stroke_width=4)
        for p, name, t in zip((0.5, 0.62, 0.76), passes, ticks):
            scan.move_to([-3.95, 1.95, 0])
            self.add(scan)
            self.go(at("review", p), 0.8, scan.animate.set_y(-1.95), m.FadeIn(name), m.Create(t))
        self.remove(scan)
        judge = m.VGroup(words("Is this the right change?", 31, HUMAN), words("Is the risk acceptable?", 31, HUMAN)).arrange(m.DOWN, buff=0.3, aligned_edge=m.LEFT)
        judge.move_to([1.0, -1.75, 0], aligned_edge=m.LEFT)
        self.go(at("judge", 0.12), 0.7, who.animate.set_opacity(1))
        self.go(at("judge", 0.55), 0.6, m.FadeIn(judge[0]))
        self.go(at("judge", 0.75), 0.6, m.FadeIn(judge[1]))

        y = -0.2
        t2 = heading("How far may the agent go?")
        rail = m.Line([-6.3, y, 0], [6.3, y, 0], color=m.GREY_C, stroke_width=3)
        zones = m.VGroup(*[seat(words(n, 31).move_to([x, 0, 0]), y + 1.5) for n, x in (("Development", -4.4), ("Staging", -0.6), ("Production", 4.5))])
        walls = m.DashedLine([-2.5, y - 1.0, 0], [-2.5, y + 1.0, 0], color=m.GREY_D)
        gate = m.VGroup(*[m.Line([2.2, y + k * 0.06, 0], [2.2, y + k * 1.05, 0], color=HUMAN, stroke_width=9) for k in (1, -1)])
        dot = light([-6.1, y, 0], CHANGE, 0.1).set_z_index(5)
        rest = m.VGroup(title, who, sheet, diff, tag, passes, ticks, agent, judge)
        self.go(at("free", 0), 0.9, m.FadeOut(rest), m.FadeIn(t2, rail, zones, walls, gate, dot))
        freely = words("deploys freely", 26, AGENT).move_to([-4.4, y - 0.75, 0])
        self.go(at("free", 0.2), 1.6, dot.animate.move_to([-3.4, y, 0]), m.FadeIn(freely))
        prep = words("prepares the release", 26, AGENT).move_to([-0.6, y - 0.75, 0])
        self.go(at("free", 0.5), 1.9, dot.animate.move_to([1.85, y, 0]))
        self.go(at("free", 0.76), 0.6, m.FadeIn(prep))
        mgr = person(0.9).move_to([2.2, y - 1.75, 0])
        ml = words("release manager", 26, HUMAN).next_to(mgr, m.DOWN, buff=0.15)
        self.go(at("sign", 0.02), 0.7, m.FadeIn(mgr, ml))
        ok = tick(0.55).next_to(mgr, m.RIGHT, buff=0.3)
        self.go(at("sign", 0.38), 0.6, m.Create(ok), gate[0].animate.shift(0.75 * m.UP), gate[1].animate.shift(0.4 * m.DOWN).set_opacity(0))
        self.go(self.time, 1.2, dot.animate.move_to([4.5, y, 0]))
        rule = words("The author never approves its own change", 30).move_to([-2.7, -2.3, 0])
        rule.scale_to_fit_width(min(rule.width, 6.4))
        self.go(at("sign", 0.68), 0.7, m.FadeIn(rule))
        self.leave()


def failure_series():
    """Synthetic 5xx rate in percent. The bands come from the baseline alone."""
    rng = np.random.default_rng(11)
    base = 1.0 + 0.10 * np.clip(rng.normal(size=48), -1.6, 1.6)
    mean, sd = base.mean(), base.std()
    # Last baseline sample is calm; then a deployment drifts upwards.
    base[-1] = mean
    drift = mean + sd * np.array([0.5, 0.9, 1.45, 1.6, 2.35, 2.6, 3.5, 3.9])
    fall = mean + sd * np.array([2.2, 0.8, 0.1, -0.4, 0.3])
    return base, mean, sd, drift, fall


class ThreeSigma(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(at("log", 0.12), (50, 57), duration=1.8, level=0.075)
        s.harmony(at("diagnose", 0.08), (50, 57, 62), duration=1.9, level=0.08)
        s.harmony(at("act", 0.06), (50, 57, 62, 65), duration=2.2, level=0.085)
        s.harmony(at("write", 0.5), (50, 57, 64, 66, 73), duration=3.4, level=0.085)
        s.play(self)

        base, mean, sd, drift, fall = failure_series()
        assert 1 < drift[2] / sd - mean / sd < 2 < (drift[4] - mean) / sd < 3 < (drift[6] - mean) / sd
        data = np.concatenate([base, drift, fall])
        n = len(data)
        lo, hi = mean - 4.4 * sd, mean + 4.6 * sd
        ax = m.Axes(x_range=[0, n, n], y_range=[lo, hi, hi - lo], x_length=8.2, y_length=4.9,
                    axis_config={"color": m.GREY_B, "stroke_width": 2.5, "include_tip": False, "include_ticks": False}).move_to([-2.35, -0.35, 0])
        title = heading("Who notices when something drifts?")
        yl = words("failed requests", 25, DIM).next_to(ax.c2p(0, hi), m.UP, buff=0.12).align_to(ax, m.LEFT)
        xl = words("time", 25, DIM).next_to(ax, m.DOWN, buff=0.14)
        pts = [ax.c2p(i + 0.5, v) for i, v in enumerate(data)]
        self.go(0.2, 0.8, m.FadeIn(title))
        self.go(at("live", 0.35), 0.8, m.FadeIn(ax, yl, xl, words("Synthetic data", 21, DIM).to_corner(m.DR, buff=0.3)))

        def series(a, b):
            return m.VMobject(color=m.WHITE, stroke_width=3.2).set_points_as_corners(pts[a:b]).set_z_index(3)
        nb = len(base)
        self.go(at("metric", 0.35), 2.8, m.Create(series(0, nb), rate_func=m.linear))
        level = lambda k: ax.c2p(0, mean + k * sd)[1]
        x0, x1 = ax.c2p(0, 0)[0], ax.c2p(n, 0)[0]
        avg = m.DashedLine([x0, level(0), 0], [x1, level(0), 0], color=m.WHITE, stroke_width=2)
        cols = [m.TEAL_D, m.GOLD_D, m.RED_D]
        bands = m.VGroup()
        for k, c in enumerate(cols, 1):
            for sg in (1, -1):
                bands.add(m.Rectangle(width=x1 - x0, height=abs(level(k) - level(k - 1)), stroke_width=0, fill_color=c, fill_opacity=0.26)
                          .move_to([(x0 + x1) / 2, (level(sg * k) + level(sg * (k - 1))) / 2, 0]))
        edges = m.VGroup(*[m.Line([x0, level(k), 0], [x1, level(k), 0], color=c, stroke_width=2.5) for k, c in enumerate(cols, 1)])
        now = m.DashedLine([pts[nb - 1][0], ax.c2p(0, lo)[1], 0], [pts[nb - 1][0], level(3) + 0.35, 0], color=DIM, stroke_width=2)
        win = m.VGroup(words("baseline", 24, DIM).move_to([(x0 + pts[nb - 1][0]) / 2, level(-3) - 0.33, 0]),
                       words("now", 24, DIM).move_to([(x1 + pts[nb - 1][0]) / 2, level(-3) - 0.33, 0]))
        sig = m.VGroup(*[m.MathTex(rf"{k}\sigma", font_size=36, color=c).next_to([x1, level(k), 0], m.RIGHT, buff=0.14) for k, c in zip((1, 2, 3), (m.TEAL_B, m.GOLD_B, m.RED_B))])
        self.go(at("bands", 0.1), 0.8, m.Create(avg))
        for k, p in enumerate((0.62, 0.77, 0.87)):
            self.go(at("bands", p), 0.5, m.FadeIn(bands[2 * k:2 * k + 2], edges[k], sig[k]))
        det = m.VGroup(words("Detection", 27, DIM), words("a plain script", 31)).arrange(m.DOWN, buff=0.16, aligned_edge=m.LEFT).move_to([3.1, 1.85, 0], aligned_edge=m.LEFT)
        self.go(at("script", 0.05), 0.7, m.FadeIn(det, now, win))

        # The response widens with the size of the breach.
        px = 2.75
        tiers = []
        for y, k, a, b, c in ((0.75, 1, "log it", "", m.TEAL_B), (-0.35, 2, "Claude diagnoses", "read only", m.GOLD_B), (-1.75, 3, "Claude may act", "by pull request, or\nan approved rollback", m.RED_B)):
            top = m.VGroup(m.MathTex(rf"{k}\sigma", font_size=38, color=c), words(a, 30)).arrange(m.RIGHT, buff=0.25).move_to([px, y, 0], aligned_edge=m.LEFT)
            g = m.VGroup(top)
            if b:
                g.add(words(b, 23, DIM).next_to(top, m.DOWN, buff=0.16).align_to(top[1], m.LEFT))
            tiers.append(g)
        wide = max(t.get_right()[0] for t in tiers)
        assert wide < 6.95, wide
        stops = (nb + 3, nb + 5, nb + 7)
        prev = nb
        for key, stop, tier in zip(("log", "diagnose", "act"), stops, tiers):
            ring = m.Circle(radius=0.17, color=CHANGE, stroke_width=4).move_to(pts[stop - 1]).set_z_index(4)
            self.go(at(key) - 0.35, 0.8, m.Create(series(prev - 1, stop), rate_func=m.linear))
            self.go(self.time, 0.5, m.Create(ring), m.FadeIn(tier))
            prev = stop
        self.go(at("act", 0.62), 0.4, m.Create(series(prev - 1, nb + 8)))
        self.go(at("act", 0.78), 1.6, m.Create(series(nb + 7, n), rate_func=m.linear))
        rb = words("rollback", 25, HUMAN).next_to(pts[nb + 9], m.DOWN, buff=1.35)
        rb.align_to([x1 - 0.1, 0, 0], m.RIGHT)
        self.go(self.time, 0.4, m.FadeIn(rb))

        chart = m.Group(*[o for o in self.mobjects if o is not title])
        sheet = m.VGroup(page(6.3, 2.9, CHANGE), mono("intent.md", 30, CHANGE), words("Failure rate passed 3σ after a deployment", 24),
                         words("Rolled back. Rate is back to normal.", 24), words("Open question: what caused it?", 24))
        sheet[1].move_to(sheet[0].get_corner(m.UL) + np.array([0.35, -0.45, 0]), aligned_edge=m.LEFT)
        sheet[2:].arrange(m.DOWN, buff=0.3, aligned_edge=m.LEFT).next_to(sheet[1], m.DOWN, buff=0.35, aligned_edge=m.LEFT)
        sheet[2:].scale(min(1.2, 5.6 / sheet[2:].width), about_edge=m.UL)
        sheet.move_to([-3.5, 0, 0])
        self.go(at("write", 0.02), 0.8, m.FadeOut(chart), m.FadeIn(sheet[0]))
        self.go(at("write", 0.25), 1.0, m.FadeIn(sheet[1:]))
        c, r = np.array([3.6, 0, 0]), 2.0
        ang = np.pi / 2 + np.pi / 6 - np.arange(6) * np.pi / 3
        nodes = m.VGroup(*[seat(words(nm, 26, font=SERIF).move_to(c + 1.3 * r * np.array([np.cos(a), np.sin(a), 0])), 2.4 * np.sin(a)) for nm, a in zip(STAGES, ang)])
        loop = m.Circle(radius=1.75, color=DIM, stroke_width=3).move_to(c)
        beads = m.VGroup(*[m.Dot(c + 1.75 * np.array([np.cos(a), np.sin(a), 0]), radius=0.08) for a in ang])
        self.go(at("write", 0.5), 0.7, m.FadeIn(loop, beads, nodes))
        dot = light(beads[0].get_center(), CHANGE, 0.09).set_z_index(5)
        self.go(at("write", 0.62), 0.5, m.TransformFromCopy(sheet[0], dot), nodes[0].animate.set_color(CHANGE))
        path = m.Arc(radius=1.75, start_angle=ang[0], angle=-2 * np.pi, arc_center=c)
        self.go(self.time, at("triage") - 0.1 - self.time, m.MoveAlongPath(dot, path))
        opts = m.VGroup(person(0.75), *[words(t, 30, HUMAN) for t in ("Fix now", "Schedule", "Dismiss")]).arrange(m.RIGHT, buff=0.75).move_to([0, -3.2, 0])
        self.go(at("triage", 0.0), 0.6, m.FadeIn(opts[0]))
        for p, o in zip((0.44, 0.64, 0.84), opts[1:]):
            self.go(at("triage", p), 0.4, m.FadeIn(o))
        self.leave()


class WhereToStart(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(0.3, (50, 57, 64), duration=3.2, level=0.07)
        s.growing_chord([at("five", 0.4) + 0.6 * i for i in range(5)], (50, 57, 64, 66, 73), level=0.11)
        s.harmony(at("end", 0.95), (50, 57, 64, 66, 73), duration=4.2, level=0.09)
        s.play(self)

        y = 1.45
        left = -6 + (WEEKS["Build"] - BUILD_FAST) / 2
        bar = pipeline(BUILD_FAST, y, left=left)
        title = heading("What about the other blocks?")
        self.go(0.2, 1.0, m.FadeIn(title, bar))
        glow = m.VGroup(*[bar[i][0].copy().set_stroke(CHANGE, 5).set_fill(CHANGE, 0.14) for i in (0, 1, 3, 4)])
        self.go(at("back", 0.68), 0.9, m.FadeIn(glow))
        t1 = m.VGroup(words("write up an idea", 25, DIM), words("weeks to hours", 32, CHANGE)).arrange(m.DOWN, buff=0.18)
        t2 = m.VGroup(words("wait for a first review", 25, DIM), words("within minutes", 32, CHANGE)).arrange(m.DOWN, buff=0.18)
        t1.next_to(bar[0], m.DOWN, buff=0.5)
        t2.next_to(m.VGroup(bar[3], bar[4]), m.DOWN, buff=0.5)
        self.go(at("targets", 0.25), 0.8, m.FadeIn(t1))
        self.go(at("targets", 0.7), 0.8, m.FadeIn(t2))
        exp = words("Expected, not guaranteed", 26, DIM).move_to([0, -1.2, 0])
        git = m.VGroup(m.Line([-3.4, 0, 0], [3.4, 0, 0], color=DIM, stroke_width=3), m.Dot([-2.5, 0, 0], radius=0.11, color=CHANGE), m.Dot([2.5, 0, 0], radius=0.11, color=CHANGE)).set_y(-2.25)
        gl = m.VGroup(mono("intent.md", 24).next_to(git[1], m.DOWN, buff=0.18), mono("spec.md", 24).next_to(git[2], m.DOWN, buff=0.18),
                      words("time between two commits", 26, CHANGE).next_to(git[0], m.UP, buff=0.18))
        self.go(at("measure", 0.05), 0.6, m.FadeIn(exp))
        self.go(at("measure", 0.5), 0.9, m.FadeIn(git, gl))

        # Practices whose prerequisites the article lists as "None" or "None required".
        t3 = heading("Five practices with no prerequisites")
        items = [(0, "Capture ideas as intent.md"), (2, "Write a CLAUDE.md"), (2, "Turn one policy into a skill"),
                 (3, "Let the agent run the tests"), (4, "Make one approval gate a hook")]
        rows = m.VGroup()
        for i, (stage, text) in enumerate(items):
            yy = 0.15 - 0.68 * i
            rows.add(m.VGroup(seat(words(STAGES[stage], 26, DIM).move_to([-2.9, yy, 0], aligned_edge=m.RIGHT), yy), m.Dot([-2.5, yy, 0], radius=0.07, color=CHANGE),
                              seat(words(text, 31).move_to([-2.1, yy, 0], aligned_edge=m.LEFT), yy)))
        self.go(at("five", 0.0), 0.8, m.FadeOut(t1, t2, exp, git, gl), m.FadeOut(title), m.FadeIn(t3))
        for i, r in enumerate(rows):
            self.go(at("five", 0.4) + 0.6 * i - 0.05, 0.45, m.FadeIn(r, shift=0.1 * m.UP))
        self.go(at("pick", 0.35), 1.0, m.Indicate(glow, color=m.WHITE, scale_factor=1))

        # Final picture: the ring, with people where judgment is needed.
        ang = np.pi / 2 + np.pi / 6 - np.arange(6) * np.pi / 3
        R, S = 3.6, 2.3
        pos = lambda a, k=1.0: np.array([R * k * np.cos(a), S * k * np.sin(a) + 0.1, 0])
        loop = m.Ellipse(width=2 * R, height=2 * S, color=DIM, stroke_width=3).shift(0.1 * m.UP)
        nodes = m.VGroup()
        for nm, a in zip(STAGES, ang):
            w = words(nm, 30, font=SERIF)
            p = pos(a)
            out = np.array([np.sign(round(np.cos(a), 3)), 0, 0])
            w.next_to(p, out if abs(np.sin(a)) < 0.1 else np.array([0, np.sign(np.sin(a)), 0]), buff=0.28)
            seat(w, p[1] + (0 if abs(np.sin(a)) < 0.1 else 0.45 * np.sign(np.sin(a))))
            nodes.add(m.VGroup(m.Dot(p, radius=0.08), w))
        # Gates named in the article: accept intent, accept spec and plan, approve merge, release, triage.
        mids = ang - np.pi / 6
        gates = m.VGroup(*[m.VGroup(m.Circle(radius=0.36, color=m.BLACK, fill_color=m.BLACK, fill_opacity=1, stroke_width=0), person(0.5)).move_to(pos(a)) for a in mids])
        self.go(at("end") - 0.8, 1.0, m.FadeOut(rows, glow, t3), *[m.ReplacementTransform(b, nodes[i]) for i, b in enumerate(bar)], m.FadeIn(nodes[5], loop))
        dot = light(pos(ang[0]), CHANGE, 0.1).set_z_index(5)
        turn = m.ValueTracker(0.0)
        dot.add_updater(lambda d: d.move_to(pos(ang[0] - turn.get_value())))
        self.add(dot)
        line1 = words("Agents carry the change.", 33, AGENT, SERIF)
        line2 = words("People stand at the gates.", 33, HUMAN, SERIF)
        m.VGroup(line1, line2).arrange(m.DOWN, buff=0.25).move_to([0, 0.1, 0])
        credit = words("Based on “The AI-native SDLC playbook”, Anthropic", 21, DIM).to_edge(m.DOWN, buff=0.22)
        end = self.length - 0.9
        t0 = self.time
        total = end - t0
        w1 = max(0.05, at("end", 0.1) - t0)
        w2 = max(0.05, at("end", 0.55) - at("end", 0.1) - 0.7)
        rest = total - (w1 + 0.7 + w2 + 0.8 + 0.7)  # fill the group, or play() would stretch it
        self.go(t0, total, turn.animate(rate_func=m.linear).set_value(2 * np.pi),
                m.Succession(m.Wait(w1), m.FadeIn(line1, run_time=0.7),
                             m.Wait(w2),
                             m.AnimationGroup(m.FadeIn(line2), m.FadeIn(gates), run_time=0.8), m.FadeIn(credit, run_time=0.7), m.Wait(rest)))
        dot.clear_updaters()
        self.leave(0.8)
