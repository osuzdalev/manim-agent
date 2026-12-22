"""CE-only adaptation of the earlier repository's scaled/multi-head examples.

Upstream: adithya-s-k/manim_skill, CE examples/attention/scenes.py.
See LICENSE.upstream and README.md for attribution and corrections.
"""
import numpy as np
from manim import *
from model import HEADS, QUERY, TOKENS, N, data

Text.set_default(font="sans-serif", color=WHITE)


def small_matrix(values, height=2.35):
    return DecimalMatrix(values,
                         element_to_mobject_config={"font_size": 25, "num_decimal_places": 2},
                         h_buff=1.15, v_buff=0.62).scale_to_fit_height(height)


def numeric_grid(values, mode, cell_size=0.57):
    """Rows are queries, columns keys; numeric values drive every cell."""
    group = VGroup()
    group.cells, group.entries = {}, {}
    for row in range(N):
        for col in range(N):
            value = float(values[row, col])
            masked = mode == "masked" and col > row
            if mode == "weights":
                color, opacity = PURE_YELLOW, value * 0.75
            else:
                color, opacity = (BLUE if value >= 0 else RED), min(abs(value)/2, 1)*0.55
            square = Square(side_length=cell_size, stroke_color=WHITE, stroke_width=0.8,
                            fill_color=BLACK if masked else color, fill_opacity=1 if masked else opacity)
            square.move_to([(col-(N-1)/2)*cell_size, ((N-1)/2-row)*cell_size, 0])
            value_text = "×" if masked else (f"{value:.2f}" if not (mode == "weights" and col > row) else "0")
            text = Text(value_text, font_size=16).move_to(square)
            group.cells[row, col], group.entries[row, col] = square, text
            group.add(square, text)
    return group


def head_panel(weights, color, index):
    """Adapted from upstream create_attention_pattern; dot AREA represents weight."""
    cell_size = 0.36
    border = Rectangle(width=N*cell_size+0.08, height=N*cell_size+0.08,
                       color=WHITE, stroke_width=1.2, fill_color=BLACK, fill_opacity=1)
    grid, dots = VGroup(), VGroup()
    for row in range(N):
        for col in range(N):
            center = np.array([(col-(N-1)/2)*cell_size, ((N-1)/2-row)*cell_size, 0])
            grid.add(Square(side_length=cell_size, color=WHITE, stroke_width=0.5).move_to(center))
            if weights[row, col] > 0:
                dots.add(Dot(center, radius=0.15*np.sqrt(weights[row, col]), color=color))
    label = Text(f"Head {index+1}", font_size=18).next_to(border, UP, buff=0.1)
    return VGroup(border, grid, dots, label)


