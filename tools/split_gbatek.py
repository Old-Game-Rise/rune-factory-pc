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

The document preamble (title + table-of-contents boxes) becomes 00_preamble.md.

Usage (from the project root):

    python3 tools/split_gbatek.py                  # raw/gbatek.htm -> raw/gbatek/
    python3 tools/split_gbatek.py --index-out P    # also write a Markdown index of sections to P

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


def render(node, anchors: set[str]) -> str:
    """Convert a bs4 node (fragment) to Markdown."""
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
        inner = render_children(node, anchors).strip()
        return f"**{inner}**" if inner else ""
    if node.name in ("i", "em"):
        inner = render_children(node, anchors).strip()
        return f"*{inner}*" if inner else ""
    if node.name == "a":
        inner = render_children(node, anchors).strip()
        href = node.get("href", "")
        text = inner or href
        if href.startswith("#"):
            frag = href[1:]
            if frag in anchors:
                return f"[{text}]({frag}.md)"
            if frag in ("contents", "gbatek"):
                return f"[{text}]({PREAMBLE_FILE})"
            return f"[{text}](#{frag})"
        if href:
            return f"[{text}]({href})"
        return text
    if re.fullmatch(r"h[1-6]", node.name):
        level = int(node.name[1])
        inner = render_children(node, anchors).strip()
        return f"\n{'#' * level} {inner}\n" if inner else ""
    return render_children(node, anchors)


def render_children(tag: Tag, anchors: set[str]) -> str:
    return "".join(render(c, anchors) for c in tag.children)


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


def section_doc(title: str, anchor: str | None, body_md: str) -> str:
    prov = f"> Source: {SOURCE_URL}\n"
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                    help="GBATEK HTML file (default: %(default)s)")
    ap.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR,
                    help="output directory (default: %(default)s)")
    ap.add_argument("--index-out", type=Path, default=None,
                    help="also write a Markdown index of the sections to this path")
    args = ap.parse_args()

    if not args.input.exists():
        sys.exit(f"input not found: {args.input}")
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
    anchor_set = set(anchors)

    preamble_md = postprocess(
        render(BeautifulSoup(body[: headers[0].start()], "html.parser"), anchor_set))
    (args.outdir / PREAMBLE_FILE).write_text(
        section_doc("GBATEK — preamble (title and table of contents)", None,
                    preamble_md),
        encoding="utf-8")

    count = 1
    for i, m in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
        fragment = body[m.end():end]
        soup = BeautifulSoup(fragment, "html.parser")
        content_md = postprocess(render(soup, anchor_set))
        doc = section_doc(anchors[m.group(1)], m.group(1), content_md)
        (args.outdir / f"{m.group(1)}.md").write_text(doc, encoding="utf-8")
        count += 1

    print(f"wrote {count} files to {args.outdir} (decoded as {enc}; "
          f"{len(headers)} sections + preamble)")

    if args.index_out:
        write_index(args.outdir, anchors, args.index_out)


if __name__ == "__main__":
    main()