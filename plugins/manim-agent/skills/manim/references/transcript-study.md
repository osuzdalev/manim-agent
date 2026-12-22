# How 3Blue1Brown speaks, measured

Study notes from 20 and 22 December 2026. For the day-to-day script and edit, use [narration](narration.md). The first part measures the sound itself across 24 lessons and gives the rules the tools follow. The second part is the earlier reading of captions, kept for its scene-level examples and corrected where the sound disagreed.

## What the sound says

Sample: 12 of the 16 chapters of Essence of linear algebra, 3 on neural networks, 4 on calculus, and 5 of the most viewed single lessons (Fourier series, Fourier transform, Bayes, Bitcoin, Wordle). 61,265 words in 349 minutes, without sign-offs, interviews and promotions. Pauses were measured in the audio of 21 of them (319 minutes, 2,293 sentence endings).

| Measure | Result | Spread or uncertainty |
| --- | --- | --- |
| Words per elapsed minute | 177 overall. Linear algebra 156–188, Wordle 210 | Middle 80% of 336 single minutes: 153–200 |
| Words per minute of actual speech | 227 | Films 214–251. 216–236 depending on what counts as silence |
| Silence (gaps of 0.25 s or more) | 22% of the lesson | Films 16–29%, highest in linear algebra. 18–25% by threshold |
| Sentence length | median 22 words | Middle 80%: 10–41. One in fifteen passes 45 |
| Pause at a comma | median 0.28 s | A third have none |
| Pause after a statement | median 0.87 s | Middle 80%: 0.49–2.03 s |
| Pause after a question | median 0.85 s | 0.44–2.11 s. No detectable difference from a statement |
| Pause before a sentence that names or defines a term | median 1.09 s | About 0.2 s longer than usual (95% interval 0.1–0.4). 30% reach 1.5 s, against 18% |
| Pause of 2 s or more | one every 80 s | One of 3 s every 4 minutes, one of 4 s every 9 minutes |
| Questions | one every 2.4 minutes | 0 to 19 in a film, spread evenly from start to end |
| First concrete example | median 43 s into the lesson | Middle half: 21–69 s |
| First term given a meaning | median 79 s | Middle half: 38–178 s |

**Order.** In 17 of the 24 lessons the first example comes before the first definition, in 2 they arrive together. The five exceptions are chapters that recap a known term first. The usual path inside a topic is: a case with real numbers, what stays the same in it, a second case that differs in one way, the name, the general rule, then the formula. The formula is presented as a record of what was just seen. The determinant follows this exactly: a 3 by 2 rectangle at 0:47, a shear that keeps area at 1:18, any shape at all, the name at 2:29, and the formula only at 7:38, after orientation and three dimensions.

**What happens at a question.** The voice does not stop. It speeds up a little (239 against 228 words a minute, 95% interval of the difference 3–22) and usually answers within a second. 38 of 143 answers open with *Well*. One question in four is followed by a second, sharper one. He asks what the viewer is already wondering, then takes the answer up at once. A real silence follows only when there is a task: predict where a vector lands, find why in one sentence, describe a rotation in someone else's coordinates. Those last 3 to 6 seconds.

**What happens at an affirmation.** The long pauses sit here. Most silences above 3 seconds follow a statement, while the picture carries out what was just said or a result stays on screen. The next sentence often restates it in other words or draws the consequence.

**Recurring moves**, with a typical place: a recap of the one thing needed (first 90 seconds of most chapters), a promise of what will feel obvious later, a prediction before a transformation, the tempting wrong answer spoken aloud, an admission that what was said so far was simplified (determinant, 3:42), a short emotional aside after a hard step, a summary that repeats the picture and not the algebra, one puzzle to take away, and one sentence about the next chapter.

**Music.** Linear algebra and calculus have piano at the opening and the end and nothing under the explanation: their pauses are about 45 dB or more below speech. The neural network and single lessons keep music under the voice, 27–34 dB below speech between 250 and 4,000 Hz. In *Secrets of the Fibonacci Tiles* the keyboard sits far below the voice in its brightness (its energy centres near 400 Hz, with notes from about 195 to 590 Hz and 40 dB less above 4 kHz) and rises to within 1–3 dB of the voice when the narrator rests, with about one new note a second.

## The rules