class ScaledDotProductAttention(Scene):
    def construct(self):
        h = data()["heads"][0]
        title = Text("From tokens to attention", font_size=40).to_edge(UP, buff=0.3)
        footer = Text("Untrained toy model  •  numbers rounded for display", font_size=22).to_edge(DOWN, buff=0.2)
        self.add(title, footer)
        tokens = VGroup(*[
            VGroup(Rectangle(width=1.35, height=0.58, color=WHITE), Text(word, font_size=24))
            for word in TOKENS
        ]).arrange(RIGHT, buff=0.25).move_to([0, 2.25, 0])
        self.play(LaggedStart(*[FadeIn(t) for t in tokens], lag_ratio=0.12), run_time=1.3)
        cards = VGroup()
        for x, letter, color, values in zip((-4.1, 0, 4.1), ("Q", "K", "V"), (BLUE, GREEN, RED),
                                             (h["q"], h["k"], h["v"])):
            label = MathTex(letter, "=", "X", f"W_{letter}", font_size=36)
            label[0].set_color(color)
            label.move_to([x, 1.2, 0])
            matrix = small_matrix(values).move_to([x, -0.45, 0])
            dims = Text(f"{N} tokens × {values.shape[1]} features", font_size=21).move_to([x, -2.0, 0])
            cards.add(VGroup(label, matrix, dims))
        self.play(LaggedStart(*[FadeIn(c) for c in cards], lag_ratio=0.15), run_time=1.2)
        self.wait(3.5)
        self.play(FadeOut(tokens, cards, title), run_time=0.6)

        title = Text("One row, one query", font_size=40).to_edge(UP, buff=0.3)
        self.play(FadeIn(title), run_time=0.5)
        grid = numeric_grid(h["scores"], "scores").move_to([-3.3, 0.05, 0])
        labels = VGroup()
        for idx, word in enumerate(TOKENS):
            labels.add(Text(word, font_size=19).next_to(grid.cells[idx, 0], LEFT, buff=0.18))
            labels.add(Text(word, font_size=19).next_to(grid.cells[0, idx], UP, buff=0.18))
        keys = Text("Keys (columns)", font_size=22).move_to([-3.3, 2.65, 0])
        queries = Text("Queries", font_size=22).rotate(PI/2).move_to([-6.15, 0.05, 0])
        highlight = SurroundingRectangle(VGroup(*[grid.cells[QUERY, j] for j in range(N)]),
                                         color=BLUE, buff=0.025, stroke_width=3)
        self.play(FadeIn(grid, labels, keys, queries), Create(highlight), run_time=1.2)

        def right_panel(step, formula, values):
            label = Text(step, font_size=27).move_to([3.15, 2.25, 0])
            equation = MathTex(formula, font_size=38).move_to([3.15, 1.35, 0])
            row = VGroup(*[Text(v, font_size=21) for v in values]).arrange(RIGHT, buff=0.25)
            row.scale_to_fit_width(min(row.width, 5.6)).move_to([3.15, 0.15, 0])
            selected = Text('Query: "sat"  •  row 3', font_size=22).move_to([3.15, 0.75, 0])
            return VGroup(label, equation, selected, row)

        scores = right_panel("1. Compare query and keys", r"S=\frac{QK^T}{\sqrt{3}}",
                             [f"{v:.3f}" for v in h["scores"][QUERY]])
        self.play(FadeIn(scores), run_time=0.8)
        self.wait(3)
        masked = numeric_grid(h["scores"], "masked").move_to(grid)
        mask_panel = right_panel("2. Hide future tokens", r"j>i\ \Longrightarrow\ S_{ij}=-\infty",
                                 [f"{v:.3f}" if j <= QUERY else "−∞" for j, v in enumerate(h["scores"][QUERY])])
        self.play(FadeOut(scores, grid), run_time=0.35)
        self.play(FadeIn(masked, mask_panel), run_time=0.55)
        self.bring_to_front(highlight)
        self.wait(3)
        weighted = numeric_grid(h["weights"], "weights").move_to(masked)
        softmax_panel = right_panel("3. Normalize each row", r"A=\operatorname{softmax}_{\rm row}(S)",
                                    [f"{v:.3f}" for v in h["weights"][QUERY]])
        sum_note = Text("Allowed weights sum to 1. Future weights are 0.", font_size=21).move_to([3.15, -0.6, 0])
        softmax_panel.add(sum_note)
        self.play(FadeOut(masked, mask_panel), run_time=0.35)
        self.play(FadeIn(weighted, softmax_panel), highlight.animate.set_color(PURE_YELLOW), run_time=0.55)
        self.bring_to_front(highlight)
        self.wait(3.5)
        self.play(FadeOut(softmax_panel), run_time=0.4)
        output_label = Text("4. Mix the value vectors", font_size=27).move_to([3.15, 2.25, 0])
        output_formula = MathTex(r"o_3=\sum_{j=1}^{3}A_{3j}v_j", font_size=38).move_to([3.15, 1.35, 0])
        terms = VGroup()
        for j in range(QUERY+1):
            weight = Text(f"{h['weights'][QUERY,j]:.3f} ×", color=PURE_YELLOW, font_size=24)
            value = Text(f"[{h['v'][j,0]:.3f}, {h['v'][j,1]:.3f}]", color=RED, font_size=24)
            terms.add(VGroup(weight, value).arrange(RIGHT, buff=0.18))
        terms.arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([3.15, -0.05, 0])
        out = h["output"][QUERY]
        result = MathTex(r"o_3\approx", rf"[{out[0]:.3f},\ {out[1]:.3f}]", font_size=36).move_to([3.15, -1.55, 0])
        result[1].set_color(RED)
        self.play(FadeIn(output_label, output_formula), run_time=0.7)
        self.play(LaggedStart(*[FadeIn(term) for term in terms], lag_ratio=0.3), run_time=1.8)
        self.play(Write(result), run_time=0.8)
        self.wait(4)
        self.play(FadeOut(*self.mobjects), run_time=0.6)


