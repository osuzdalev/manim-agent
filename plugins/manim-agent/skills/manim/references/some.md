# Summer of Math Exposition · 18 films across six editions

Use these as secondary references after [3Blue1Brown](3blue1brown.md). Start with the first film in each year for a close look at one technique. The next two show other ways to explain an idea through motion. These scenes were chosen for how they use changes of view, scale or representation. The linked results distinguish judges’ choices, personal recommendations and peer rankings.

The visual review covered public storyboards from 20 entries and decoded excerpts from the 18 selections below. Times are viewing cues. These notes concern the sample sequences only. Read [the teaching guide](storytelling.md) for Sanderson’s own stated criteria. These Manim Community Edition suggestions are original adaptations. The creators used different tools.

## 2021 · Show the construction in layers

Freya Holmér, [The Beauty of Bézier Curves, 3:55–4:20](https://www.youtube.com/watch?v=aVwxzDHniEw&t=235s), [SoME1 winner](https://www.3blue1brown.com/blog/some1-results/).

A looping curve gives way to four control points. Three blue points appear along the guides, then two red points between those, then one white point. Each new line of the calculation matches the colors in the drawing. The white curve starts to grow only when we know what draws it.

In CE, drive every level with one `ValueTracker`. Hold the parameter still while introducing the construction, then move it. Keep the final trace brighter and thicker than its guides. For an economics lesson, the same staging could show three contributions arriving one at a time before their sum starts moving.

- **Paralogical** · [That weird light at the bottom of a mug, 7:35](https://www.youtube.com/watch?v=fJWnA4j0_ho&t=455s) · SoME1 winner. A heart of reflected light inside a real cup gives way to a circle and a fan of rays. Two dark rays show the local rule before many faint reflections recover the heart.
- **spacematt** · [Pick’s theorem, 2:47](https://www.youtube.com/watch?v=uh-yRNqLpOg&t=167s) · SoME1 winner. Blue lattice points expand to cover the grid, then the blue is clipped to the polygon. The outline stays in place while the dots change from countable objects to area.

## 2022 · Make a random experiment reversible

Spectral Collective, [Percolation, 5:58–6:28](https://www.youtube.com/watch?v=a-767WnbaCQ&t=358s), [SoME2 winner](https://www.3blue1brown.com/blog/some2/) and [creator notes](https://vilas.us/exposition/).

The numbers between the dots stay put as a probability marker travels down and back up a scale. Edges disappear and return at identifiable thresholds. At [7:56](https://www.youtube.com/watch?v=a-767WnbaCQ&t=476s) the grid gets so fine that clusters read as texture, yet the same scale still tells us what changed.

Draw random thresholds once with a seeded generator. For the sweep, derive the active set from the current parameter and those stored values. Returning to the same setting should recover the same picture. A finite sample illustrates behavior. State any theorem about an infinite system separately.

- **Josh’s Channel** · [How Ray Tracing Works, 5:40](https://www.youtube.com/watch?v=gsZiJeaMO48&t=340s) · SoME2 winner. A yellow ray bounces through a subway station. Numerical color values appear at the surfaces, and a tiny camera grid makes the contribution to a single pixel visible.
- **Mats Vermeeren** · [The shapes of waves of ships and ducks, 8:55](https://www.youtube.com/watch?v=QC3CjBZLHXs&t=535s) · SoME2 honorable mention. A single red wave profile behind a duck expands into a field of vertical arrows. The arrows give way to a rippling surface, revealing the V-shaped wake.

## 2023 · Let the objects become the algebra

Virtually Passed, [The Mathematics of String Art, 3:40–4:06](https://www.youtube.com/watch?v=WGccIFf6MF8&t=220s), [SoME3 winner](https://3blue1brown.substack.com/p/some3-results).

A tiny pixel face pulls apart into a vertical strip of its own black and white squares. Then the same rearrangement happens to all the little pictures in an equation. By the time the column labels arrive, the viewer has seen what a vector contains.

Give each cell a stable index and animate it to its corresponding destination. Do this for one example, pause, then repeat for the full expression. For a statistics lesson, keep one observation marked while the data are sorted and stacked into a histogram.

- **Dr. Trefor Bazett** · [The Math of Bubbles, 1:30](https://www.youtube.com/watch?v=8SABptOYUVk&t=90s) · SoME3 winner. Two yellow rings remain when the surface disappears. A single profile sweeps out the surface again, making the boundary conditions easy to see.
- **Emergent Garden** · [Watching Neural Networks Learn, 16:43](https://www.youtube.com/watch?v=TkwXa7Cvfr8&t=1003s) · SoME3 honorable mention. Three approximations of the same line drawing develop beside a fixed target. Watch which details become recognizable first. Equal scale and alignment make this comparison work.

## 2024 · SoMEπ · Use the camera to reveal a projection

Number Cruncher, [Penrose Tilings from Five Dimensions, 5:55–6:30](https://www.youtube.com/watch?v=jJOTM2UGx70&t=355s), [SoMEπ peer rank 7](https://some.3b1b.co/archive?category=video&page=1&year=2024).

In the lower-dimensional demonstration, a nearly flat pattern turns edge-on and reveals a staircase of colored faces. A contrasting plane shows where the staircase projects. The face colors survive the change of view. The later [five-dimensional construction](https://www.youtube.com/watch?v=jJOTM2UGx70&t=1228s) now has a visual precedent.

In a `ThreeDScene`, keep the model still during the revealing move. Stop at a legible side view, show one correspondence to the plane, then settle into the view that exposes the pattern. Use an explicit projection when exact lengths matter. Perspective alone can distort them.

- **mattbatwings** · [What School Didn’t Tell You About Mazes, 4:22](https://www.youtube.com/watch?v=uctN47p_KVk&t=262s) · [SoMEπ peer rank 2](https://some.3b1b.co/entries/5aa8fa6a-23f5-4bc3-b860-14f61c7866bd). Green vertices and edges sit in the white maze corridors. The walls disappear, then return around the unchanged graph. The viewer sees how to go from the maze to the graph and back.
- **very much tom** · [The 4D Julia Set, 36:22](https://www.youtube.com/watch?v=j_kXYzMYlo0&t=2182s) · [SoMEπ peer rank 9](https://some.3b1b.co/entries/4a91ab30-6aac-47d4-ae4c-3a5e30486601). A silhouette against black shows the whole form before a close view reveals the dense branches along its ridges. Show the outline before asking the viewer to read texture.

## 2025 · SoME4 · Distinguish the moving edge from its history

Dennis Sweeney, [A Sphere is a Loop of Loops, 24:28–25:10](https://www.youtube.com/watch?v=CxGtAuJdjYI&t=1468s), [SoME4 peer rank 1](https://some.3b1b.co/archive?category=video&page=1&year=2025) and [creator notes](https://sweeneyde.github.io/).

A thin yellow loop bounds a deep blue checkered sheet. The sheet shrinks to a sliver and grows again around a gray sphere. A small base point remains visible. Even when the sheet folds back on itself, the bright line tells the eye where the action is.

Evaluate the leading curve and the swept surface from the same parameterization. Keep the edge bright, the past surface quieter, and a distinct landmark in view. Test a side angle for occlusion. In mechanics this works for the region swept by a rotating arm.

- **Sohil Rathi** · [The Hidden Law of Crossing Paths, 10:46](https://www.youtube.com/watch?v=aqAKyONslvw&t=646s) · [Sanderson’s SoME4 personal favorites](https://3blue1brown.substack.com/p/some4-prizes). A lattice stays visible while the numbers in a matrix turn into tiny pictures of the corresponding endpoints. The diagram gives each number a meaning.
- **Mr Happy Face** · [Relativity in Desmos, 3:02](https://www.youtube.com/watch?v=ccoBbOTf31k&t=182s) · [SoME4 teaching prize](https://3blue1brown.substack.com/p/some4-prizes). An endpoint travels along a red hyperbola while a grid tilts. The fixed curve lets the eye test what the transformation preserves.

## 2026 · SoME5 · Show where a single output value came from

Matige KunstIntelligentie, [The Maths Hidden in Your Yoghurt Lid, 1:32–1:56](https://www.youtube.com/watch?v=XNDUXQO7XeQ&t=92s), [SoME5 peer rank 1](https://some.3b1b.co/entries/4ca0dc31-e837-459a-9ff3-cac8c461babd). The archive uses “Hiding” in the title.

A numerical image moves aside for a small filter and empty output grid. A yellow window travels over the input while a second outline marks the output cell being filled. The numbers then disappear, leaving an image the viewer can interpret.

In CE, calculate one neighborhood slowly. Move the two highlights together, accelerate through repeats, then switch to an `ImageMobject` for the dense result. Keep the numerical range fixed across comparisons. If a real texture motivates the lesson, close by explaining which feature the model accounts for and which causes remain unknown.

- **All Things Physics** · [How to hear light!, 3:33](https://www.youtube.com/watch?v=tthvO8ecPks&t=213s) · [SoME5 peer rank 2](https://some.3b1b.co/entries/d631004d-c0f4-4690-a503-7e8cec61a96e). The electric and magnetic fields appear in perpendicular planes. Turning the view edge-on projects one plane onto a line while the other field reads as a familiar sine wave.
- **diplomatic fish** · [Why You Can’t Untangle Your Knot, Mathematically, 16:40](https://www.youtube.com/watch?v=hfUyR9aDap0&t=1000s) · [SoME5 peer rank 3](https://some.3b1b.co/entries/02a71323-d96f-424c-a363-bfde5ae7c386). A single crossing fills the frame. Two ways to reconnect the strands reappear as branches under the complete knot. The yellow marker shows exactly where the choice was made.

## A quick test for a new scene

Pause just before the reveal. Can the viewer point to the object that will change, predict its motion and name what stays fixed? Resume and check whether the picture answers that prediction before a caption does. When it cannot, simplify the example or separate the camera move from the mathematical change.