1. **Example before definition.** Show a case with numbers inside the first 45 seconds. Name the term once the viewer has seen the thing, usually after a minute.
2. **Name, then leave air.** Put `pause = "name"` (1.1 s) before the line that gives a term its name.
3. **Do not stop at every question.** Let most questions run into their answer with an ordinary breath. Use `pause = "think"` (4 s) only when the viewer can really work something out from the picture, about once every several minutes.
4. **Pause after results, not only after questions.** Use `pause = "turn"` (2 s) after a statement whose consequence the picture then shows. Aim for one such rest in every minute or two.
5. **One question every two to three minutes,** at a point where the viewer would ask it. If the first is broad, follow it with a sharper one.
6. **Vary sentence length** around 20 words, with short ones after long ones. A sentence above 45 words needs splitting, except in a faithful film.
7. **State it, show it, say it again differently.** The second wording draws the consequence.
8. **Put the formula last,** and connect every symbol to something already on screen.
9. **Voice the wrong answer** with its real appeal before showing why it fails.
10. **Close with the picture,** one thing to try, and nothing new.

**Our narrator is not him.** The default `bass` voice at speed 0.96 speaks at about 187 words a minute between pauses (837 words of the seven-chapter film), 18% slower than Sanderson, and 137 in lines full of long terms. Do not speed it up to match. Keep his share of silence, about a fifth, and expect 115 to 145 words per elapsed minute. `manim-agent voice` prints both rates and says when a film is dense or breathless.

**Method.** Words and their times come from the creator's [caption archive](https://github.com/3b1b/captions). Its alignment stretches words over silence, so pauses were read from the audio: mono, 250–4,000 Hz, 30 ms windows, silent when 20 dB below the film's 75th percentile level, for at least 0.15 s. A second and third run at 15 and 25 dB gave the ranges above. A sentence ending takes the longest silence between its last word and the next first word. Audio and captions agree on sentence starts within 0.3 s in 82% of cases. Intervals are bootstrap resamples of pauses, which treats them as independent and is therefore a little optimistic. Loud music can hide a pause in the single lessons. First examples and definitions were read and timed by hand by one reader, so another reader would move some of them. Three linear algebra chapters (vectors, three dimensions, eigenvectors) are in the word counts only, because their audio could not be fetched. Recordings and transcripts were deleted after measuring.

**What this corrects.** The earlier notes gave 190 words a minute from six films, one of them the unusually fast Wordle lesson. Across a wider sample it is 177. They counted 4 of 66 questions followed by two seconds of caption gap. The audio shows 15 of 143, the same share as after statements (227 of 2,150). Caption gaps put ordinary pauses near 0.7 s, and the audio near 0.87 s.

## Six widely watched lessons, from captions
Video links jump to the relevant passage. The second link in each row opens the archived English timing data. Times are approximate video times. WPM includes the gaps inside each teaching excerpt. The range is the 10th to 90th percentile across complete 30-second windows within that excerpt.

