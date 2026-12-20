# Camera and cinematography

Shot language for mathematical animation, with the CE 0.22 calls that implement it. Tested scenes: `PushInReveal` and `EasedOrbit` in [assets/examples/camera.py](../assets/examples/camera.py). For the camera APIs and their pitfalls, see [advanced.md](advanced.md).

## Priorities for the edit

1. **Establish, then detail.** Open on the whole object, hold, then push in. Call `frame.save_state()` first and return with the same zoom helper (or `Restore(frame)` for small moves).
2. **Every move has a reason:** reveal something, follow a subject, or change the level of detail. Otherwise the camera stays still. Ornamental drift competes with the mathematics.
3. **Let the viewer follow a single change.** Usually alternate camera moves and content changes. A tracking camera keeps its subject still on screen: lock it with a frame updater (after `self.add(frame)`), or zoom about the subject's point.
4. **Move, then hold.** If the new view needs inspection, start with `self.pause(0.7)` and adjust to the task. This freezes updaters. Use `self.wait(d, frozen_frame=False)` for live motion.
5. **Choose easing by move type:**

   | Move | `rate_func` |
   | --- | --- |
   | Reframe between two rests | `smooth` |
   | Arrive on a subject | `rush_from` or `rate_functions.ease_out_cubic` |
   | Leave a subject | `rush_into` |
   | Tracking, orbit, physical time | `linear` |
   | Large zoom (factor ≳ 4) | exponential helper with `linear` |

   `ease_*` functions are **not** exported by `from manim import *`. Use `rate_functions.ease_out_cubic`.
6. **Zoom exponentially.** Interpolating width linearly makes a zoom-in seem to accelerate (and a zoom-out decelerate). Interpolate the log of the width: width `w0·k^a`, centre `p + (c0 − p)·k^a`, where `p` is the point that stays fixed on screen. `zoom_to(frame, width, about=p)` or `zoom_to(frame, width, center=c)` in the camera example implements both forms.
7. **Scale duration with distance.** About 1–1.5 s for a reframe, 2–3 s for a big zoom or a quarter orbit.
8. **Prefer dimming to pushing in when context matters.** `others.animate.set_opacity(0.25)` keeps the whole picture readable. Push in only when the detail is too small to read.
9. **Keep screen direction consistent.** Keep a quantity on the same side of the screen, keep "forward" running left to right, and never flip 3D theta between shots (the 180-degree rule).
10. **Match or transform cuts.** End one scene on the object the next one opens with (same position, size, and colour), or bridge them with `ReplacementTransform`. Keep camera state stable across `next_section` boundaries.
11. **Allow reading time.** For new silent prose, use roughly 15 characters per second as a first check. Allow additional time for unfamiliar notation and visual search. Review in the intended language and size. Follow the [narration guide](narration.md) for spoken pacing.
12. **Keep 3D comfortable.** Use slow ambient rates (0.05–0.15 rad/s), keep each orbit under about 90°, and start with phi between 45° and 80°. A deliberate top or side view is useful for a projection or a proof, as in [StraightLines](../assets/films/tower.py). Prefer eased tracker orbits or `begin_3dillusion_camera_rotation(rate≈0.5)` to perpetual spins. Large rotation and parallax are known vestibular triggers.
13. **Keep a safe margin.** Keep text at least the `to_edge` default (about 0.5 units) inside the frame. After a zoom, check that labels still fit the frame.
14. **Give 3D depth cues.** Use shaded surfaces with partial opacity (0.6–0.8). Use `Dot3D`, `Line3D`, or `set_shade_in_3d(True)` for anything that must be hidden behind a surface. Pin screen text with `add_fixed_in_frame_mobjects` and keep axis labels facing the camera with `add_fixed_orientation_mobjects`.
15. **Restore after a detour.** A push-in sequence ends by returning to the establishing view, unless there is a reason to stay close.
16. **Clarity over ornament.** The [SoME1 results](https://www.3blue1brown.com/blog/some1-results) credit clarity, motivation, and visual intuition. Rules 1–15 are adapted from film and motion-design practice ([staging](https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation), [Material easing](https://m3.material.io/styles/motion/easing-and-duration/applying-easing-and-duration), [180-degree rule](https://en.wikipedia.org/wiki/180-degree_rule), [WCAG motion](https://w3c.github.io/wcag/understanding/animation-from-interactions)).

## A push-in that holds up

`PushInReveal` shows a complete pattern:
- Establish the curve and hold.
- Zoom ×40 exponentially about the crest of interest.
- Hold.
- Dim the axes and bring in the hidden term.
- Hold.
- Zoom back to the saved centre.

Along the way, stroke widths are compensated for the zoom and the caption stays pinned to the moving frame by its own updater, because MovingCameraScene has no fixed-in-frame mechanism. Check intermediate frames, not only the last one: an off-screen fixed point sends the camera on a long detour that the final frame does not reveal.
