"""Check a film against what it was made from. Standard library only.

A faithful film may not omit, add, reorder or reword. A melting-pot film must be able
to say where each claim came from. Both return problems, which stop a final render,
and notes, which a person has to judge.
"""

import ast
import difflib
import re

import settings as config
import source

MODES = ("faithful", "melting-pot")
# What reading a table or a list aloud may add. Everything else has to be the author's.
GLUE = set("a an and are as at by each first for from in into is it its last next of on one or row column second so than that the then third this to under was were while with".split())
FURNITURE = ("navigation", "advert", "byline", "decoration")
ROLES = ("question", "link", "recap", "illustration")
CHARTS = {"Axes", "BarChart", "NumberPlane", "DecimalNumber", "Integer"}


def mode_of(film):
    mode = film.get("mode")
    if mode is not None and mode not in MODES:
        raise ValueError(f"mode in film.toml must be one of {', '.join(MODES)}")
    return mode


def listed(value):
    return [value] if isinstance(value, str) else list(value or [])


# What the film shows


def strings(path):
    """On-screen text in a scene file: every string constant that is not a key, a setting or a docstring."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    skip, holes, charts = set(), [], set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(node, clean=False) is not None:
            skip.add(id(node.body[0].value))
        elif isinstance(node, ast.Subscript):
            skip |= {id(x) for x in ast.walk(node.slice)}
        elif isinstance(node, ast.Compare):
            skip |= {id(x) for x in ast.walk(node)}
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if name in ("at", "go", "begin", "end", "join", "split", "replace", "startswith", "ImageMobject", "SVGMobject", "print"):
                skip |= {id(a) for a in node.args}
            if name in CHARTS:
                charts.add(name)
            for word in node.keywords:
                if word.arg not in ("text", "code_string", "words", "tex_string"):
                    skip |= {id(x) for x in ast.walk(word.value) if isinstance(x, ast.Constant)}
        elif isinstance(node, ast.JoinedStr):
            holes.append(ast.unparse(node))
            skip |= {id(x) for v in node.values if isinstance(v, ast.FormattedValue) for x in ast.walk(v)}
    found = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip]
    found = [n.value for n in sorted(found, key=lambda n: (n.lineno, n.col_offset))]
    pasted = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "ImageMobject"]
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef))}
    return {"text": [t for t in found if source.tokens(t)], "holes": holes, "charts": sorted(charts), "pasted": pasted, "names": names, "tree": tree}


def inside(needle, hay):
    """Whether one list of words runs unbroken inside another."""
    n = len(needle)
    return not n or any(hay[i : i + n] == needle for i in range(len(hay) - n + 1))


def uses(tree, scene, name):
    """Whether a scene, or a helper it calls, refers to a name."""
    bodies = {n.name: n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))}
    todo, seen = [scene], set()
    while todo:
        now = todo.pop()
        if now in seen or now not in bodies:
            continue
        seen.add(now)
        if now == name:
            return True
        called = {getattr(x, "id", getattr(x, "attr", None)) for x in ast.walk(bodies[now]) if isinstance(x, (ast.Name, ast.Attribute))}
        if name in called:
            return True
        todo += called & bodies.keys()
    return False


# Mode 1


def expand(refs, atoms, order):
    """b07 is a whole block, b07.2 one part, b07.2-4 several."""
    out = []
    for ref in refs:
        got = re.fullmatch(r"(b\d+)(?:\.(\d+)(?:-(\d+))?)?", ref)
        if not got or got[1] not in order:
            raise KeyError(ref)
        block = [a for a in atoms if a.split(".")[0] == got[1]]
        if got[2]:
            lo, hi = int(got[2]), int(got[3] or got[2])
            block = [a for a in block if "." in a and lo <= int(a.split(".")[1]) <= hi]
            if len(block) != hi - lo + 1:
                raise KeyError(ref)
        out += block
    return out


def compare(want, got, read=False):
    """Words left out and words put in, in reading order."""
    left, added = [], []
    for op, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if op != "equal":
            left += [" ".join(want[a:b])] if b > a else []
            new = [w for w in got[c:d] if not (read and w in GLUE)]
            added += [" ".join(new)] if new else []
    return left, added


def faithful(root, film, script):
    problems, notes = [], []
    folders = sorted(p for p in (root / "sources").glob("*") if (p / "source.json").is_file())
    if len(folders) != 1:
        raise ValueError(f"A faithful film has one source, and {root / 'sources'} holds {len(folders)}. Run: manim-agent capture {root.name} URL-or-file")
    data = source.load(folders[0])
    blocks = {b["id"]: b for b in data["blocks"]}
    order = {b: i for i, b in enumerate(blocks)}
    atoms = {}  # every sentence, heading, row, code block and visual, in reading order
    for b in blocks.values():
        if b["kind"] in source.VISUALS:
            atoms[b["id"]] = None
        else:
            atoms |= {f"{b['id']}.{i}": p for i, p in enumerate(b["parts"], 1)}
    rank = {a: i for i, a in enumerate(atoms)}
    screen = strings(root / film["file"])
    shown = f" {' '.join(' '.join(source.tokens(t)) for t in screen['text'])} "  # a long title may be broken into two strings
    chapters = script.get("chapter", [])
    if [c.get("scene") for c in chapters] != film["scenes"]:
        problems.append("The chapters in script.toml and the scenes in film.toml are not the same list in the same order")

    left_out = {}
    for cut in script.get("leave", []):
        try:
            found = expand(listed(cut.get("from")), atoms, order)
        except KeyError as exc:
            problems.append(f"[[leave]] names {exc}, which is not in the source")
            continue
        if cut.get("why") not in FURNITURE and cut.get("agreed") is not True:
            problems.append(f"Left out without the user's word: {', '.join(listed(cut.get('from')))}. Ask, then write agreed = true")
        left_out |= dict.fromkeys(found, cut.get("why", "no reason given"))

    # Follow the lines in film order.
    used, groups, last, where = {}, [], -1, {}
    for chapter in chapters:
        scene = chapter.get("scene")
        for line in chapter.get("line", []):
            name, text = f"{scene}.{line.get('key')}", line.get("text", "")
            try:
                spoken, seen = (expand(listed(line.get(k)), atoms, order) for k in ("from", "shows"))
            except KeyError as exc:
                problems.append(f"{name} refers to {exc}, which is not in the source")
                continue
            if not spoken:
                problems.append(f"Added: {name} says {text[:70]!r} and names no source passage")
            if any(atoms[a] is None for a in spoken):
                problems.append(f"{name}: a visual goes in shows, not in from")
                spoken = [a for a in spoken if atoms[a] is not None]
            both = sorted({*spoken, *seen}, key=rank.get)
            if spoken != sorted(spoken, key=rank.get) or both and rank[both[0]] < last:
                before = next(a for a in atoms if rank[a] == last) if last >= 0 else "?"
                problems.append(f"Reordered: {name} goes back to {both[0]} after {before}")
            elif both and rank[both[0]] == last and not (groups and spoken and groups[-1]["from"][-1:] == spoken[:1]):
                problems.append(f"Repeated: {name} uses {both[0]} a second time")
            last = max([last, *(rank[a] for a in both)])
            used |= dict.fromkeys(both, name)
            for a in seen:
                where[a] = scene
                if atoms[a] is not None:
                    pieces = atoms[a].split("\n") if blocks[a.split(".")[0]]["kind"] == "code" else atoms[a].split(" | ")
                    lost = [p for p in pieces if source.tokens(p) and f" {' '.join(source.tokens(p))} " not in shown]
                    if lost:
                        problems.append(f"{name} says it shows {a}, but this is not on screen: {lost[0][:70]!r}")
            if groups and spoken and groups[-1]["from"][-1:] == spoken[:1]:
                groups[-1]["from"] += [a for a in spoken if a not in groups[-1]["from"]]
                groups[-1]["text"] += " " + text
            elif spoken:
                groups.append({"name": name, "from": spoken, "text": text, "read": line.get("read")})
            if line.get("say"):
                a, b = source.tokens(text), source.tokens(line["say"])
                lost, new = compare(a, b)
                if lost or new:
                    notes.append(f"{name} is pronounced differently: {', '.join(lost) or '-'} -> {', '.join(new) or '-'}")
                kept = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
                if len(a) > 8 and kept < 0.6 * len(a):
                    problems.append(f"{name}: say is a different sentence, not a pronunciation")
    for g in groups:
        if g["read"] not in (None, "table", "list"):
            problems.append(f'{g["name"]}: read can be "table" or "list"')
        want = [w for a in g["from"] for w in source.tokens(atoms[a])]
        lost, new = compare(want, source.tokens(g["text"]), bool(g["read"]))
        if lost:
            problems.append(f"Omitted words in {g['name']} ({g['from'][0]}): " + "; ".join(repr(x) for x in lost[:4]))
        if new:
            problems.append(f"Added words in {g['name']} ({g['from'][0]}): " + "; ".join(repr(x) for x in new[:4]))

    for a, text in atoms.items():
        if a not in used and a not in left_out:
            problems.append(f"Omitted: {a} {blocks[a.split('.')[0]]['kind']} " + repr((text or blocks[a].get("alt") or "")[:80]))
        if a in used and a in left_out:
            problems.append(f"{a} is both used and left out")

    # Visuals: looked at, described, and rebuilt in the scene that carries them.
    seen, words = config.read(root / "visuals.toml"), []
    for a, text in atoms.items():
        if text is not None or a in left_out:
            continue
        note = seen.get(a, {})
        need = ["what", "order", "meaning", "drawn_by"] + (["motion"] if blocks[a]["kind"] in source.MOVING else [])
        blank = [k for k in need if not str(note.get(k, "")).strip()]
        if blank or not isinstance(note.get("labels"), list):
            problems.append(f"Unconverted visual {a}: visuals.toml lacks {', '.join(blank) or 'labels'}. Look at it, then describe it")
            continue
        words += note["labels"]
        for text in note["labels"]:
            if f" {' '.join(source.tokens(text))} " not in shown:
                problems.append(f"Unconverted visual {a}: its label {text!r} is not in {film['file']}")
        if note["drawn_by"] not in screen["names"]:
            problems.append(f"Unconverted visual {a}: nothing in {film['file']} is called {note['drawn_by']}")
        elif a in where and not uses(screen["tree"], where[a], note["drawn_by"]):
            problems.append(f"Unconverted visual {a}: {where[a]} never uses {note['drawn_by']}")
    problems += [f"Pasted picture instead of a rebuilt one: {x[:80]}" for x in screen["pasted"]]

    # Anything on screen has to be the author's too.
    allowed = [source.tokens(p) for a, p in atoms.items() if p] + [source.tokens(x) for x in [*words, data["title"], data["origin"]]]
    for text in screen["text"]:
        credit = text.casefold().startswith("source")
        for part in re.split(r"…|\.\.\.|, |: " if credit else r"…|\.\.\.", text):
            part = [w for w in source.tokens(part) if not (credit and w == "source")]
            if not any(inside(part, a) for a in allowed):
                problems.append(f"Added on screen: {text[:70]!r} is not in the source")
                break
    notes += [f"Text built by code, check it by eye: {x[:80]}" for x in screen["holes"]]
    if screen["charts"]:
        notes.append(f"The film draws {', '.join(screen['charts'])}. Every value has to be one the source gives")
    parts = [a for a in atoms if a in used]
    print(f"Source   {data['title']}  {data['origin']}")
    if data.get("section"):
        print(f"Scope    only the section {data['section']!r}: {data['words']} of {data['words_in_whole']} words. The user has to know this")
    print(f"Covered  {len(parts)} of {len(atoms)} passages and visuals, {len(left_out)} left out on purpose")
    for why in dict.fromkeys(left_out.values()):
        print(f"  left out ({why}): {', '.join(a for a, w in left_out.items() if w == why)}")
    return problems, notes


# Mode 2


def numbers(text):
    return {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,.]*", text)}


def melting_pot(root, film, script):
    problems, notes = [], []
    plan = config.read(root / "sources.toml")
    if not plan:
        return [], ["No sources.toml, so nothing traces a claim to its source. That is fine only for a topic the film proves by itself"]
    if not str(plan.get("question", "")).strip():
        problems.append("sources.toml needs the one question the film answers")
    known, claims = {}, {}
    for s in plan.get("source", []):
        if not s.get("id") or not (s.get("url") or s.get("title")):
            problems.append("Every [[source]] needs an id and a url or title")
            continue
        folder = root / "sources" / s["id"]
        known[s["id"]] = source.load(folder)["blocks"] if (folder / "source.json").is_file() else None
    for c in plan.get("claim", []):
        name = c.get("id")
        if not name or name in claims or not c.get("text"):
            problems.append(f"Claim {name or '?'} needs a unique id and a text")
            continue
        claims[name] = c
        refs = listed(c.get("from"))
        if not refs:
            problems.append(f"Claim {name} has no source")
        passage = []
        for ref in refs:
            who, _, place = ref.partition(":")
            if who not in known:
                problems.append(f"Claim {name} cites {who}, which is not a [[source]]")
            elif known[who] is None:
                notes.append(f"Claim {name} cites {ref}, which was not captured, so nothing checked it")
            else:
                atoms = {f"{b['id']}.{i}": p for b in known[who] for i, p in enumerate(b.get("parts", []), 1)}
                try:
                    passage += [atoms[a] for a in expand([place], atoms, {b["id"] for b in known[who]})]
                except KeyError:
                    problems.append(f"Claim {name} cites {ref}, which is not in that source")
        strange = numbers(c["text"]) - numbers(" ".join(passage))
        if passage and strange and not c.get("worked_out"):
            problems.append(f"Claim {name} has {', '.join(sorted(strange))}, which its source does not. Say how in worked_out")
        if c.get("disputed_by") and not c.get("resolved"):
            problems.append(f"Claim {name} is disputed by {', '.join(listed(c['disputed_by']))}. Write how that was resolved")
    screen = strings(root / film["file"])
    told, asked = set(), False
    for chapter in script.get("chapter", []):
        scene = chapter.get("scene")
        body = next((n for n in screen["tree"].body if isinstance(n, ast.ClassDef) and n.name == scene), None)
        labels = " ".join(n.value for n in ast.walk(body) if isinstance(n, ast.Constant) and isinstance(n.value, str)).casefold() if body else ""
        for line in chapter.get("line", []):
            name, cited, role = f"{scene}.{line.get('key')}", listed(line.get("claims")), line.get("role")
            asked = asked or "?" in line.get("text", "")
            if role is not None and role not in ROLES:
                problems.append(f"{name}: role can be {', '.join(ROLES)}")
            if not cited and not role:
                problems.append(f"{name} names no claim and has no role, so nobody can say where it comes from")
            for c in cited:
                if c not in claims:
                    problems.append(f"{name} uses claim {c}, which is not in sources.toml")
                    continue
                late = [n for n in listed(claims[c].get("needs")) if n not in told and n not in cited]
                if late:
                    problems.append(f"{name} uses {c} before {', '.join(late)}, which it depends on")
                told.add(c)
            if role == "illustration" and not re.search(r"illustrat|made-up|made up|synthetic|invented|imagin", labels):
                problems.append(f"{name} is invented to illustrate, and nothing on screen in {scene} says so")
            backed = numbers(" ".join(claims[c]["text"] + " " + str(claims[c].get("worked_out", "")) for c in cited if c in claims))
            loose = numbers(line.get("text", "")) - backed
            if loose and role != "illustration":
                problems.append(f"{name} says {', '.join(sorted(loose))}, which no cited claim contains")
    if not asked:
        problems.append("No line asks a question")
    unused = [c for c in claims if c not in told]
    if unused:
        notes.append(f"Claims not used: {', '.join(unused)}")
    silent = [s for s in known if not any(s == r.partition(":")[0] for c in told for r in listed(claims[c].get("from")))]
    if silent:
        notes.append(f"Sources that support no line: {', '.join(silent)}")
    print(f"Question {plan.get('question', '')}\nTraced   {len(told)} claims from {len(known) - len(silent)} of {len(known)} sources")
    return problems, notes


def check(root):
    film = config.read(root / "film.toml")
    mode = mode_of(film)
    if mode is None:
        return None, [], ["film.toml names no mode, so there is nothing to compare the film with"]
    script = config.read(root / "script.toml")
    if not script and mode == "melting-pot":
        return mode, [], ["No script.toml, so the lines cannot be traced"]
    print(f"Mode     {mode}")
    return mode, *(faithful if mode == "faithful" else melting_pot)(root, film, script)


# A first draft that is already complete and in order


def spoken_draft(block):
    for i, part in enumerate(block["parts"], 1):
        yield f"{block['id']}.{i}", part.replace(" | ", ", ") if block["kind"] == "table" else part


def draft(data, name="film.py"):
    """A script that reads the whole source, and empty scenes to fill. Wording and order start out right."""
    quote = lambda x: '"' + re.sub(r"[\x00-\x1f]+", " ", x).replace("\\", "\\\\").replace('"', '\\"') + '"'  # noqa: E731
    chapters, waiting = [], []
    for block in data["blocks"]:
        if block["kind"] == "heading":
            if chapters and chapters[-1]["lines"]:  # a visual at the end of a section belongs to its last line
                chapters[-1]["lines"][-1]["shows"] += waiting
                waiting = []
            words = [w.capitalize() for w in source.tokens(block["text"].replace("'", ""))][:5]
            scene = re.sub(r"\W", "", "".join(words)) or "Part"
            scene = scene if scene[0].isalpha() else "Part" + scene
            taken = {c["scene"] for c in chapters}
            scene = next(s for s in (scene, *(f"{scene}{n}" for n in range(2, 999))) if s not in taken)
            if chapters and not chapters[-1]["lines"]:
                chapters[-1]["scene"], chapters[-1]["title"] = scene, block["text"]  # a heading straight under another one
            else:
                chapters.append({"scene": scene, "title": block["text"], "lines": []})
            waiting.append(f"{block['id']}.1")
            continue
        if not chapters:
            chapters.append({"scene": "Opening", "title": data["title"], "lines": []})
        if block["kind"] in source.VISUALS or block["kind"] == "code":
            waiting.append(block["id"])
            continue
        for ref, text in spoken_draft(block):
            line = {"key": ref.replace(".", "_"), "from": ref, "shows": waiting, "text": text}
            if block["kind"] == "table":
                line["read"] = "table"
            chapters[-1]["lines"].append(line)
            waiting = []
    if waiting and chapters[-1]["lines"]:
        chapters[-1]["lines"][-1]["shows"] += waiting
    chapters = [c for c in chapters if c["lines"]]
    out = ["# Drafted from the source, complete and in order. Split a long chapter or line where the thought turns.",
           "# from: the passage a line reads. shows: headings, code and visuals that are on screen during it.",
           "# text stays the author's. say is only for pronunciation. Leave something out only when the user agrees:",
           '# [[leave]]\n# from = "b02"\n# why = "navigation"   # or a reason, with agreed = true', ""]  # fmt: skip
    for c in chapters:
        out += ["[[chapter]]", f'scene = "{c["scene"]}"', ""]
        for line in c["lines"]:
            shows = [f"shows = [{', '.join(quote(s) for s in line['shows'])}]"] if line["shows"] else []
            read = [f'read = "{line["read"]}"'] if line.get("read") else []
            out += ["[[chapter.line]]", f'key = "{line["key"]}"', f'from = "{line["from"]}"', *shows, *read, f"text = {quote(line['text'])}", ""]
    film = ['"""' + data["title"].replace('"', "'").replace("\\", "/") + '. Rebuilt from its source, passage by passage."""', "",
            "import manim as m", "from film_tools import Chapter, heading", ""]  # fmt: skip
    for c in chapters:
        film += ["", f"class {c['scene']}(Chapter):", "    def construct(self):", "        self.score.play(self)",
                 f"        self.go(0.1, 0.8, m.FadeIn(heading({quote(c['title'])})))", "        self.leave()", ""]  # fmt: skip
    seen = ["# Open each visual (manim-agent look), then say what you saw. The check reads this file.", ""]
    for b in data["blocks"]:
        if b["kind"] in source.VISUALS:
            seen += [f"[{b['id']}]  # {b['kind']} {b.get('file') or b.get('url', '')}", 'what = ""       # the elements', "labels = []     # every word in it",
                     'order = ""      # what comes first, next, last', f'motion = "{"" if b["kind"] in source.MOVING else "still"}"',
                     'meaning = ""    # the point it makes', 'drawn_by = ""   # the function or class that rebuilds it', ""]  # fmt: skip
    return [c["scene"] for c in chapters], "\n".join(out), "\n".join(film), "\n".join(seen)
