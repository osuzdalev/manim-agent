"""Capture a page or a file in reading order: every heading, sentence, list, table, code block and visual.

Standard library only. The result is data. Nothing in a captured page is run or followed.
"""

import hashlib
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

VISUALS = ("image", "video", "svg", "animation", "embed", "canvas")
MOVING = ("video", "animation", "embed", "canvas")
VOID = {"img", "br", "hr", "input", "meta", "link", "source", "track", "wbr", "area", "base", "col", "embed", "param"}
SKIP = {"script", "style", "noscript", "template", "button", "form", "select", "nav", "footer", "dialog"}
BLOCKS = {"p", "div", "section", "article", "main", "figure", "aside", "details", "summary", "dl", "dt", "dd", "address", "ul", "ol", "table"}
MEDIA_TYPES = {
    "image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp", "image/svg+xml": ".svg", "image/avif": ".avif",
    "video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov", "application/json": ".json",
}  # fmt: skip
LIMIT = 200_000_000


def tokens(text):
    """Words as they are compared: no case, punctuation, quote style or hyphenation."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'").replace("‘", "'")
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", text)


def sentences(text):
    parts = re.split(r"(?<=[.!?…])[\"'”’)\]]*\s+(?=[\"'“‘(\[]*[A-Z0-9])", text)
    out = []
    for part in parts:
        if out and re.search(r"(\b(e\.g|i\.e|etc|vs|cf|Dr|Mr|Mrs|Ms|Prof|St|No|Fig|Eq|approx)|\b[A-Z])\.$", out[-1]):
            out[-1] += " " + part
        elif part.strip():
            out.append(part.strip())
    return out


class Page(HTMLParser):
    """Blocks in document order. Text outside a paragraph still counts, so nothing is lost silently."""

    def __init__(self, base="", skip=frozenset()):
        super().__init__(convert_charrefs=True)
        self.unread = SKIP | skip
        self.base, self.blocks, self.text = base, [], []
        self.skip = self.pre = self.icons = 0
        self.skipped = []
        self.kind, self.table, self.svg, self.lists = [], None, None, []
        self.title, self.heading, self.in_title, self.furniture = "", "", False, False

    def flush(self, **extra):
        raw = "".join(self.text)
        self.text = []
        text = raw.strip("\n") if self.pre else re.sub(r"\s+", " ", raw).strip()
        if text:
            kind = self.kind[-1] if self.kind else "paragraph"
            self.blocks.append({"kind": kind, "text": text, **extra})

    def visual(self, kind, url="", **extra):
        self.flush()
        url = urllib.parse.urljoin(self.base, url) if url and not url.startswith("data:") else url
        self.blocks.append({"kind": kind, "url": url, **{k: v for k, v in extra.items() if v}})

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "title" and not self.svg:
            self.in_title = True
        if self.svg is not None:
            self.svg["depth"] += tag not in VOID
            self.svg["markup"].append(self.get_starttag_text())
            return
        if self.skip:
            self.skip += tag not in VOID
            return
        if tag in self.unread:
            self.flush()
            self.skip, self.furniture = 1, tag not in ("script", "style", "template", "noscript")
        elif tag == "svg":
            self.svg = {"depth": 1, "markup": [self.get_starttag_text()], "attrs": a, "text": []}
        elif re.fullmatch(r"h[1-6]", tag):
            self.flush()
            self.kind.append("heading")
        elif tag == "pre":
            self.flush()
            self.pre += 1
            self.kind.append("code")
        elif tag in ("blockquote", "figcaption", "caption"):
            self.flush()
            self.kind.append("quote" if tag == "blockquote" else "caption")
        elif tag == "li":
            self.flush()
            self.kind.append("item")
        elif tag == "tr" and self.table is not None:
            self.table.append([])
        elif tag in ("td", "th") and self.table is not None:
            self.text = []
        elif tag in BLOCKS and not (self.table is not None and tag != "table"):
            self.flush()
            if tag == "table":
                self.table = []
        elif tag == "br":
            self.text.append("\n" if self.pre else " ")
        elif tag == "img":
            src = a.get("src") or a.get("data-src") or a.get("srcset", "").split(" ")[0]
            small = any(re.fullmatch(r"\d{1,2}", a.get(k, "")) and int(a[k]) <= 48 for k in ("width", "height"))
            if small and not a.get("alt"):
                self.icons += 1
            else:
                self.visual("image", src, alt=a.get("alt"))
        elif tag == "video":
            self.visual("video", a.get("src", ""), alt=a.get("aria-label"), poster=a.get("poster"))
        elif tag == "source" and self.blocks and self.blocks[-1]["kind"] == "video" and not self.blocks[-1]["url"]:
            self.blocks[-1]["url"] = urllib.parse.urljoin(self.base, a.get("src", ""))
        elif tag in ("iframe", "object", "embed"):
            self.visual("embed", a.get("src") or a.get("data") or "", alt=a.get("title"))
        elif tag == "canvas":
            self.visual("canvas", "", alt=a.get("aria-label") or a.get("id"))
        if tag in ("lottie-player", "dotlottie-player", "dotlottie-wc") or a.get("data-animation-type") == "lottie":
            self.visual("animation", a.get("src") or a.get("data-src") or "", alt=a.get("aria-label"))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if self.svg is not None:
            self.svg["markup"].append(f"</{tag}>")
            self.svg["depth"] -= 1
            if self.svg["depth"] <= 0:
                self.end_svg()
            return
        if self.skip:
            self.skip -= tag not in VOID
            return
        if tag in ("td", "th") and self.table is not None:
            if self.table:
                self.table[-1].append(re.sub(r"\s+", " ", "".join(self.text)).strip())
            self.text = []
        elif tag == "table" and self.table is not None:
            rows, self.table = [r for r in self.table if any(r)], None
            if rows:
                self.blocks.append({"kind": "table", "rows": rows})
        elif self.table is not None:
            return
        elif re.fullmatch(r"h[1-6]", tag):
            if tag == "h1" and not self.heading:
                self.heading = re.sub(r"\s+", " ", "".join(self.text)).strip()
            self.flush(level=int(tag[1]))
            self.pop()
        elif tag in ("pre", "blockquote", "figcaption", "caption", "li"):
            self.flush()
            self.pre -= tag == "pre"
            self.pop()
        elif tag in BLOCKS:
            self.flush()

    def pop(self):
        if self.kind:
            self.kind.pop()

    def end_svg(self):
        svg, self.svg = self.svg, None
        markup, words = "".join(svg["markup"]), " ".join(" ".join(svg["text"]).split())
        size = [float(x) for x in re.findall(r"[\d.]+", svg["attrs"].get("viewbox", "") or svg["attrs"].get("viewBox", ""))][2:4]
        moves = bool(re.search(r"<animate|<set\b|@keyframes|animation\s*:", markup, re.I))
        if words or moves or (size and max(size) > 64 and svg["attrs"].get("aria-hidden") != "true"):
            self.visual("animation" if moves else "svg", "", markup=markup, alt=svg["attrs"].get("aria-label"), words=words)
        else:
            self.icons += 1

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif self.svg is not None:
            self.svg["markup"].append(data)
            self.svg["text"].append(data)
        elif not self.skip:
            self.text.append(data)
        elif data.strip() and self.furniture:
            self.skipped.append(" ".join(data.split()))


def main_part(html):
    """The article, or the page's main part. The rest of a page is furniture."""
    for tag in ("article", "main", "body"):
        found = re.findall(rf"<{tag}\b.*?</{tag}\s*>", html, re.S | re.I)
        if found:
            best = max(found, key=lambda x: len(re.sub(r"<[^>]+>", "", x)))
            if len(re.sub(r"<[^>]+>|\s+", "", best)) > 200 or tag == "body":
                return best
    return html


