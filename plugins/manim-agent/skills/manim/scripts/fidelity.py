"""Compare a film with what it was made from. Standard library only.

A faithful film retells one piece: its points in their order, its punchlines, its pictures.
The outline is a reminder and never stops a render. A melting-pot film must be able to say
where each claim came from, and its problems do stop the final render.
"""

import ast
import re

import settings as config
import source

MODES = ("faithful", "melting-pot")
ROLES = ("question", "link", "recap", "illustration")


def mode_of(film):
    mode = film.get("mode")
    if mode is not None and mode not in MODES:
        raise ValueError(f"mode in film.toml must be one of {', '.join(MODES)}")
    return mode


def listed(value):
    return [value] if isinstance(value, str) else list(value or [])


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


def faithful(root, film, script):
    """Which points of the outline the script tells, and whether it keeps their order."""
    notes, points = [], config.read(root / "outline.toml").get("point", [])
    if not points:
        return [], ["outline.toml has no points yet. Write the source's points, in its order, before the script"]
    rank = {p.get("id"): i for i, p in enumerate(points)}
    told, last = {}, -1
    for chapter in script.get("chapter", []):
        for line in chapter.get("line", []):
            for point in listed(line.get("point")):
                name = f"{chapter.get('scene')}.{line.get('key')}"
                if point not in rank:
                    notes.append(f"{name} tells {point}, which is not in outline.toml")
                    continue
                if rank[point] < last:
                    notes.append(f"{name} goes back to {point}. Fine as a recap, otherwise keep the source's order")
                last = max(last, rank[point])
                told.setdefault(point, name)
    for p in points:
        print(f"  {p.get('id'):5} {told.get(p.get('id'), 'NOT TOLD'):28} {p.get('punchline') or p.get('says') or '(empty)'}")
        if p.get("id") not in told:
            notes.append(f"No line tells {p.get('id')}: {p.get('says') or p.get('heading', '')}")
        if not p.get("says"):
            notes.append(f"{p.get('id')} is not filled in")
        if p.get("pictures") and not p.get("shown_as"):
            notes.append(f"{p.get('id')}: look at {', '.join(p['pictures'])}, then write in shown_as how the film rebuilds it")
    return [], notes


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
    tree = ast.parse((root / film["file"]).read_text(encoding="utf-8"))
    told, asked = set(), False
    for chapter in script.get("chapter", []):
        scene = chapter.get("scene")
        body = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == scene), None)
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


# The outline an agent starts from


def draft(data):
    """One entry for each headed part, with its pictures. The agent splits it into points and fills it in."""
    quote = lambda x: '"' + re.sub(r"[\x00-\x1f]+", " ", x).replace("\\", "\\\\").replace('"', '\\"') + '"'  # noqa: E731
    parts = []
    for block in data["blocks"]:
        if block["kind"] == "heading" or not parts:
            parts.append({"heading": block["text"] if block["kind"] == "heading" else data["title"], "first": block["id"], "pictures": [], "size": 0})
        part = parts[-1]
        part["last"] = block["id"]
        part["size"] += block["kind"] != "heading"
        if block["kind"] in source.VISUALS:
            part["pictures"].append(block["id"])
    out = ["# The source's argument, in its own order. Read sources/a/source.md, then split each part into its real points.",
           "# says: the point in one plain sentence. punchline: the line a viewer should remember, if the source has one.",
           "# shown_as: how the source pictures it and how the film rebuilds that. In script.toml, each line names its point.", ""]  # fmt: skip
    for n, part in enumerate((p for p in parts if p["size"]), 1):
        out += ["[[point]]", f'id = "p{n}"', f"heading = {quote(part['heading'])}", f'from = "{part["first"]} to {part["last"]}"', 'says = ""', 'punchline = ""']
        out += [f"pictures = [{', '.join(quote(x) for x in part['pictures'])}]", 'shown_as = ""'] if part["pictures"] else []
        out.append("")
    return "\n".join(out)