class MultiHeadedAttention(ThreeDScene):
    """Adapted CE depth-stack reveal, truthful count, computed causal matrices."""
    def construct(self):
        d = data()
        title = Text("12 heads, 12 sets of projections", font_size=38).to_edge(UP, buff=0.3)
        subtitle = Text("Rows: queries  •  columns: keys  •  dot area: attention weight", font_size=21).next_to(title, DOWN, buff=0.2)
        caption = Text("Each head uses its own Q, K, and V projections.", font_size=25).to_edge(DOWN, buff=0.25)
        self.add_fixed_in_frame_mobjects(title, subtitle, caption)
        colors = [BLUE, RED, GREEN, PURE_YELLOW]
        heads = VGroup(*[head_panel(h["weights"], colors[i % 4], i)
                         for i, h in enumerate(d["heads"])])
        for i, head in enumerate(heads):
            head.shift(OUT * ((HEADS-1)/2-i)*0.38)
            if i:
                head[3].set_opacity(0)
        self.set_camera_orientation(phi=0, theta=-90*DEGREES, focal_distance=100)
        self.play(FadeIn(heads[0]), run_time=1)
        self.wait(1)
        self.play(heads[0][3].animate.set_opacity(0), run_time=0.3)
        self.move_camera(phi=65*DEGREES, theta=-50*DEGREES, run_time=2.5)
        self.play(LaggedStart(*[FadeIn(h) for h in heads[1:]], lag_ratio=0.1), run_time=2.5)
        self.wait(2)
        # Return to the front before spreading panels, keeping them clear of the HUD.
        targets = []
        for i, head in enumerate(heads):
            target = head.copy().scale(0.64).move_to([-4.8+3.2*(i%4), 1.8-1.8*(i//4), 0])
            targets.append(target)
        self.move_camera(phi=0, theta=-90*DEGREES, run_time=2)
        self.play(*[Transform(head, target) for head, target in zip(heads, targets)], run_time=2)
        self.play(*[head[3].animate.set_opacity(1) for head in heads], run_time=0.4)
        self.wait(4)
        self.play(FadeOut(*heads), run_time=0.6)
        new_title = Text("Combine the head outputs", font_size=38).move_to(title)
        new_caption = Text("Concatenate features, then apply an output projection.", font_size=25).move_to(caption)
        self.add_fixed_in_frame_mobjects(new_title, new_caption)
        self.remove(new_title, new_caption)
        self.play(Succession(FadeOut(title, subtitle, caption), FadeIn(new_title, new_caption)), run_time=0.8)
        head_formula = MathTex(r"O_h=A_hV_h\quad(6\times2)\qquad h=1,\ldots,12", font_size=36).move_to([0, 2, 0])
        joined = VGroup(*[
            Rectangle(width=0.38, height=1.7, color=WHITE, stroke_width=1.2,
                      fill_color=colors[i%4], fill_opacity=0.45)
            for i in range(HEADS)
        ]).arrange(RIGHT, buff=0.02).move_to([-3.5, 0, 0])
        joined_label = MathTex(r"\operatorname{Concat}(O_1,\ldots,O_{12})", font_size=28).next_to(joined, UP, buff=0.3)
        joined_dims = MathTex(r"6\times24", font_size=30).next_to(joined, DOWN, buff=0.25)
        wo = Rectangle(width=1.1, height=1.7, color=WHITE).move_to([1.1, 0, 0])
        wo_label = MathTex(r"W^O", font_size=34).next_to(wo, UP, buff=0.3)
        wo_dims = MathTex(r"24\times4", font_size=30).next_to(wo, DOWN, buff=0.25)
        result = Rectangle(width=1.5, height=1.7, color=WHITE, fill_color=BLUE, fill_opacity=0.35).move_to([4.8, 0, 0])
        result_label = Text("Output", font_size=26).next_to(result, UP, buff=0.3)
        result_dims = MathTex(r"6\times4", font_size=30).next_to(result, DOWN, buff=0.25)
        times = MathTex(r"\times", font_size=35).move_to([-0.35, 0, 0])
        arrow = Arrow(wo.get_right(), result.get_left(), buff=0.2, color=WHITE)
        toy = Text("Toy dimensions and untrained weights; this illustrates the operation.", font_size=21).move_to([0, -2.3, 0])
        objects = [head_formula, joined, joined_label, joined_dims, wo, wo_label, wo_dims,
                   result, result_label, result_dims, times, arrow, toy]
        self.add_fixed_in_frame_mobjects(*objects)
        self.remove(*objects)
        self.play(FadeIn(head_formula), run_time=0.7)
        self.play(FadeIn(joined, joined_label, joined_dims), run_time=1)
        self.play(FadeIn(times, wo, wo_label, wo_dims), run_time=0.8)
        self.play(GrowArrow(arrow), FadeIn(result, result_label, result_dims, toy), run_time=1)
        self.wait(4)
