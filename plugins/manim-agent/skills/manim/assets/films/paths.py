"""Five places, sixteen paths. A random walk you can hear.

The number on each vertex counts the paths to it. When row n arrives,
n+1 pitches sound simultaneously, one per reachable vertex. The number
of notes represents the width of the row, not the sum of its labels.
"""

from itertools import product
from math import comb

import manim as m
import numpy as np
from film_tools import Score, label, light, title, until

LEFT_COLOR, RIGHT_COLOR, ACCENT = m.BLUE_B, m.RED_B, m.YELLOW_A
COLOR = {"L": LEFT_COLOR, "R": RIGHT_COLOR}
STEPS = 4
ROW_CUES = (51.4, 52.52, 53.46, 55.06, 57.18)
PIANO = (50, 57, 64, 66, 73)  # D, A, E, F#, C# · a widely voiced D major ninth
DURATION = 80


def rows(n=STEPS):
    counts = [1]
    yield counts
    for _ in range(n):
        counts = [left + right for left, right in zip([0] + counts, counts + [0], strict=True)]
        yield counts


def routes(n=STEPS):
    groups = [[] for _ in range(n + 1)]
    for steps in product("LR", repeat=n):
        word = "".join(steps)
        groups[word.count("R")].append(word)
    return groups


def vertex(row, column, small=False):
    x = (-2.85 if small else 0) + (2 * column - row) * (0.79 if small else 1.18)
    return np.array([x, 2.03 - 1.06 * row, 0])


def route(word, small=False):
    return [vertex(k, word[:k].count("R"), small) for k in range(len(word) + 1)]


def music():
    s = Score(DURATION)
    s.harmony(0.10, (50, 57, 64), duration=3.35, level=0.07)
    # Different paths landing in the middle have the same sound.
    for landing in (7.2, 24.7, 26.95):
        s.harmony(landing, (57, 64, 73), duration=1.75, level=0.092)
    s.harmony(16.85, (50,), duration=1.4, level=0.083, pan=-0.38)
    s.harmony(45.46, (50, 57), duration=1.62, level=0.082)
    s.growing_chord(ROW_CUES, PIANO, release=3.25, level=0.141, spread=0.48)
    s.harmony(72.2, PIANO, duration=3.04, level=0.085)
    return s


def lattice(small=False):
    """Quiet scaffold. In every view blue is left and red is right."""
    edges, points = m.VGroup(), m.VGroup()
    for r in range(STEPS + 1):
        for j in range(r + 1):
            p = vertex(r, j, small)
            if r < STEPS:
                for step, color in enumerate((LEFT_COLOR, RIGHT_COLOR)):
                    edges.add(
                        m.Line(
                            p,
                            vertex(r + 1, j + step, small),
                            color=color,
                            stroke_width=2.75,
                            stroke_opacity=0.47,
                        )
                    )
            mark = m.Dot(p, radius=0.061, color=m.GREY_A)
            if r == STEPS:
                mark = m.VGroup(mark, m.Circle(radius=0.18, stroke_width=2, color=m.GREY_B).move_to(p))
            points.add(mark)
    return m.VGroup(edges, points)


def chip(letter, width):
    square = m.Square(
        side_length=width, stroke_width=1.6, color=COLOR[letter], fill_color=COLOR[letter], fill_opacity=0.27
    )
    glyph = label(letter, 30, COLOR[letter]).scale_to_fit_height(width * 0.53)
    return m.VGroup(square, glyph)


def strip(word, center, width=0.60):
    return m.VGroup(*(chip(c, width) for c in word)).arrange(m.RIGHT, buff=0.089 * width).move_to(center)


def badge(row, column, number):
    fill = m.interpolate_color(m.BLUE_E, m.BLACK, 0.64)
    circle = m.Circle(radius=0.302, color=m.BLUE_B, fill_color=fill, fill_opacity=1, stroke_width=2.25)
    value = m.MathTex(str(number), font_size=41)
    return m.VGroup(circle, value).move_to(vertex(row, column)).set_z_index(4)


