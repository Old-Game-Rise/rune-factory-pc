#!/usr/bin/env python3
"""Split the full GBATEK HTML (raw/gbatek.htm) into one Markdown file per section.

The GBATEK page (problemkaputt.de, extracted from no$gba 3.06) describes GBA,
NDS, DSi and 3DS hardware in a single ~4.9 MB HTML file.  Sections are marked
by a gray header table:

    <TABLE WIDTH=100% BORDER=0 CELLSPACING=0 CELLPADDING=2>
      <TR bgcolor="#cccccc"><TD WIDTH=100%><FONT SIZE=+2>
        <A NAME="anchor"></A>
        Section Title
      </FONT></TD></TR></TABLE>

This script splits the file at every such header (768 sections in the current
file) and converts each section's HTML to Markdown:

  - internal links  -> [text](anchor.md)   (flat one-file-per-section layout)
  - <PRE> blocks    -> fenced code blocks; <B>/<I> inside them become **/*/
  - layout tables   -> flattened (GBATEK uses single-cell tables only)
  - <BR>            -> line break; runs of blank lines are collapsed

The document preamble (title/TOC boxes) becomes 00_preamble.md.

--mode headings splits any other single-HTML reference document by its
<h1>-<h6> headings instead: a heading whose level is <= --split-level starts a
new section file, deeper headings stay nested inside the enclosing file, and
in-page links whose anchor is a heading anchor are rewritten to the file that
contains that heading (section headings -> their own file; nested headings ->
the enclosing section file).  Each section file's provenance header cites the
local raw HTML file it was generated from.  Navigation chrome (DocBook
NAVHEADER/NAVFOOTER, Doxygen navpath) is dropped, and heading self-links are
suppressed.

Usage (from the project root):

    python3 tools/split_gbatek.py                  # raw/gbatek.htm -> raw/gbatek/
    python3 tools/split_gbatek.py --index-out P    # also write a Markdown index of sections to P

    # single-HTML reference docs (one output folder per document):
    python3 tools/split_gbatek.py --mode headings \
        --input docs/reference/raw/itanium-cxx-abi.html \
        --outdir docs/reference/raw/itanium-cxx-abi --split-level 2 \
        --index-out /tmp/itanium-index.md

Requires beautifulsoup4 (installed in this environment; nothing else is needed
and nothing is installed by this script).  Output files are generated artifacts
in a git-ignored directory; re-running overwrites them.
"""
import argparse
import html as html_mod
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "docs/reference/raw/gbatek.htm"
DEFAULT_OUTDIR = ROOT / "docs/reference/raw/gbatek"
SOURCE_URL = "https://problemkaputt.de/gbatek.htm"
PREAMBLE_FILE = "00_preamble.md"

# Exact gray section-header table used throughout GBATEK (all 768 headers in
# the current file share this markup; verified 2026-12-19).
HEADER_RE = re.compile(
    r'<TABLE WIDTH=100% BORDER=0 CELLSPACING=0 CELLPADDING=2>'
    r'<TR bgcolor="#cccccc"><TD WIDTH=100%><FONT SIZE=\+2>'
    r'\s*<A NAME="([a-zA-Z0-9]+)"></A>\s*(.*?)\s*'
    r'</FONT></TD></TR></TABLE>',
    re.S,
)

SKIP_TAGS = {"img", "iframe", "script", "style", "head", "title", "meta", "link"}

# Index grouping by anchor prefix (order matters: first match wins).
INDEX_GROUPS = [
    ("GBA", lambda a: a.startswith("gba")),
    ("NDS / DS", lambda a: a.startswith("ds") and not a.startswith("dsi")),
    ("DSi", lambda a: a.startswith("dsi")),
    ("3DS", lambda a: a.startswith("3ds")),
    ("CPU references (ARM/THUMB/H8/H830/78K0)",
     lambda a: a.startswith(("arm", "thumb", "h8386", "h8300", "78k0"))),
    ("BIOS calls", lambda a: a.startswith("bio")),
    ("LCD / video", lambda a: a.startswith("lcd")),
    ("Serial / communication (SIO)", lambda a: a.startswith("sio")),
]


def read_html(path: Path) -> tuple[str, str]:
    """Decode the HTML file; GBATEK is ASCII with a few cp1252 bytes."""
    data = path.read_bytes()
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252"), "cp1252"


def body_html(text: str) -> str:
    """Return the inside of <BODY>...</BODY> (head and trailing tags removed)."""
    m = re.search(r"<body[^>]*>", text, re.I)
    start = m.end() if m else 0
    end = text.lower().rfind("</body>")
    return text[start:end if end != -1 else len(text)]


