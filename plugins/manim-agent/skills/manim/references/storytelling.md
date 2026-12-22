# Design a lesson someone can reconstruct

This guide is for the melting-pot mode, where you choose the argument. In a [faithful film](modes.md) the author already has, and only the section on motion and the three review passes apply.

Use this for any explanation, from a fifteen-second visual proof to a narrated chapter. For a small edit, make the decisions mentally. For a longer piece, sketch the central question and a timed sequence, then build it. Do not make the user fill in a form.

## Start with the learner

Write one sentence naming the audience, one thing they already know, and what they should be able to predict or explain afterwards. A beginner may need to see what the symbols refer to. An expert may only need the unexpected step. Preserve the user’s language.

Grant Sanderson’s [SoME criteria](https://www.3blue1brown.com/blog/some1/) and [results discussion](https://www.youtube.com/watch?v=cDofhN-RJqg&t=174s) put motivation and clarity first, alongside novelty and memorability. Apply these as editing questions.

- **Motivation.** Give the viewer something specific to care about early. A concrete surprise, useful task, honest historical difficulty or plausible wrong answer works. At the scale of a single step, let the current picture create the need for the next operation. Why would someone try it?
- **Clarity.** Stay with one or two examples. Vary one thing at a time. Show a boundary case. Keep a familiar landmark or a prior result in view. Pause at the inference where a newcomer could get lost. Show the difference between an illustration, an approximation and a proof.
- **Novelty.** Identify the insight someone is unlikely to get from the standard definition. It can be a new route to a familiar result. A new palette or camera move alone contributes little.
- **Memorability.** Pick the picture, surprise or question someone could describe a week later. Return to it once the mechanism is clear. Leave enough information on the final frame to reconstruct the argument.

Read the [judges’ reasons and scene-level applications](judging.md) for all 15 early winners and the later changes to judging. Sanderson’s [JPBM lecture](https://www.3blue1brown.com/lessons/pedagogical-curse/) puts the communication test alongside the rigor test. A proof can check out while its central move still looks like magic. Let a viewer discover why that move was worth trying.

## Choose a structure that earns the answer

| What the viewer needs | Opening question | Next visible move | What earns the conclusion |
| --- | --- | --- | --- |
| A probability | Five places to land. Is each equally likely? | Compare two paths to one place with the single route to an edge. | Count the equally likely things and label the assumptions that make them equally likely. |
| A derivation | Why measure a curve with a straight line? | Show two exact measurements and challenge what happens when the interval shrinks. | Keep the finite interval positive. Revisit the analytic limit with the same object. |
| A hidden mechanism | Why would steady notes pulse together? | Play them separately. Freeze one phase and let the other catch up. | Link one phase lap to one amplitude peak and test a different frequency gap. |
| A phenomenon at scale | Which way does this spiral turn? | Follow one fixed starting point using two different index steps. | Show the small signed remainder of each turn and put the two paths back on the same pattern. |
| An algorithm | Which input made this one output change? | Trace one input through a single update. Show where a tempting shortcut fails. | Repeat at scale, then let the viewer check an unseen case. |
| A spatial relationship | How can straight pieces make a curved waist? | Freeze the straight piece and look along the axis. | Use the resulting planar triangle to predict the radius at a new height. |

These are alternative structures. A definition can come early when it is familiar or intriguing. Separate *saying the name* from *requiring the formal meaning*. If the viewer has to accept a symbol or a trick on trust, give it a job in a visible example.

### The order inside one topic

[Measured across 24 lessons](transcript-study.md), Sanderson's usual order is stable enough to start from:

1. A case with real numbers, within the first 45 seconds.
2. What to watch in it, and what stays the same.
3. A second case that differs in one way, or the tempting wrong answer.
4. The name, once the thing has been seen. Usually after a minute.
5. The general rule, in words.
6. The formula, as a record of what was seen.
7. A boundary case, or an admission of what was simplified.
8. The opening picture again, and one thing to try.

Recap only the one idea the next step needs, and do it at the start.

## Write the motion and the words together

For each important shot, note a start and end, what the viewer is following, what changes, the question it answers, and the precise word or sound that should meet the event. Remove any line that adds no information beyond the image unless it directs attention. Let the diagram handle location and change. Let the voice explain why the comparison matters, acknowledge a plausible objection, and connect it to the next thing to try.

Example for three shots in [PathsToTheMiddle](../assets/films/paths.py):

| Time | Picture and viewer task | Voice or sound |
| --- | --- | --- |
| 8–13 s | Five destinations are visible. Leave a proposed probability on the screen. | Ask for a guess, then leave time to inspect the forks. |
| 23–31 s | Follow two different colored paths to the same point. | Use the same quiet chord at both landings. Ask what should be counted. |
| 51–59 s | The rows return with one additional reachable point each time. | Leave the voice out. One more pitch joins the chord on each row. |

For a longer chapter, include a real objection, a failed attempt or an edge case where useful. Resolve it explicitly. A teacher should be able to stop before the reveal, change one input and ask for a new prediction. [SoME4’s classroom awards](https://3blue1brown.substack.com/p/some4-prizes) are especially useful for this test.

## Review with three passes

1. **Picture only.** Stop immediately before the reveal. Can you identify the changing object, the fixed reference and the open question? Follow that same object through the transition. A key, label or stroke pattern should duplicate important color distinctions.
2. **Voice and sound.** Listen without the picture. Do the sentences actually explain the inference? Is every term motivated? Does each quiet passage give the viewer work to do? Remove distracting accompaniment. See [narration](narration.md) and [sound](sound.md).
3. **Together.** Verify that a pointing word lands on an identifiable object, a changing value agrees with the model, and a sound coincides with the event it marks. Recheck a boundary value independently. After the last frame, state the answer in one sentence and test whether the opening question really got answered.

For composition and examples, start with the [primary viewing guide](3blue1brown.md) and use the [six SoME editions](some.md) for a contrasting technique. Use original language, artwork and audio. A reference is a source of teaching decisions.
