# Two ways to make a film from a source

**Faithful** animates one finished piece exactly as it is. **Melting pot** builds one new argument from many sources, or from a topic. They have different rules, so decide first and write it down. `manim-agent new` records the mode in `film.toml`, and a film that breaks its own rules gets no final render.

| The user gives you | Mode |
| --- | --- |
| One structured piece (article, chapter, talk, post) and "animate this", "turn this into a video" | `faithful` |
| One piece and "explain the idea in this", "make a film about this" | Ask, in one sentence: its words and order, or a new explanation? |
| Several sources, notes, links or papers | `melting-pot` |
| A question or a topic | `melting-pot` |

## Faithful

> Nothing added, nothing removed, same meaning, same order. Only the appearance is yours.

```sh
manim-agent new sdlc --mode faithful --source https://example.org/article   # or a file, or --section "Heading"
manim-agent look sdlc      # the source's images and animations, as pictures to open
manim-agent check sdlc     # what still differs from the source
```

`new` captures the page in reading order and names every passage: `b07` is a block, `b07.2` its second sentence. It writes a `script.toml` that already reads the whole source aloud, empty scenes, and a form for each visual.

1. **Read `sources/a/source.md` beside the original page.** Extraction can miss text that a script loads, or a picture made of page elements. If something is missing, save the page from a browser and capture that file.
2. **Tell the user the length** that `new` prints. If it is more than they are likely to want, ask which part to make. Never shorten in silence.
3. **Split, do not rewrite.** Cut long chapters into scenes and long lines where the thought turns. Several lines in a row may share one passage. Pauses are yours.
4. **Look at every visual.** Open what `look` prints. For an animation it gives frames at the moments that change and the times when the picture moves. Open an embedded page, canvas or CSS animation in a browser and take screenshots at several moments. SVG and Lottie files are text, so read their shapes and key times.
5. **Describe, then rebuild.** Fill in `visuals.toml`: the elements, every word, the order, the motion, the point. Then draw it natively. Keep the arrangement, the proportions, the labels, what moves and what it moves toward. Change the colours, type and line style. Bar lengths and positions come from the image, measured in its pixels.
6. **Invent no data.** A figure's numbers count as content. A timeline, a simulation, an axis or an example the author does not give is an addition, however helpful.
7. **Animate what a sentence says.** Let its nouns appear and its verbs move. On-screen words are the author's own, in fragments if needed.

| Allowed | How |
| --- | --- |
| Reading a table or list aloud with small joining words | `read = "table"` or `"list"` on the line. Every cell stays, in order |
| Spelling out a symbol, acronym or file name | `say`, which changes the voice and not the caption |
| Showing a heading, code block or table instead of reading it | `shows = ["b12"]`. All of its text must be on screen |
| Leaving out menus, share buttons, adverts, the byline, ornaments that mean nothing | `[[leave]]` with `why = "navigation"`, `"advert"`, `"byline"` or `"decoration"`. The report lists them, so tell the user |
| Leaving out anything else | `[[leave]]` with a reason and `agreed = true`, only after the user has said so |
| A credit | A line on screen starting with "Source:" and the title or address |

### What the check finds, and what it cannot

It stops the film for: a passage or visual nobody uses, words dropped from or added to a passage, a line without a source, anything read or shown out of order, a `say` that is another sentence, a visual that is undescribed, unlabelled, pasted in or drawn by nothing, on-screen words that are not in the source, and a source file edited after capture.

It cannot see. A person has to judge whether a picture means what the sentence means, whether a rebuilt figure keeps its proportions and motion, whether emphasis has shifted, what the labels inside an image really say (it trusts your description), values computed while rendering, and anything the capture missed. It lists text built by code and any chart for you to look at. Compare the contact sheets with the original page before delivering, and say what you left out.

**Rights.** The words and figures belong to their author. Rebuild figures, credit the source on screen, and tell the user that publishing a full reading may need permission. The captured page and its images stay in the project folder. Never commit them to a repository.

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

The [seven-chapter example](../assets/films/ai-native-sdlc) is a melting pot of one: it reorders an article, drops parts and adds illustrative numbers. That suits an explanation and would be wrong for a faithful film.