def pre_text(tag: Tag) -> str:
    """Plain text of a <PRE> block; <B>/<I> kept as **/*/ markers."""
    parts: list[str] = []

    def walk(n) -> None:
        if isinstance(n, Comment):
            return
        if isinstance(n, NavigableString):
            parts.append(str(n).replace("\xa0", " "))
            return
        if not isinstance(n, Tag):
            return
        if n.name in SKIP_TAGS:
            return
        if n.name in ("b", "strong"):
            parts.append("**")
        elif n.name in ("i", "em"):
            parts.append("*")
        for c in n.children:
            walk(c)
        if n.name in ("b", "strong"):
            parts.append("**")
        elif n.name in ("i", "em"):
            parts.append("*")

    for c in tag.children:
        walk(c)
    return "".join(parts)


def fence_for(content: str) -> str:
    """Backtick fence longer than any backtick run inside the content."""
    longest = max((len(r) for r in re.findall(r"`+", content)), default=0)
    return "`" * max(3, longest + 1)


def render(node, links: dict[str, str], self_file: str | None = None) -> str:
    """Convert a bs4 node (fragment) to Markdown.

    links maps in-page anchor fragments to their link target (a Markdown file
    name for split documents); unknown fragments become "#anchor" links.
    self_file, when given, suppresses links that point at the file being
    rendered (heading self-links in the source documents).
    """
    if isinstance(node, Comment):
        return ""
    if isinstance(node, NavigableString):
        return str(node).replace("\xa0", " ")
    if not isinstance(node, Tag):
        return ""
    if node.name in SKIP_TAGS:
        return ""
    if node.name == "br":
        return "\n"
    if node.name == "hr":
        return "\n---\n"
    if node.name == "pre":
        content = pre_text(node).strip("\n")
        if not content.strip():
            return ""
        fence = fence_for(content)
        return f"\n{fence}\n{content}\n{fence}\n"
    if node.name in ("b", "strong"):
        inner = render_children(node, links, self_file).strip()
        return f"**{inner}**" if inner else ""
    if node.name in ("i", "em"):
        inner = render_children(node, links, self_file).strip()
        return f"*{inner}*" if inner else ""
    if node.name == "a":
        inner = render_children(node, links, self_file).strip()
        href = node.get("href", "")
        text = inner or href
        if href.startswith("#"):
            frag = href[1:]
            target = links.get(frag)
            if target and target != self_file:
                return f"[{text}]({target})"
            return text if target == self_file else f"[{text}](#{frag})"
        if href:
            return f"[{text}]({href})"
        return text
    if node.name == "li":
        inner = render_children(node, links, self_file).strip()
        return f"\n- {inner}\n" if inner else ""
    if node.name == "tr":
        return "\n" + render_children(node, links, self_file) + "\n"
    if node.name in ("td", "th"):
        inner = render_children(node, links, self_file).strip()
        return f"{inner} " if inner else " "
    if re.fullmatch(r"h[1-6]", node.name):
        level = int(node.name[1])
        inner = render_children(node, links, self_file).strip()
        return f"\n{'#' * level} {inner}\n" if inner else ""
    return render_children(node, links, self_file)


def render_children(tag: Tag, links: dict[str, str],
                    self_file: str | None = None) -> str:
    return "".join(render(c, links, self_file) for c in tag.children)


def postprocess(text: str) -> str:
    """Normalize whitespace without touching fenced code content."""
    text = text.replace("\r\n", "\n")
    out: list[str] = []
    marker = None
    for line in text.split("\n"):
        if marker is not None:
            out.append(line)  # inside a fence: keep verbatim
            if line == marker:
                marker = None
        elif line and set(line) == {"`"} and len(line) >= 3:
            out.append(line)
            marker = line
        else:
            out.append(line.rstrip())
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip("\n") + "\n"


def section_doc(title: str, anchor: str | None, body_md: str,
                source_url: str = SOURCE_URL) -> str:
    prov = f"> Source: {source_url}\n" if source_url else ""
    if anchor:
        prov += f"> Section: {anchor}\n"
    return f"# {title}\n\n{prov}\n\n{body_md}"


