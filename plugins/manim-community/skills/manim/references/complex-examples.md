# Lessons from larger examples

Use this reference for substantial simulations and multi-stage explanations. The earlier [manim_skill repository](https://github.com/adithya-s-k/manim_skill) includes CE Lorenz trajectories and a multi-scene attention module, as well as a much larger ManimGL collection. These are useful design references, not a tested CE 0.22 library to import wholesale. Reading their source does not establish that all examples render correctly or explain their mathematics faithfully.

## ODEs and chaotic systems

The CE `examples/lorenz_attractor.py` combines SciPy integration, 3D coordinate conversion, curves, tracing dots, fixed equations, and camera rotation. Separate numerical computation from the frame loop. Check solver success and finite output; set tolerances and sampling explicitly. Use the same integration interval and time samples when comparing nearby initial conditions. Plot all trajectories in one coordinate frame so divergence is not a scaling artifact.

For a physical-time animation, interpolate solver positions using a shared time tracker. Traversing a smoothed curve with `MoveAlongPath` is a geometric reveal and should not be assumed to preserve the ODE's time parameter. A precomputed curve plus `Create` is appropriate when showing shape rather than dynamics. Limit trail length or sample density for performance. Label the initial perturbation and distinguish numerical error from the qualitative demonstration of sensitivity.

## Attention and matrix pipelines

The CE `examples/attention/` module separates reusable embeddings, matrices, and context-flow animations from scenes covering Q/K/V, scores, heads, positional encoding, and token interactions. Reuse this architectural idea: numerical model → named visual components → staged explanation. A compact deterministic toy model is preferable to unseeded decorative numbers when captions make specific claims.

For row-query/column-key self-attention, compute `scores = Q @ K.T / sqrt(d_k)`, optionally mask future keys where column > row, apply stable softmax **per row**, and compute `weights @ V`. Verify matrix dimensions, each unmasked row sum, and masked probabilities. Show a numerical claim derived from the same data that drives the diagram. A scalar softmax is 1; it does not demonstrate a distribution over several keys.

The earlier helper's `softmax` subtracts a global maximum and divides by a global sum with no axis. Its use on a 2D attention matrix therefore normalizes the entire matrix rather than each query row. Do not carry that implementation into an explanatory scene. Its attention-matrix caption also describes a particular token relationship while the matrix is generated randomly; derive the caption from data or explicitly choose illustrative values.

Keep query/key axes and mask orientation explicit. Animate a selected row before showing every head; use fixed-in-frame labels when a camera reveals stacked heads. Avoid independent glyph slices for words: construct labeled token objects directly. Use `DecimalMatrix`, `Matrix`, or reusable vector components with semantic references and valid TeX delimiters.

## Linear algebra and continuous transforms

The GL eigenvector example contrasts a transformed standard basis with an eigenbasis. In CE, use a `NumberPlane`, vectors placed with `c2p`, and public matrix transforms. Verify eigenpairs numerically (`A @ v ≈ λ*v`), and keep the basis matrix and coordinate convention explicit. Do not copy numeric claims from comments without checking them: the earlier example's matrix `[[1,2],[3,1]]` has eigenvalues `1 ± sqrt(6)`, despite comments naming different values.

The GL Laplace-integral example ties a parameter tracker to the graph, area, and formula. In CE use `Axes.plot`, `get_area`, and parameter-derived updates. State the convergence domain (`s > 0` for the real exponential example). If the visible graph stops at T, its area is `(1-exp(-s*T))/s`; the full integral is `1/s`. Distinguish the truncated plot from the infinite-domain identity.

## 3D quantum and wave illustrations

The GL Bloch-sphere examples combine state vectors, a transparent sphere, mesh, labels, and trajectories. Port the mathematical representation, then choose CE `ThreeDScene`, public camera methods, `Arrow3D`, and fixed-orientation labels as appropriate. A Bloch vector is not the same object as a two-component complex state vector; state the parameterization and normalization. Seed any random illustration. Keep occlusion and transparency readable before adding rotation or long trails.

GL APIs such as `InteractiveScene`, `self.frame`, `frame.reorient`, `SurfaceMesh`, `TracingTail`, `set_backstroke`, and `bind_graph_to_func` do not become CE APIs by changing the import. Map each behavior to CE public APIs and render a small vertical slice before porting the entire sequence. Do not install GL merely to fulfill a CE animation request.

## Validation standard

Test the numerical model independently, render a representative scene, inspect key states, and assess the full explanatory sequence. The earlier repository's documented CE test runner extracts code from rule Markdown; that alone is not evidence that every standalone complex example has passed. Keep the difference between source review, numerical checks, successful rendering, and playback review explicit.

Use `BLACK`, `WHITE`, and standard Manim accent constants throughout, including large or cinematic scenes. Complexity is not a reason to introduce a custom palette.
