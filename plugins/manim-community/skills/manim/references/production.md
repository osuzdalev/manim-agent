# Production architecture

How strong CE video projects are structured. Distilled (no code copied) from Summer of Math Exposition era codebases with public source:

- Polylog: [np-completeness](https://github.com/polylog-cs/np-completeness) (MIT, best engineered), [longest-path-video](https://github.com/polylog-cs/longest-path-video)
- Tomáš Sláma: [videos/18-lopt](https://github.com/xiaoxiae/videos), SoME3 honourable mention (GPL-3.0)
- Vilas Winstein: [phase-transitions](https://github.com/vilasopher/phase-transitions) (modern CE; the author's *Percolation* won SoME2)
- Mats Vermeeren: [SoME2-Wakes](https://github.com/mvermeeren/SoME2-Wakes), SoME2 honourable mention

Repos without a license are all rights reserved: read them for ideas, never paste from them. Few SoME winners published CE source; many used ManimGL, Blender, or Motion Canvas.

Use this reference for multi-scene videos and series. A single short animation needs none of it.

## Model, view, scene

1. **Model.** Keep the mathematics in plain Python classes (a circuit, a graph, a lattice, a solver result). Test them with pytest and no Manim at all.
2. **View.** Use `VGroup`/`VMobject` subclasses that only render the model and keep semantic handles (`self.nodes[k]`, `self.label`), never glyph indices.
3. **Narrative.** Views expose methods that **return animations** (`animate_evaluation()`, `bfs_animation(start)`, `arrive_from(direction)`), so `construct()` reads like the script: `self.play(circuit.animate_evaluation())`.
4. **Drive geometry from solvers.** Use real solver output (scipy, networkx, an LP solver) rather than hand-placed coordinates, so pictures and claims cannot drift apart. Use boolean shapes (`Intersection`, `Difference`) for regions such as feasible sets.
5. **Smoke tests.** A headless test can construct and play a scene with `config.dry_run = True` (or `--format none`). This catches layout and attribute bugs without encoding video.

## Timelines as data

- **Event timing.** Compute start times from the model (signal arrival, BFS depth, simulation time) and express each event as `Succession(Wait(t0), anim)` or `AnimationGroup(Wait(t0), anim, lag_ratio=1)`. Play them all in one group, so the schedule is data rather than a chain of `self.play` calls.
- **Sound on the same clock.** `self.add_sound(path, time_offset=t0, gain=…)` schedules audio relative to the current scene time. For absolute times, schedule the full track before the first play. Share the event clock with the animation. Leave speech clear, use silence freely, and follow [sound design](sound.md) for restrained harmonic cues.
- **Narration-led editing.** Some creators record voice per line and cut in an editor. Their scenes then contain almost no `wait()`, and timing lives in the edit. Choose one source of truth for timing: the voiceover library, the edit, or the scene.

## Semantic colour, defined once

Keep the plugin's palette rule (black background, built-in colours). Map each *quantity* to one built-in colour in a single module, and use it everywhere, including inside TeX. Verified on 0.22.1: colour macros in a `TexTemplate` preamble render in colour and stay matchable as `{{ }}` parts.

```python
ROLES = {"cT": ("T", BLUE), "cE": ("E", RED)}  # macro -> (symbol, colour)

def semantic_template(roles=ROLES):
    t = TexTemplate()
    t.add_to_preamble(r"\usepackage{xcolor}")
    for name, (sym, col) in roles.items():
        t.add_to_preamble(rf"\newcommand{{\{name}}}{{{{\color[HTML]{{{col.to_hex()[1:]}}}{sym}}}}}")
    return t

eq = MathTex(r"F = {{\cE}} - {{\cT}} S", tex_template=semantic_template())
```

Set defaults once (`Text.set_default(font=…)`, `MathTex.set_default(tex_template=…)`) in a shared module that scenes import. Do not redefine built-in names like `RED` after `from manim import *`, because the result then depends on import order.

## Equation morph discipline

- Segment with `{{ }}` or separate arguments and use `TransformMatchingTex`, with `key_map` for renamed parts. See [math-and-text.md](math-and-text.md) for the 0.20+ isolation change.
- For repeated expressions, give the terms explicit keys and pass each as a separate TeX argument. Use `index_labels(eq[0])` only for local debugging. Remove any index overlay before delivery.
- Avoid long chains of hard-coded slice indices with `ReplacementTransform`. They break whenever a TeX string changes.

## Iteration and quality gates

- `next_section("name", skip_animations=True)` fast-forwards finished parts. Remove the skips before the final render.
- Branch on `config.quality`, `config.pixel_height`, or `config.frame_rate` for draft-only behaviour: debug overlays, lower `Surface` resolution (for example 32 vs 96), and fewer particles.
- Decorators or small base classes can standardise endings (for example a fade-out of everything at final quality) and recurring cards such as a chapter outline.
- Render `Transparent*` scene variants with `-t --format mov` for compositing in an editor.
- Pin `manim` in `pyproject.toml`, keep one `manim.cfg` per video folder, keep shared code in a package, and keep the script next to the scenes.

## Performance at scale

- **Grids and simulations.** Use an `ImageMobject` backed by a NumPy RGBA array, with `set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])`, and mutate `pixel_array` in a `dt` updater. Verified: it updates every frame on Cairo, and replaces thousands of `Square`s. Use palette colours for the pixel values (`BLUE.to_int_rgb()`).
- Pause expensive updaters with `suspend_updating()` / `resume_updating()`. CE has no `freeze`.
- `always_redraw` on high-resolution surfaces is slow. Precompute physics with scipy in physical units, and rebuild only what changes.
- Set `config.disable_caching = True` only when updaters depend on random state that caching would replay incorrectly. Seed generators explicitly (`--seed`, or `np.random.default_rng(seed)`).

## Layering and attention

- Use a deliberate `z_index` scale (background 0, content 1, highlights 2, overlays 3).
- To dim: a full-frame black `Rectangle` at about 0.7–0.8 opacity under the focused objects, or `others.animate.set_opacity(0.25)`.
- To emphasise: `SurroundingRectangle`, `BackgroundRectangle` behind text over busy regions, and `Indicate` / `Circumscribe` / `Flash` used sparingly.
- Camera as a director: `frame.save_state()`, then `frame.animate.move_to(Group(a, b)).set(width=w)`, then `Restore(frame)`. Size elements relative to `frame.width`, and lay out a slide-like canvas the camera pans across. See [cinematography.md](cinematography.md).

## Breaks when porting these repos to 0.22

`Code(code=…, insert_line_no=…, style=…, font=…)` and `.background_mobject` become `Code(code_string=…, add_line_numbers=…, formatter_style=…, paragraph_config={"font": …})`, `.code_lines`, and `.background`. Other changes:

- `MarkupText(size=…)` becomes `font_size=`.
- `self.renderer.camera.light_source` becomes `self.camera.light_source`.
- `ConvertToOpenGL` metaclass mixins are unnecessary on Cairo.

See [porting.md](porting.md).