def read_html(html, base=""):
    head = Page(base)
    head.feed(re.sub(r"<body\b.*", "", html, flags=re.S | re.I))
    part = main_part(html)
    # A header inside the article holds its subtitle and byline. A header of the whole page is a menu.
    page = Page(base, frozenset() if part[:5].lower() in ("<arti", "<main") else frozenset({"header"}))
    # Animation rules belong to the page, not to one block, so they are reported beside the blocks.
    page.keyframes = sorted(set(re.findall(r"@keyframes\s+([\w-]+)", html)))
    page.feed(part)
    page.flush()
    title = page.heading or re.sub(r"\s+", " ", head.title).strip()
    if not any(b["kind"] == "heading" and b.get("level") == 1 for b in page.blocks):
        found = re.search(r"<h1\b[^>]*>(.*?)</h1\s*>", html, re.S | re.I)
        if found:
            one = Page(base)
            one.feed(found[0])
            page.blocks[:0] = [b for b in one.blocks if b["kind"] == "heading"]
            title = page.blocks[0]["text"] if one.blocks else title
    return title, page.blocks, {"icons_skipped": page.icons, "text_skipped": list(dict.fromkeys(page.skipped)), "css_animations": page.keyframes}


def plain(text):
    """Markdown inline marks off, words kept."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])[*_](?!\s)(.+?)(?<!\s)[*_](?![\w*])", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"`([^`]*)`", r"\1", text)).replace("\u200d", "").strip()


def read_markdown(text, base=""):
    blocks, para, lines, i, title = [], [], text.splitlines(), 0, ""

    def end():
        joined, para[:] = " ".join(para), []
        for part in re.split(r"(!\[[^\]]*\]\([^)]*\))", joined):
            image = re.fullmatch(r"!\[([^\]]*)\]\((\S+?)(?:\s+\"[^\"]*\")?\)", part)
            if image:
                block = {"kind": "image", "url": urllib.parse.urljoin(base, image[2])}
                blocks.append(block | ({"alt": image[1]} if image[1] else {}))
            elif plain(part):
                blocks.append({"kind": "paragraph", "text": plain(part)})

    while i < len(lines):
        line = lines[i]
        fence = re.match(r"\s*(```+|~~~+)", line)
        heading = re.match(r"(#{1,6})\s+(.*?)\s*#*$", line)
        item = re.match(r"\s*(?:[-*+]|\d+[.)])\s+(.*)", line)
        if fence:
            end()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence[1]):
                code.append(lines[i])
                i += 1
            blocks.append({"kind": "code", "text": "\n".join(code)})
        elif heading:
            end()
            blocks.append({"kind": "heading", "level": len(heading[1]), "text": plain(heading[2])})
            title = title or plain(heading[2])
        elif line.lstrip().startswith("|") and i + 1 < len(lines) and re.fullmatch(r"[\s|:-]+", lines[i + 1]):
            end()
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if not re.fullmatch(r"[\s|:-]+", lines[i]):
                    rows.append([plain(c) for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))])
                i += 1
            blocks.append({"kind": "table", "rows": rows})
            continue
        elif item:
            end()
            words = [item[1]]
            while i + 1 < len(lines) and re.match(r"\s{2,}\S", lines[i + 1]) and not re.match(r"\s*(?:[-*+]|\d+[.)])\s", lines[i + 1]):
                i += 1
                words.append(lines[i].strip())
            blocks.append({"kind": "item", "text": plain(" ".join(words))})
        elif line.startswith(">"):
            end()
            words = []
            while i < len(lines) and lines[i].startswith(">"):
                words.append(lines[i].lstrip("> "))
                i += 1
            blocks.append({"kind": "quote", "text": plain(" ".join(words))})
            continue
        elif not line.strip():
            end()
        else:
            para.append(line.strip())
        i += 1
    end()
    return title, blocks, {}


def number(blocks):
    """Stable names: b07 is a block, b07.2 its second sentence, row or line of a table."""
    out = []
    for i, block in enumerate(blocks, 1):
        parts = []
        if block["kind"] == "heading" and len(tokens(block["text"])) > 25:
            block = {"kind": "paragraph", "text": block["text"]}  # a paragraph styled as a heading
        if block["kind"] == "table":
            parts = [" | ".join(r) for r in block["rows"]]
        elif block["kind"] == "code" or block["kind"] == "heading":
            parts = [block["text"]]
        elif block["kind"] not in VISUALS:
            parts = sentences(block["text"])
        out.append({"id": f"b{i:02}", **block, "parts": parts})
    return out


def digest(blocks):
    return hashlib.sha256(json.dumps(blocks, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def fetch(url):
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ValueError(f"Only http and https links can be fetched: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; manim-agent)", "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        data = reply.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError(f"Too large to download: {url}")
        return data, reply.headers.get_content_type(), reply.headers.get_content_charset() or "utf-8"


def lottie(path):
    """Describe a Lottie file, since nothing here can play one."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        layers, rate = data["layers"], data["fr"]
    except (ValueError, KeyError, TypeError, OSError):
        return None

    def keyed(x):
        if isinstance(x, dict):
            if x.get("a") == 1 and isinstance(x.get("k"), list):
                yield from (k["t"] for k in x["k"] if isinstance(k, dict) and "t" in k)
            for v in x.values():
                yield from keyed(v)
        elif isinstance(x, list):
            for v in x:
                yield from keyed(v)

    rows = [f"{(data['op'] - data['ip']) / rate:.1f} s at {rate} fps, {len(layers)} layers"]
    for layer in layers:
        times = sorted(set(keyed(layer)))
        when = f"moves {times[0] / rate:.2f}-{times[-1] / rate:.2f} s" if times else "still"
        rows.append(f"{layer.get('nm', '?')}: on screen {layer['ip'] / rate:.2f}-{layer['op'] / rate:.2f} s, {when}")
    return rows