def arrow_between(p, q, color):
    return m.Arrow(
        p, q, buff=0.31, stroke_width=5.8, color=color, max_tip_length_to_length_ratio=0.2
    ).set_z_index(3)


def trace(scene, word, end, *, small=False, choices=None):
    """Reveal each decision in the graph and in its matching place in the row."""
    start = scene.time
    points = route(word, small)
    path = m.VGroup()
    head = light(points[0], ACCENT, 0.083).set_z_index(5)
    scene.add(head)
    for i, choice in enumerate(word):
        target = points[i + 1]
        segment = m.Line(points[i], target, color=COLOR[choice], stroke_width=5.3)
        path.add(segment)
        actions = [m.Create(segment), head.animate.move_to(target)]
        if choices is not None:
            actions.append(m.FadeIn(choices[i], shift=0.12 * m.DOWN))
        until(scene, start + (end - start) * (i + 1) / len(word), *actions)
    return path, head


def parent_sum(scene, labels, row, j, start, end, question=None):
    """Lift copies of the parents' counts into a single addition."""
    child = vertex(row, j)
    a, b = labels[row - 1][j - 1], labels[row - 1][j]
    arrows = m.VGroup(
        arrow_between(a.get_center(), child, RIGHT_COLOR), arrow_between(b.get_center(), child, LEFT_COLOR)
    )
    halo = m.VGroup(
        *[
            m.Circle(radius=0.359, stroke_width=2.3, color=color).move_to(source)
            for color, source in ((RIGHT_COLOR, a), (LEFT_COLOR, b))
        ]
    )
    values = comb(row - 1, j - 1), comb(row - 1, j)
    eq = m.MathTex(str(values[0]), "+", str(values[1]), "=", str(sum(values)), font_size=48).set_y(-3.20)
    eq[0].set_color(RIGHT_COLOR)
    eq[2].set_color(LEFT_COLOR)
    eq[4].set_color(ACCENT)
    dt = end - start
    until(
        scene,
        start + dt * 0.28,
        m.Create(halo[0]),
        m.GrowArrow(arrows[0]),
        m.TransformFromCopy(a[1], eq[0], path_arc=0.53),
    )
    until(
        scene,
        start + dt * 0.63,
        m.Create(halo[1]),
        m.GrowArrow(arrows[1]),
        m.FadeIn(eq[1]),
        m.TransformFromCopy(b[1], eq[2], path_arc=-0.53),
    )
    answer = (
        m.ReplacementTransform(question, labels[row][j])
        if question is not None
        else m.Indicate(labels[row][j][1], color=ACCENT)
    )
    until(scene, end, m.FadeIn(eq[3:]), answer)
    return m.VGroup(eq, arrows, halo)


