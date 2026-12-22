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

## How fast, and where to stop

The [measured study](transcript-study.md) covers 24 lessons. Sanderson speaks at about 227 words a minute and is silent for a fifth of the time, which makes 177 words per elapsed minute. Our deeper narrator speaks at about 187, so a film lands near 115 to 145. Leave the voice at its own speed and give it the silence.

| In `script.toml` | Seconds | Use it |
| --- | ---: | --- |
| `pause = "run"` | 0.45 | The line finishes the thought before it |
| nothing, or `"breath"` | 0.85 | Between sentences. Also after a question that is answered at once |
| `pause = "name"` | 1.1 | Before a new term gets its name |
| `pause = "turn"` | 2 | Before a new part, or while a result is shown |
| `pause = "think"` | 4 | After a question or task the viewer can really attempt |

A number of seconds works too. The pause comes before the line it is written on, so the silence after a question belongs to the next line. The first line of a chapter waits 0.6 seconds.

- **Most questions run on.** He pauses no longer after a question than after a statement. Reserve `think` for a prediction the picture makes possible, such as a [bit-count estimate](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=1009s).
- **Long silences follow statements.** Say what will happen, then let the picture do it. [The drawing with rotating arrows](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=40s) leaves several seconds to watch.
- **Slow down for a new representation.** [The neural-network lesson](https://www.youtube.com/watch?v=aircAruvnKk&t=184s) goes from roughly 170 to 130 to 212 words a minute over three half-minutes.
- In [the image-logarithm lesson](https://www.youtube.com/watch?v=ldxFjLJ3rVY&t=32s), directions guide the eye before the abstraction. [Cross-entropy](https://www.youtube.com/watch?v=GlYgs6v2YfU&t=479s) changes one role in a familiar picture. The [ten-point puzzle](https://www.youtube.com/watch?v=j2OwxOGwadU&t=374s) takes a real objection seriously.

The voice layer aims for his share of silence, 22% between the first and the last word of a scene, by stretching or tightening the named pauses a little. Pauses in seconds and `think` stay as written. Set `silence` under `[voice]` to change it. It hands on the time of every word and every pause.

`manim-agent voice` prints the pace of the whole film and names lines that are too long, or that set a task without time for it. Rewrite an overfull sentence or extend the shot before speeding up the recording.

## A practical edit

In a cue sheet, record the spoken line, its start and stop, the object being followed, a word or phrase the picture must meet, and what the viewer should do during the following gap. Put the key object on screen shortly before the reference. Let the change arrive with the verb. Check the first and last syllables of every cut. A transition that steals the first word of the next thought needs more room.

For a new film, write `script.toml` and let `manim-agent voice` measure the lines, as in the [narrated template](../assets/template) and the [seven-chapter film](../assets/films/ai-native-sdlc). The [short films](../assets/films) use hand-timed JSON cue sheets instead. Bracketed lines describe a sound for captions. An on-screen caption, a subtitle and the voice should complement one another. Keep symbols and short direct labels in the frame and export full narration as a separate SRT when useful. See [sound](sound.md) for recording and mixing, and [review](render-and-review.md) for sampling the actual file.