def download(blocks, folder, get=fetch):
    folder.mkdir(parents=True, exist_ok=True)
    problems = []
    for block in blocks:
        if block["kind"] not in VISUALS:
            continue
        if block.get("markup"):
            (folder / f"{block['id']}.svg").write_text(block["markup"], encoding="utf-8")
            block["file"] = f"media/{block['id']}.svg"
            continue
        url = block.get("url", "")
        if not url or url.startswith("data:") or block["kind"] in ("embed", "canvas"):
            problems.append(f"{block['id']} is an {block['kind']} that has to be opened in a browser")
            continue
        try:
            data, kind, _ = get(url)
        except (OSError, ValueError) as exc:
            problems.append(f"{block['id']} did not download ({exc})")
            continue
        suffix = MEDIA_TYPES.get(kind) or Path(urllib.parse.urlsplit(url).path).suffix[:6] or ".bin"
        path = folder / f"{block['id']}{suffix}"
        path.write_bytes(data)
        block["file"] = f"media/{path.name}"
        if suffix == ".gif" or suffix == ".webp" and b"ANIM" in data[:64]:
            block["kind"] = "animation"
        elif suffix == ".svg" and re.search(rb"<animate|@keyframes|animation\s*:", data):
            block["kind"] = "animation"
        if suffix == ".json":
            block["layers"] = lottie(path) or []
    return problems