class PathsToTheMiddle(m.Scene):
    def construct(self):
        music().play(self, under_voice=0.39)
        self.next_section("Five destinations")
        graph = lattice()
        headline = title("Four turns. Where will the dot land?", size=42)
        dot = light(vertex(0, 0), ACCENT, 0.083).set_z_index(5)
        first = m.VGroup(
            *[
                arrow_between(vertex(0, 0), vertex(1, j), color)
                for j, color in enumerate((LEFT_COLOR, RIGHT_COLOR))
            ]
        )
        halves = m.VGroup(
            *[
                m.MathTex(r"\frac12", font_size=42, color=color).move_to([x, 1.76, 0])
                for x, color in [(-1.32, LEFT_COLOR), (1.32, RIGHT_COLOR)]
            ]
        )
        self.add(headline, graph, dot)
        until(self, 1.55, m.GrowArrow(first[0]), m.FadeIn(halves[0]))
        until(self, 2.9, m.GrowArrow(first[1]), m.FadeIn(halves[1]))
        until(self, 3.72)
        until(self, 4.18, m.FadeOut(first, halves))
        self.remove(dot)
        walk, dot = trace(self, "LRRL", 7.2)
        bins = m.VGroup(
            *[m.Circle(radius=0.258, stroke_width=3, color=ACCENT).move_to(vertex(4, j)) for j in range(5)]
        )
        until(self, 8.52, m.LaggedStart(*[m.Create(b) for b in bins], lag_ratio=0.28))
        query = m.MathTex(r"P(\text{middle})", r"\stackrel{?}{=}", r"\frac{1}{5}", font_size=45).set_y(-3.17)
        query[0].set_color(ACCENT)
        until(self, 9.83, m.FadeOut(bins[0:2], bins[3:]), m.FadeIn(query))
        until(self, 12.62)
        until(self, 13.32, m.FadeOut(walk, dot, bins[2], query, headline))

        self.next_section("Different paths")
        left_graph = lattice(small=True)
        extreme = title("How could you get to the far left?", size=41)
        until(self, 14.5, m.ReplacementTransform(graph, left_graph), m.FadeIn(extreme))
        left_word = strip("LLLL", [3.58, 0.38, 0])
        left_only, ball = trace(self, "LLLL", 16.85, small=True, choices=left_word)
        only = label("Only one path", 29).move_to([3.58, -0.57, 0])
        until(self, 17.55, m.FadeIn(only))
        until(self, 18.39, m.FadeOut(extreme, left_only, ball, left_word, only))
        middle = title("Two lefts and two rights", size=43)
        target = m.Circle(radius=0.273, stroke_width=3.5, color=ACCENT).move_to(vertex(4, 2, True))
        until(self, 19.46, m.FadeIn(middle), m.Create(target))
        tiles = m.VGroup(*[chip(c, 0.61) for c in "LLRR"]).arrange(m.RIGHT, buff=0.09)
        tiles.move_to([3.58, 0.25, 0])
        until(self, 20.86, m.LaggedStart(*[m.FadeIn(p) for p in tiles], lag_ratio=0.16))
        exchange = m.CyclicReplace(tiles[1], tiles[2], path_arc=m.PI)
        until(self, 21.93, exchange)
        until(self, 22.56, m.FadeOut(tiles))
        two = strip("LLRR", [3.58, 0.79, 0])
        alt = strip("LRLR", [3.58, -0.34, 0])
        route_a, tip_a = trace(self, "LLRR", 24.7, small=True, choices=two)
        until(self, 25.05, route_a.animate.set_opacity(0.4), m.FadeOut(tip_a))
        route_b, tip_b = trace(self, "LRLR", 26.95, small=True, choices=alt)
        same = label("Same destination", 27, ACCENT).move_to([3.58, -1.50, 0])
        until(self, 28.1, m.FadeIn(same), route_a.animate.set_opacity(1))
        until(self, 29.65, m.Indicate(target, color=ACCENT))
        until(self, 30.75)
        until(self, 31.52, m.FadeOut(two, alt, route_a, route_b, tip_b, target, same, middle))

        self.next_section("Build the count")
        graph = lattice()
        count = title("Can we count without listing every path?", size=39)
        until(self, 33.25, m.ReplacementTransform(left_graph, graph), m.FadeIn(count))
        until(self, 34.18)
        labels = [m.VGroup(*[badge(i, j, n) for j, n in enumerate(row)]) for i, row in enumerate(rows())]
        ask = m.MathTex("?", color=ACCENT, font_size=49).move_to(vertex(2, 1))
        graph.save_state()
        until(self, 35.8, graph.animate.fade(0.27))
        until(self, 36.85, m.FadeIn(labels[0]))
        until(self, 38.12, m.FadeIn(labels[1]))
        until(self, 39.16, m.FadeIn(ask))
        until(self, 40.55)
        until(self, 41.31, m.FadeIn(labels[2][0], labels[2][2]))
        calc = parent_sum(self, labels, 2, 1, 41.31, 45.46, question=ask)
        until(self, 46.66)
        until(self, 47.42, m.FadeOut(calc, *labels[:3], count))

        self.next_section("A chord for each row")
        listen = title("One note for each reachable point", size=42)
        until(self, 48.5, m.FadeIn(listen))
        until(self, 49.84, m.Restore(graph))
        until(self, ROW_CUES[0] - 0.23)
        for i, (start, row) in enumerate(zip(ROW_CUES, labels, strict=True)):
            # Give the first hint of the row just before the sound starts.
            if i:
                until(self, start - 0.23)
            # The halo reaches each newly sounded place as its note blooms.
            rings = m.VGroup(
                *[
                    m.Circle(radius=0.35, stroke_width=3, color=ACCENT).move_to(vertex(i, j))
                    for j in range(i + 1)
                ]
            )
            until(self, start + 0.14, m.FadeIn(row, shift=0.11 * m.DOWN), m.FadeIn(rings))
            until(self, start + 0.56, m.FadeOut(rings))
        until(self, 58.2)
        until(self, 58.75, m.FadeOut(listen))
        parents = title("How did we get six?", size=42)
        until(self, 59.14, m.FadeIn(parents))
        calc = parent_sum(self, labels, 4, 2, 59.14, 62.28)
        until(self, 62.86)
        until(self, 63.53, m.FadeOut(calc, graph, *labels[:4], parents))

        self.next_section("Count the equally likely things")
        outcomes = routes()
        blocks = m.VGroup(
            *[
                m.VGroup(
                    *[
                        strip(word, vertex(4, j) + m.UP * (0.71 + h * 0.50), width=0.399)
                        for h, word in enumerate(words)
                    ]
                )
                for j, words in enumerate(outcomes)
            ]
        )
        total = sum(map(len, outcomes))
        fair = title(f"{total} equally likely paths", size=43)
        until(
            self,
            65.8,
            m.LaggedStart(
                *[m.FadeIn(p, shift=0.22 * m.UP) for stack in blocks for p in stack], lag_ratio=0.095
            ),
            m.FadeIn(fair),
        )
        per_path = m.MathTex(r"\left(\frac12\right)^4", "=", rf"\frac1{{{total}}}", font_size=43).set_y(2.07)
        until(self, 66.95, m.FadeIn(per_path))
        until(self, 68)
        other = m.VGroup(blocks[0], blocks[1], blocks[3], blocks[4])
        until(self, 68.74, m.FadeOut(fair, per_path), other.animate.fade(0.7))
        result = m.MathTex(r"P(\text{middle})", "=", r"\frac{6}{16}", "=", r"\frac38", font_size=54).set_y(
            2.63
        )
        result[0].set_color(ACCENT)
        result[4].set_color(ACCENT)
        until(self, 69.8, m.FadeIn(result[:2]), m.Indicate(labels[4][2], color=ACCENT))
        # Read up the column. Flying the fraction through these small tiles
        # obscures the very evidence that justifies its numerator.
        until(
            self,
            71.16,
            m.LaggedStart(
                *[m.Indicate(word, color=ACCENT, scale_factor=1.04) for word in blocks[2]],
                m.FadeIn(result[2], shift=0.11 * m.UP),
                lag_ratio=0.32,
            ),
        )
        until(self, 72.2, m.FadeIn(result[3:]))
        until(self, 74)
        original = m.VGroup(*[strip(word, vertex(4, 0) + m.UP * 0.71, width=0.399) for word in outcomes[0]])
        until(self, 75.15, m.Transform(blocks[0], original))
        ring1 = m.Circle(radius=0.376, color=m.WHITE, stroke_width=2.8).move_to(vertex(4, 0))
        ring6 = m.Circle(radius=0.376, color=ACCENT, stroke_width=2.8).move_to(vertex(4, 2))
        comparison = label("Six paths to the middle, one to the far left.", 26).set_y(-3.22)
        until(self, 76.45, m.Create(ring6), m.Create(ring1), m.FadeIn(comparison))
        until(self, DURATION)
