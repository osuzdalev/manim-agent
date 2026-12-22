# Two ways to make a film from a source

**Faithful** retells one finished piece: same points, same order, same punchlines, same pictures. **Melting pot** builds one new argument from many sources, or from a topic. `manim-agent new` records the choice in `film.toml`.

| The user gives you | Mode |
| --- | --- |
| One structured piece (article, chapter, talk, post) and "animate this", "turn this into a video" | `faithful` |
| One piece, and a request for a different angle, audience or argument | `melting-pot` |
| Several sources, notes, links or papers | `melting-pot` |
| A question or a topic | `melting-pot` |

## Faithful

> Keep the argument. Change the medium.

The author has already done the thinking: which point comes first, what it leads to, where the punchline falls, what the figure shows. Keep all of that. But their sentences were written to be read, and a film is told and shown. **So never read the piece aloud.** Say each point the way a person would explain it to a friend, and let the picture carry the rest.

| Keep | Change |
| --- | --- |
| Every main point, and the order they come in | The wording, into short spoken sentences |
| How each argument is built: example first, contrast, objection, consequence | Lists, asides and repetition, which the picture can carry or a phrase can cover |
| The punchlines, close to the author's own words when they are good | Written connectives, link text, headings read as headings |
| Each figure and animation: its elements, layout, proportions, labels, motion and point | Its colours, type and line style, into Manim's |
| The author's examples, numbers and terms | Nothing. Do not add your own data, examples or conclusions |

```sh
manim-agent new sdlc --mode faithful --source https://example.org/article   # or a file, or --section "Heading"
manim-agent look sdlc      # the source's images and animations, as pictures to open
manim-agent check sdlc     # which points the script tells, and in what order
```

1. **Read the whole piece**, in `sources/a/source.md` and on the original page. Extraction can miss text a script loads or a picture made of page elements.
2. **Fill in `outline.toml`.** Split each part into its real points. Write each in one plain sentence, with its punchline. This is the argument the film has to keep.
3. **Look at every picture.** Open what `look` prints. Watch an animation at several moments, in a browser if needed: what appears, what moves, what it turns into. Then rebuild it natively, with bar lengths and positions measured from the image.
4. **Give the pictures the space.** Where the source explains with a figure, let the figure explain. Where it explains in prose, find the picture inside the sentence: the thing that grows, waits, splits or comes back.
5. **Write for the ear.** Most points need one to three sentences. Use the [spoken style and pauses](narration.md). As a rough guide a film runs a quarter to a third of the reading time, longer where the pictures need it. Give each line its `point`.
6. **Test it.** Someone who read the piece should recognise its argument, step by step. Someone who did not should not be able to tell it was ever an article.

Very long piece? Keep its structure and spend the time where the author does, or offer one film per part. Tell the user what you compressed.

**Rights.** The words and figures belong to their author. Rebuild figures, use your own spoken wording and credit the source on screen. The captured page and its images stay in the project folder. Never commit them to a repository.

## Melting pot

```sh
manim-agent new tides --mode melting-pot --source URL --source notes.md
manim-agent capture tides another-url          # more sources, later
manim-agent check tides
```

Each source gets a letter and its passages get names, so `a:b07.2` points to one sentence. Work in `sources.toml`:

1. **Inventory.** Write each claim worth keeping as a `[[claim]]`, in your own words, with `from`. Note numbers with their units and dates.
2. **Settle conflicts.** When two sources disagree, name the other one in `disputed_by` and write in `resolved` why you side with one: a different definition, an older figure, a rounded value. If it cannot be settled, say so in the film.
3. **Find the one question.** Read the claims and ask what they answer together. Prefer the question whose obvious answer is wrong for an interesting reason. Write it in `question`. Claims that do not serve it stay out.
4. **Choose one example** that carries the whole argument, and at most one more that differs in one way.
5. **Order by dependency.** `needs` lists what the viewer must have first. Then arrange by the [order inside one topic](storytelling.md) and the [measured rules](transcript-study.md).
6. **Write the script.** Give each line its `claims`, or a `role`: `question`, `link`, `recap` or `illustration`. Write numbers as digits, so they can be compared.
7. **Mark what you made up.** Any invented number, scale or scenario has `role = "illustration"` and the word "illustrative", "illustration" or "made-up" on screen in that scene.

The check stops the film for a missing question, a line that comes from nowhere, a claim without a real passage behind it, a number its source does not contain (say how you got it in `worked_out`), an unresolved dispute, a claim used before what it needs, and an unmarked illustration. It cannot tell whether a passage truly supports a claim, whether the sources are any good, or notice a number written as a word. Read each cited passage again before the final render.

A film that proves something by itself, such as a visual proof, needs no `sources.toml`.

The [seven-chapter example](../assets/films/ai-native-sdlc) is a melting pot of one: it reorders an article, drops parts and adds illustrative numbers. That suits an explanation, not a faithful film.