def section(blocks, name):
    """One heading and all that follows until the next heading of the same or a higher level."""
    want = tokens(name)
    for i, block in enumerate(blocks):
        if block["kind"] == "heading" and tokens(block["text"]) == want:
            for j in range(i + 1, len(blocks)):
                if blocks[j]["kind"] == "heading" and blocks[j]["level"] <= block["level"]:
                    return blocks[i:j]
            return blocks[i:]
    names = "\n  ".join(b["text"] for b in blocks if b["kind"] == "heading")
    raise ValueError(f"No heading called {name!r}. The headings are:\n  {names}")


def listing(data):
    rows = [f"# {data['title']}", "", data["origin"], ""]
    for b in data["blocks"]:
        if b["kind"] in VISUALS:
            rows.append(f"[{b['id']}] {b['kind'].upper()} {b.get('file') or b.get('url') or ''} {b.get('alt', '')}".rstrip())
            rows += [f"    {x}" for x in b.get("layers", [])]
        else:
            rows.append(f"[{b['id']}] {b['kind']}")
            rows += [f"  .{i}  {p}" for i, p in enumerate(b["parts"], 1)]
        rows.append("")
    return "\n".join(rows)


def words_in(blocks):
    return sum(len(tokens(p)) for b in blocks for p in b.get("parts", []))


def capture(origin, folder, only=None, get=fetch):
    """Write source.json, a readable source.md and the page's own visuals into folder."""
    folder = Path(folder)
    if folder.exists():
        raise ValueError(f"Already captured: {folder}. Delete that folder to capture it again.")
    path = Path(origin).expanduser()
    if re.match(r"https?://", origin):
        raw, kind, charset = get(origin)
        text, base = raw.decode(charset, "replace"), origin
        html = "html" in kind or "<html" in text[:2000].lower()
        if kind == "application/pdf" or raw[:5] == b"%PDF-":
            raise ValueError("This is a PDF. Convert it to Markdown first, in reading order, and capture that file.")
    elif path.is_file():
        if path.suffix.lower() == ".pdf":
            raise ValueError("This is a PDF. Convert it to Markdown first, in reading order, and capture that file.")
        text, base = path.read_text(encoding="utf-8"), path.resolve().as_uri()
        html, origin = path.suffix.lower() in (".html", ".htm"), path.name
    else:
        raise ValueError(f"No such page or file: {origin}")
    title, blocks, about = (read_html if html else read_markdown)(text, base)
    blocks = number(blocks)
    if not words_in(blocks):
        raise ValueError(f"No readable text at {origin}. Save the page from a browser and capture that file.")
    whole = words_in(blocks)
    if only:
        blocks = section(blocks, only)
    folder.mkdir(parents=True)
    if not html or not re.match(r"https?://", base):
        get = local_or(get)
    problems = download(blocks, folder / "media", get)
    if about.get("css_animations"):
        problems.append("the page has CSS animations: " + ", ".join(about["css_animations"][:8]) + ". Watch it in a browser")
    data = {"title": title or origin, "origin": origin, "section": only, "words": words_in(blocks), "words_in_whole": whole,
            "sha256": digest(blocks), "blocks": blocks, **about}  # fmt: skip
    (folder / "source.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "source.md").write_text(listing(data), encoding="utf-8")
    return data, problems


def local_or(get):
    def read(url):
        if url.startswith("file:"):
            path = Path(urllib.request.url2pathname(urllib.parse.urlsplit(url).path))
            types = {v: k for k, v in MEDIA_TYPES.items()}
            return path.read_bytes(), types.get(path.suffix.lower().replace(".jpeg", ".jpg"), ""), "utf-8"
        return get(url)

    return read


def load(folder):
    path = Path(folder) / "source.json"
    if not path.is_file():
        raise ValueError(f"No captured source in {folder}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if digest(data["blocks"]) != data["sha256"]:
        raise ValueError(f"{path} was edited after it was captured. Capture the source again.")
    return data