def write_index(outdir: Path, anchors: dict[str, str], path: Path) -> None:
    """Write a Markdown index of the generated sections, grouped by platform."""
    lines = [
        f"## {outdir.name}/ — GBATEK sections (one file per section)",
        "",
        f"Generated by `tools/split_gbatek.py` from `raw/gbatek.htm`"
        f" ({len(anchors)} sections). Internal links use `section.md`.",
        "",
        f"- `{PREAMBLE_FILE}` — GBATEK preamble (title + table-of-contents boxes)",
        "",
    ]
    remaining = dict(anchors)
    for label, pred in INDEX_GROUPS:
        members = sorted(a for a in remaining if pred(a))
        if not members:
            continue
        lines.append(f"### {label} ({len(members)})")
        lines.append("")
        for a in members:
            lines.append(f"- `{a}.md` — {remaining[a]}")
            del remaining[a]
        lines.append("")
    if remaining:
        lines.append(f"### Other ({len(remaining)})")
        lines.append("")
        for a in sorted(remaining):
            lines.append(f"- `{a}.md` — {remaining[a]}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote index: {path} ({len(anchors)} sections)")


# --- headings mode: split any single-HTML document by <h1>-<h6> headings ---

HEADING_RE = re.compile(r"<(h[1-6])\b[^>]*>", re.I)
NAV_CLASS_RE = re.compile(r"nav(header|footer|path)", re.I)


def slugify(text: str) -> str:
    """File-name slug for a heading title."""
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "section"


def heading_text(fragment: str) -> str:
    """Plain text of a heading fragment (tags stripped, entities decoded)."""
    return " ".join(html_mod.unescape(re.sub(r"<[^>]+>", " ",
                                             fragment)).split())