| Film and timed source | Teaching excerpt | Words | WPM | Local range | Route into the idea |
|---|---|---:|---:|---:|---|
| [Neural networks](https://www.youtube.com/watch?v=aircAruvnKk&t=4s) · [timings](https://github.com/3b1b/captions/blob/main/2017/neural-networks/english/word_timings.json) | 0:04–16:26 | 2,957 | 181 | 164–204 | At 0:04, recognize a handwritten digit. At 0:49, write a program to do it. At 2:52, a neuron in this model holds one number. At 3:25, that number gets a name, activation. |
| [Fourier series](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=5s) · [timings](https://github.com/3b1b/captions/blob/main/2019/fourier-series/english/word_timings.json) | 0:05–23:41 | 4,285 | 182 | 154–211 | He names the series at 0:10, explains the rotating arrows at 0:11 and proposes controlling the drawing at 0:21. The familiar description as a sum of waves comes at 1:53. |
| [Putnam geometry](https://www.youtube.com/watch?v=OkmNXy7er84&t=81s) · [timings](https://github.com/3b1b/captions/blob/main/2017/hardest-problem/english/word_timings.json) | 0:04–9:34 | 1,788 | 188 | 158–205 | The exam is introduced at 0:04. The sphere problem arrives at 1:22. At 1:51 he reduces the dimension, restates the same probability question at 2:04 and fixes two points at 2:26. The method is the lesson. |
| [Vectors](https://www.youtube.com/watch?v=fNk_zzaMoSs&t=30s) · [timings](https://github.com/3b1b/captions/blob/main/2016/vectors/english/word_timings.json) | 0:11–9:27 | 1,739 | 188 | 169–212 | An arrow at 0:30, a list at 0:51 and a house described by two numbers at 0:56. At 4:54 he demonstrates addition. At 5:19 he asks why this rule makes sense and recasts arrows as steps. |
| [Calculus](https://www.youtube.com/watch?v=WUvTyaaNkzM&t=87s) · [timings](https://github.com/3b1b/captions/blob/main/2017/essence-of-calculus/english/word_timings.json) | 0:15–16:10 | 2,793 | 175 | 158–194 | At 1:27 he raises the area of a circle, then questions the familiar formula. At 3:09 the ring needs a thickness. It becomes *dr* at 3:21. A moving area gets the name *integral* at 10:35. |
| [Wordle](https://www.youtube.com/watch?v=v68zYyaEmEA&t=490s) · [timings](https://github.com/3b1b/captions/blob/main/2022/wordle/english/word_timings.json) | 0:00–29:54 | 6,273 | 210 | 190–234 | The algorithmic goal appears around 0:14, the rules at 0:55, one bit as halving possibilities at 8:18 and expected information as a score at 10:43. Two actual guesses are then compared. |

## Where the tempo changes

Across **19,835 words in 104.5 minutes**, elapsed density was about **190 WPM**. The median of 205 half-minute windows was also 190 WPM, with the central 80% spanning 162–216. The wider sample above is slower. Local variation tells an editor more than the overall average.

- [Neural networks, 3:04–4:34](https://www.youtube.com/watch?v=aircAruvnKk&t=184s) moves through **170 → 130 → 212 WPM** in successive half-minutes. A 4.64-second gap follows the first layer at 3:42, before the jump to the output layer.
- [Fourier series, 0:35–1:05](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=35s) drops to **134 WPM**. A request to examine the drawing at full size precedes a 5.48-second gap at 0:45. Much later, the claim about a closer approximation is followed by 13.36 seconds without timed words at [22:01](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=1320s).
- [Putnam, 2:10](https://www.youtube.com/watch?v=OkmNXy7er84&t=124s) leaves 4.06 seconds after the circle question. At [4:21](https://www.youtube.com/watch?v=OkmNXy7er84&t=255s), the result gets 5.18 seconds before the return to three dimensions. In [calculus, 10:23](https://www.youtube.com/watch?v=WUvTyaaNkzM&t=618s), a 3.80-second gap falls **before** the question, after permission to move one endpoint.

**Method for the six lessons.** The source was the creator’s [historical captions archive at revision 9aef876](https://github.com/3b1b/captions/tree/9aef876b0ed62ce4f099c0a2f0e7a52e8d1058c9), which the [repository notes](https://github.com/3b1b/captions) describe as deprecated. The sample includes the opening through the main teaching conclusion or exercise. It excludes sign-offs, acknowledgements, promotions and a postscript interview. Counts use whitespace-separated words after rejoining word fragments. Rates use the unrounded first start and last end. Windows start at the first timed word and count word starts. Gaps run from one word’s end to the next start. Captions include transcription errors and some stretched alignments. Gaps estimate time without captioned speech. They do not measure silence. The six films are a selected sample and the suggested edits are interpretations.

## Seven recent lessons
The five regular English caption tracks cover **30,309 words in 2 h 38 min 19 s**, about **191 words per minute** including pauses. The middle 80% of 155 complete one-minute windows fell between **177 and 206**. The first minute ranged from 187 to 201. The speaker can move briskly while the viewer follows one object for minutes. For an original lesson, let the picture stay in place through a question, a prediction and its test. Time the final edit to the actual voice. Silent text needs its own reading time.

| Lesson in publication order, newest first | Lesson words | Overall WPM | First minute | Middle 80% of minutes |
|---|---:|---:|---:|---:|
| [Ten points and disks](https://www.youtube.com/watch?v=j2OwxOGwadU), Dec 16 | 3,053 | 194 | 192 | 186–205 |
| [Compression 3](https://www.youtube.com/watch?v=qbsb9DpdZ6s), Nov 17 | 6,921 | 190 | 187 | 176–204 |
| [Cross-entropy](https://www.youtube.com/watch?v=GlYgs6v2YfU), Jul 16 | 6,352 | 197 | 201 | 185–208 |
| [Entropy](https://www.youtube.com/watch?v=l6DKRf-fAAM), Jun 7 | 5,613 | 185 | 187 | 175–199 |
| [Image logarithms](https://www.youtube.com/watch?v=ldxFjLJ3rVY), Mar 22 | 8,370 | 192 | 193 | 178–206 |

## Where the explanation turns

- **Give the objection to the viewer.** After a 13-second personal introduction, [ten points appear](https://www.youtube.com/watch?v=j2OwxOGwadU&t=13s). The universal question follows at 0:27, then two easy extremes and a plausible failed counterexample. At [6:14](https://www.youtube.com/watch?v=j2OwxOGwadU&t=374s) the average is 9.07. The speaker voices a serious objection about correlated events before naming linearity at 6:46. At [13:42](https://www.youtube.com/watch?v=j2OwxOGwadU&t=822s) the same number rules out a maximum of nine.
- **Let a first result raise the harder question.** [Compression 3](https://www.youtube.com/watch?v=qbsb9DpdZ6s) opens on a sub-bit compression claim. A prize gives it stakes at 0:09. The viewer becomes a contestant at 1:25. [Nested intervals](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=470s) encode a word by 10:08. Only at [26:09](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=1569s) does the term arithmetic coding arrive. The algorithm is clear before the philosophical question returns at 27:26.
- **Change one role in a familiar picture.** [Cross-entropy](https://www.youtube.com/watch?v=GlYgs6v2YfU&t=10s) starts with sorting documents. By 0:50 the viewer can try a two-file test. The name comes at 1:54. The [formal definition at 7:59](https://www.youtube.com/watch?v=GlYgs6v2YfU&t=479s) follows a swap of bar widths while code lengths stay fixed. A two-outcome check begins at 8:26.
- **Narrow the promise.** [Entropy](https://www.youtube.com/watch?v=l6DKRf-fAAM) asks about a limit within 11 seconds, compares two code lengths, then repeats the question at 0:32. A sweeping claim at 0:59 is qualified at 1:04. A [four-command robot](https://www.youtube.com/watch?v=l6DKRf-fAAM&t=153s) supplies the example. The weighted average at [25:16](https://www.youtube.com/watch?v=l6DKRf-fAAM&t=1516s) becomes rectangle area before the conditions are restated. That minute carries 161 words, down from 206 at 6:00.
- **Use directions as narration.** [Image logarithms](https://www.youtube.com/watch?v=ldxFjLJ3rVY&t=32s) guides the eye around a gallery loop before identifying the artwork at 0:58. The logarithm is teased at 4:40. [Circles straighten into lines](https://www.youtube.com/watch?v=ldxFjLJ3rVY&t=1563s) at 26:03. At [38:06](https://www.youtube.com/watch?v=ldxFjLJ3rVY&t=2286s) a four-step replay applies the method to the opening image. The minute at 30:00 slows to 158 words while matching a rectangle to an annulus.

Two automatic English tracks provide useful counterexamples. [Hairy ball](https://www.youtube.com/watch?v=BHdbsHFs2P0&t=8s) names the theorem within 11 seconds, tries a concrete combing at 0:24 and states the continuous-field version at [5:18](https://www.youtube.com/watch?v=BHdbsHFs2P0&t=318s). [The IMO lesson](https://www.youtube.com/watch?v=Nbwv5wHQoj0&t=251s) builds stakes for four minutes, then replaces a 2,025 × 2,025 grid with a 10 × 10 example in under ten seconds. Approximate rates were 193 and 199 WPM respectively. Timing a name and timing its precise meaning are separate decisions.

## Wording and space to think

Across the five regular tracks the pronoun *you* occurs 616 times, *I* 261 and *we* 223, counting contractions. Their jobs differ. Ask the viewer to predict a change, admit a personal doubt, then make the inference together. In [the disks proof](https://www.youtube.com/watch?v=j2OwxOGwadU&t=797s), a direct challenge about what the probabilities buy leads straight back to the original question.

Only 15 between-caption gaps reached two seconds, nine of them in Compression 3. That measure misses pauses inside captions. A [bit-count question](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=1009s) leaves 5.35 seconds between cues with median audio about 14 dB below neighboring speech. A [return to the sender and receiver](https://www.youtube.com/watch?v=qbsb9DpdZ6s&t=664s) leaves 3.8 seconds of low audio. By contrast, the [disks invitation to pause](https://www.youtube.com/watch?v=j2OwxOGwadU&t=96s) leaves 1.10 seconds before narration resumes. Decide whether the audience should think during playback or pause independently.

## Method for the recent lessons

Inspected 20 December 2026. The [creator’s caption archive](https://github.com/3b1b/captions) ends in 2024. The study used the linked videos’ timed YouTube JSON3 English tracks, fetched with yt-dlp 2026.10.26, and measured the audio separately. Regular tracks can also contain transcription errors. The counts excluded bracketed credits and used alphanumeric word groups, keeping contractions, hyphenated words and decimals together. Words were distributed uniformly within cues, with a single missing duration counted at cue onset. Automatic tracks use available word offsets. Formula readings and boundary words are approximate. Pronoun counts use complete cues starting inside each interval. Rates include quiet time. Percentiles use disjoint 60-second windows restarted at each interval, dropping partial minutes only for those percentiles.

Included lesson intervals in seconds, omitting promotions and end material, were disks 0–943, compression 3 0–2188, cross-entropy 0–1823 and 1895–2008, entropy 0–1816, image logs 0–1946 and 1994–2664, hairy ball 0–1559 and 1664–1754, IMO 0–1427 and 1478–3088. Audio measures use mono 16 kHz, 50 ms RMS windows. The local gap comparison trims 0.1 seconds at either end and uses the surrounding three seconds on each side. Low audio means at least 15 dB below that track’s median. Music and caption editing prevent exact speech-pause counts.

The same zero-to-one comparison can sound exploratory or conclusive depending on what the image has already established. The [viewing guide](3blue1brown.md) covers the recent films and additional clips. Separate the reasoning the author described in public from editorial inferences about his delivery.
