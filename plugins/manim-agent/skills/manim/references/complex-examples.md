# Larger Manim CE examples

Use this reference for substantial CE simulations and multi-stage explanations. The earlier repository's [Manim CE examples](https://github.com/adithya-s-k/manim_skill/tree/main/skills/manimce-best-practices/examples) include Lorenz trajectories and a multi-scene attention module. They are useful design references, not a tested CE 0.22 library to import wholesale. Reading their source does not establish that all examples render correctly or explain their mathematics faithfully.

## ODEs and chaotic systems

The CE `examples/lorenz_attractor.py` combines SciPy integration, 3D coordinate conversion, curves, tracing dots, fixed equations, and camera rotation. Separate numerical computation from the frame loop. Check solver success and finite output; set tolerances and sampling explicitly. Use the same integration interval and time samples when comparing nearby initial conditions. Plot all trajectories in one coordinate frame so divergence is not a scaling artifact.

For a physical-time animation, interpolate solver positions using a shared time tracker. Traversing a smoothed curve with `MoveAlongPath` is a geometric reveal and should not be assumed to preserve the ODE's time parameter. A precomputed curve plus `Create` is appropriate when showing shape rather than dynamics. Limit trail length or sample density for performance. Label the initial perturbation and distinguish numerical error from the qualitative demonstration of sensitivity.

## Attention and matrix pipelines

The CE `examples/attention/` module separates reusable embeddings, matrices, and context-flow animations from scenes covering Q/K/V, scores, heads, positional encoding, and token interactions. Reuse this architectural idea: numerical model → named visual components → staged explanation. A compact deterministic toy model is preferable to unseeded decorative numbers when captions make specific claims.

For row-query/column-key self-attention, compute `scores = Q @ K.T / sqrt(d_k)`, optionally mask future keys where column > row, apply stable softmax **per row**, and compute `weights @ V`. Verify matrix dimensions, each unmasked row sum, and masked probabilities. Show a numerical claim derived from the same data that drives the diagram. A scalar softmax is 1; it does not demonstrate a distribution over several keys.

The earlier helper's `softmax` subtracts a global maximum and divides by a global sum with no axis. Its use on a 2D attention matrix therefore normalizes the entire matrix rather than each query row. Do not carry that implementation into an explanatory scene. Its attention-matrix caption also describes a particular token relationship while the matrix is generated randomly; derive the caption from data or explicitly choose illustrative values.

Keep query/key axes and mask orientation explicit. Animate a selected row before showing every head; use fixed-in-frame labels when a camera reveals stacked heads. Avoid independent glyph slices for words: construct labeled token objects directly. Use `DecimalMatrix`, `Matrix`, or reusable vector components with semantic references and valid TeX delimiters.

For a causal example, perturb future input tokens and check that earlier outputs remain unchanged; this can expose a reversed mask even when normalization passes. Verify concatenation and output-projection dimensions as well as each head. Derive labels and captions from the actual head count and data. If dot area encodes attention weight, use radius proportional to the square root of that weight. Untrained toy projections illustrate the operation but do not establish linguistic roles for individual heads.

## Validation standard

Test the numerical model independently, render a representative scene, inspect key states, and assess the full explanatory sequence. The earlier repository's documented CE test runner extracts code from rule Markdown; that alone is not evidence that every standalone complex example has passed. Keep the difference between source review, numerical checks, successful rendering, and playback review explicit.

Use the [measured palette](colour.md) throughout, including large or cinematic scenes. The standalone examples use CE’s `BLUE`, `GREEN`, `RED` and `PURE_YELLOW`, which are close to it.