def split_headings(input_path: Path, outdir: Path, split_level: int,
                   doc_title: str | None, index_out: Path | None) -> None:
    """Split a single-HTML document into one Markdown file per section.

    A heading whose level is <= split_level starts a new section file; deeper
    headings stay nested inside the enclosing section file.  In-page links are
    rewritten: an anchor on a section heading links to that section's file,
    an anchor on a nested heading links to the file containing it.
    """
    text, enc = read_html(input_path)
    body = body_html(text)

    # Drop navigation chrome (DocBook NAVHEADER/NAVFOOTER, Doxygen navpath).
    soup = BeautifulSoup(body, "html.parser")
    for div in soup.find_all("div", class_=NAV_CLASS_RE):
        div.decompose()
    body = str(soup)

    headings = list(HEADING_RE.finditer(body))
    if not headings:
        sys.exit("no HTML headings found — wrong file?")

    if doc_title is None:
        tm = re.search(r"<h1\b[^>]*>(.*?)</h1\s*>", body, re.I | re.S)
        doc_title = heading_text(tm.group(1)) if tm else input_path.stem
    # Provenance cites the local raw file the sections were generated from.
    source = f"raw/{input_path.name}"

    # Walk headings in document order; build section files and the anchor map.
    sections: list[tuple[int, int, str, str, str | None]] = []
    links: dict[str, str] = {}
    used_names: set[str] = set()
    current_file: str | None = None
    for m in headings:
        hm = re.match(r"<(h[1-6])\b[^>]*>(.*?)</h[1-6]\s*>",
                      body[m.start():], re.I | re.S)
        if not hm:
            continue
        level = int(hm.group(1)[1])
        title = heading_text(hm.group(2))
        anchors = set(re.findall(r'\b(?:name|id)="([^"]+)"', hm.group(0), re.I))
        # An <a name=...></a> directly before the heading belongs to this
        # section (the closing </a> and whitespace are allowed between).
        am = re.search(r'<a\b[^>]*\b(?:name|id)="([^"]+)"[^>]*>\s*'
                       r'(?:</a\s*>)?\s*$',
                       body[:m.start()], re.I)
        if am:
            anchors.add(am.group(1))
        if level > split_level:
            # Nested heading: its anchors point to the enclosing section file.
            if current_file:
                for a in sorted(anchors):
                    links.setdefault(a, current_file)
            continue
        slug = slugify(title)
        name, n = slug, 2
        while name in used_names:
            name = f"{slug}-{n}"
            n += 1
        used_names.add(name)
        fname = f"{name}.md"
        for a in sorted(anchors):
            links.setdefault(a, fname)
        sections.append((m.start(), m.start() + hm.end(), fname, title,
                         sorted(anchors)[0] if anchors else None))
        current_file = fname

    if not sections:
        sys.exit(f"no headings at level <= {split_level} found — wrong file?")

    outdir.mkdir(parents=True, exist_ok=True)
    index_entries: list[tuple[str, str]] = []

    # Preamble: everything before the first section heading.
    if sections[0][0] > 0:
        pre_md = postprocess(
            render(BeautifulSoup(body[:sections[0][0]], "html.parser"), links))
        if re.sub(r"^-{3,}\s*$", "", pre_md, flags=re.M).strip():
            pre_title = f"{doc_title} — preamble"
            (outdir / PREAMBLE_FILE).write_text(
                section_doc(pre_title, None, pre_md, source),
                encoding="utf-8")
            index_entries.append((PREAMBLE_FILE, pre_title))

    for i, (start, close_end, fname, title, anchor) in enumerate(sections):
        end = sections[i + 1][0] if i + 1 < len(sections) else len(body)
        fragment = body[close_end:end]
        content_md = postprocess(
            render(BeautifulSoup(fragment, "html.parser"), links,
                   self_file=fname))
        (outdir / fname).write_text(
            section_doc(title, anchor, content_md, source),
            encoding="utf-8")
        index_entries.append((fname, title))

    print(f"wrote {len(index_entries)} files to {outdir} (decoded as {enc}; "
          f"split level {split_level}, doc title: {doc_title!r})")

    if index_out:
        lines = [
            f"## {outdir.name}/ — {doc_title} ({len(index_entries)} sections)",
            "",
            f"Generated by `tools/split_gbatek.py --mode headings` from "
            f"`raw/{input_path.name}`. Internal links use `section.md`.",
            "",
        ]
        for fname, title in index_entries:
            lines.append(f"- `{fname}` — {title}")
        index_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote index: {index_out} ({len(index_entries)} sections)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("gbatek", "headings"), default="gbatek",
                    help="gbatek: split the GBATEK gray-table sections (default); "
                         "headings: split a single-HTML doc by <h1>-<h6> headings")
    ap.add_argument("--split-level", type=int, default=2,
                    help="headings mode: headings with level <= this start a new "
                         "section file (default: %(default)s)")
    ap.add_argument("--doc-title", default=None,
                    help="headings mode: document title for the preamble and "
                         "index (default: first <h1> text, else the input name)")
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                    help="GBATEK HTML file (default: %(default)s)")
    ap.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR,
                    help="output directory (default: %(default)s)")
    ap.add_argument("--index-out", type=Path, default=None,
                    help="also write a Markdown index of the sections to this path")
    args = ap.parse_args()

    if not args.input.exists():
        sys.exit(f"input not found: {args.input}")

    if args.mode == "headings":
        split_headings(args.input, args.outdir, args.split_level,
                       args.doc_title, args.index_out)
        return

    text, enc = read_html(args.input)
    body = body_html(text)

    headers = list(HEADER_RE.finditer(body))
    if not headers:
        sys.exit("no GBATEK section headers found — wrong file?")

    anchors: dict[str, str] = {}
    for m in headers:
        a = m.group(1)
        if a in anchors:
            sys.exit(f"duplicate section anchor: {a}")
        anchors[a] = " ".join(html_mod.unescape(m.group(2)).split())

    # Warn about <A NAME> anchors that are not section headers (expected: the
    # two preamble anchors 'contents' and 'gbatek').
    body_names = set(re.findall(r'<A NAME="([a-zA-Z0-9]+)"', body))
    uncovered = body_names - set(anchors)
    if uncovered - {"contents", "gbatek"}:
        print(f"WARNING: anchors without a section header: {sorted(uncovered)}",
              file=sys.stderr)

    args.outdir.mkdir(parents=True, exist_ok=True)
    links = {a: f"{a}.md" for a in anchors}
    links.setdefault("contents", PREAMBLE_FILE)
    links.setdefault("gbatek", PREAMBLE_FILE)

    preamble_md = postprocess(
        render(BeautifulSoup(body[: headers[0].start()], "html.parser"), links))
    (args.outdir / PREAMBLE_FILE).write_text(
        section_doc("GBATEK — preamble (title and table of contents)", None,
                    preamble_md),
        encoding="utf-8")

    count = 1
    for i, m in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
        fragment = body[m.end():end]
        soup = BeautifulSoup(fragment, "html.parser")
        content_md = postprocess(render(soup, links))
        doc = section_doc(anchors[m.group(1)], m.group(1), content_md)
        (args.outdir / f"{m.group(1)}.md").write_text(doc, encoding="utf-8")
        count += 1

    print(f"wrote {count} files to {args.outdir} (decoded as {enc}; "
          f"{len(headers)} sections + preamble)")

    if args.index_out:
        write_index(args.outdir, anchors, args.index_out)


if __name__ == "__main__":
    main()