# Write for the ear and the diagram

Use an original voice and phrasing. Do not copy a transcript, imitate a person’s voice, or paste a stock opening into every lesson. The aim is to make the reasoning possible to follow as it happens.

## Write one inference at a time

1. **Identify the viewer’s job.** Write the first question so a person can take a position before hearing the answer. “There are five places to land. Is each equally likely?” gives them a guess to test.
2. **Point to a particular thing.** Name the dot, width, path or digit while it is actually visible. Use a direction, a label or a shape as well as color. A bare “this” becomes ambiguous immediately after a cut.
3. **Choose whose thought it is.** Address the viewer directly for a prediction. Voice an honest doubt when a tempting approach breaks. Use “we” to make a deduction together. Keep the vocabulary ordinary until a technical term saves work.
4. **Let the last line earn the next one.** Give the viewer the reason for attempting a construction. Follow a longer chain of reasoning with a short consequence. Delete filler, canned enthusiasm and rhetorical questions that advance nothing.
5. **Leave space at the hard move.** When a learner must compare, predict, read or listen, finish the instruction before that task. Keep the evidence on screen while the voice rests. A short connecting question may run directly into its answer.
6. **Return to the first picture.** Revisit the guess with the mechanism still visible. Change one input or offer a nearby case. Name assumptions that make the result work.

An example edit for a lesson about sound:

> The two notes are steady. So what’s getting louder and softer? Follow the blue arrow around. From there, the red one gains just one turn each second. Watch their sum halfway through that turn.

Hold the two opposite arrows and the zero amplitude together. Then let a full cycle happen in real time, with the tones alone.

## How fast?

The [transcript study](transcript-study.md) examined six widely viewed lessons and seven recent ones. The six historical passages averaged about 190 words per elapsed minute. Five regular English tracks from 2026 averaged about 191. Two automatically captioned lessons were checked separately. Individual passages varied considerably. A dense script can still feel patient when one example stays visible for several minutes.

- [The neural-network lesson](https://www.youtube.com/watch?v=aircAruvnKk&t=184s) goes from roughly 170 to 130 to 212 words per minute over three successive thirty-second windows. Slow down for a new representation. Resume once its parts are familiar.
- [The drawing with rotating arrows](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=40s) leaves several seconds to watch. [The compression lesson](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=1009s) makes room for a bit-count prediction. Only four of 66 question endings in the historical sample had a caption gap of at least two seconds. Use a longer gap for an actual task.
- In [the image-logarithm lesson](https://www.youtube.com/watch?v=ldxFjLJ3rVY&t=32s), directions guide the eye before the abstraction. [Cross-entropy](https://www.youtube.com/watch?v=GlYgs6v2YfU&t=479s) changes one role in a familiar picture. The [ten-point puzzle](https://www.youtube.com/watch?v=j2OwxOGwadU&t=374s) takes a real objection seriously.

Treat the numbers as observations. Time speech with a read-through, then the actual recording. A short standalone clip with pauses, a novice audience, mathematical symbols spoken aloud and silent captions all need different budgets. Rewrite an overfull sentence or extend the shot before speeding up the recording. Keep the speaker’s natural variation.

## A practical edit

In a cue sheet, record the spoken line, its start and stop, the object being followed, a word or phrase the picture must meet, and what the viewer should do during the following gap. Put the key object on screen shortly before the reference. Let the change arrive with the verb. Check the first and last syllables of every cut. A transition that steals the first word of the next thought needs more room.

For a new film, write `script.toml` and let `manim-agent voice` measure the lines, as in the [narrated template](../assets/template) and the [seven-chapter film](../assets/films/ai-native-sdlc). The [short films](../assets/films) use hand-timed JSON cue sheets instead. Bracketed lines describe a sound for captions. An on-screen caption, a subtitle and the voice should complement one another. Keep symbols and short direct labels in the frame and export full narration as a separate SRT when useful. See [sound](sound.md) for recording and mixing, and [review](render-and-review.md) for sampling the actual file.
