#!/usr/bin/env python3
"""Static site generator for the NC language design specification.

Uses `blackrock` to parse YAML frontmatter and render Markdown to HTML
fragments, then outputs static HTML, CSS, minimal progressive-enhancement JS,
and a local search index with zero external resources.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
STATIC_DIR = ROOT / "static"
TEMPLATE_PATH = ROOT / "templates" / "page.html"
OUTPUT_DIR = ROOT / "public"
BASE_URL = "https://nc.klado.dev"

CALLOUT_ICONS: dict[str, str] = {
    "note": (
        '<svg class="callout-icon" viewBox="0 0 16 16" width="16" height="16" '
        'fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
        '<circle cx="8" cy="8" r="6.5"></circle>'
        '<line x1="8" y1="7" x2="8" y2="11.2" stroke-linecap="round"></line>'
        '<circle cx="8" cy="4.8" r="0.65" fill="currentColor" stroke="none"></circle>'
        "</svg>"
    ),
    "caution": (
        '<svg class="callout-icon" viewBox="0 0 16 16" width="16" height="16" '
        'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M8 1.8 14.4 13.5H1.6Z"></path>'
        '<line x1="8" y1="6.2" x2="8" y2="9.6" stroke-linecap="round"></line>'
        '<circle cx="8" cy="11.6" r="0.65" fill="currentColor" stroke="none"></circle>'
        "</svg>"
    ),
}
CALLOUT_ICONS["warning"] = CALLOUT_ICONS["caution"]

CHEVRON_ICON = (
    '<svg class="nav-chevron" viewBox="0 0 16 16" width="14" height="14" '
    'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M6 3.75 10.25 8 6 12.25"></path>'
    "</svg>"
)

TYPE_BADGES: dict[str, str] = {
    "array": "T[]",
    "boolean": "bool",
    "character": "char",
    "enum": "enum",
    "map": "[K]V",
    "numeric": "int · float",
    "string": "str",
    "struct": "struct",
    "tuple": "(T, U)",
    "type": "type",
    "void": "void",
}

HERO_CODE_EXAMPLE = """\
// Optionals, errors, and pattern matching
fn divide(int a, int? b) int! {
  int denom = b else { throw "missing divisor" }

  if denom {
    0 -> { throw "division by zero" }
    _ -> { return a / denom }
  }
}

test "safe division" {
  int value = try divide(42, 6)
  assert value == 7
  @println("42 / 6 = {value}")
}"""


@dataclass
class DocNode:
    slug: str
    title: str
    url: str | None
    source: Path | None
    weight: int | None = None
    body_html: str = ""
    plain_text: str = ""
    description: str = ""
    headings: list[tuple[int, str, str]] = field(default_factory=list)
    children: list[DocNode] = field(default_factory=list)
    parent: DocNode | None = None

    @property
    def is_page(self) -> bool:
        return self.url is not None

    def sort_key(self) -> tuple[int, str]:
        return (self.weight if self.weight is not None else 9999, self.title.lower())


def run_blackrock(path: Path, metadata: bool = False) -> str:
    cmd = ["blackrock"]
    if metadata:
        cmd.append("--metadata")
    cmd.append(str(path.relative_to(CONTENT_DIR)))
    result = subprocess.run(cmd, cwd=CONTENT_DIR, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(f"blackrock failed on {path}:\n{result.stderr}\n")
        sys.exit(result.returncode)
    return result.stdout


def parse_metadata(path: Path) -> dict:
    raw = run_blackrock(path, metadata=True).strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def strip_tags(fragment: str) -> str:
    # Insert space only for block-level boundaries so inline <code> stays tight with punctuation.
    text = re.sub(r"</?(?:p|div|li|ul|ol|h[1-6]|tr|td|th|br|pre|blockquote)\b[^>]*>", " ", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text: str) -> list[str]:
    """Split prose into sentences while avoiding common abbreviations."""
    abbrevs = ("e.g.", "i.e.", "etc.", "vs.")
    protected = text
    for idx, ab in enumerate(abbrevs):
        protected = protected.replace(ab, f"__ABBR{idx}__")
    parts = re.split(r"(?<=[.!?])\s+", protected)
    restored: list[str] = []
    for part in parts:
        s = part
        for idx, ab in enumerate(abbrevs):
            s = s.replace(f"__ABBR{idx}__", ab)
        s = s.strip()
        if s:
            restored.append(s)
    return restored


def extract_summary(
    fragment: str,
    headings: list[tuple[int, str, str]],
    max_len: int = 158,
) -> str:
    """Produce a clean, complete 1-line summary from page prose or headings."""
    match = re.search(r"<p>(.*?)</p>", fragment, flags=re.DOTALL)
    if match:
        raw = strip_tags(match.group(1))
        if raw:
            sentences = split_sentences(raw)
            # Drop trailing lead-in sentences like "For example:" or "It begins with...:"
            clean_sentences = [
                s for s in sentences
                if not re.match(r"^(For example|Example)[:.]?$", s, flags=re.I)
            ]
            if not clean_sentences:
                clean_sentences = sentences

            chosen = clean_sentences[0]
            # If first sentence is short and a second complete sentence fits, include it.
            if (
                len(clean_sentences) > 1
                and len(chosen) < 65
                and not clean_sentences[1].endswith(":")
                and len(chosen) + 1 + len(clean_sentences[1]) <= max_len
            ):
                chosen = f"{chosen} {clean_sentences[1]}"

            # Turn a dangling lead-in colon into a period for clean card copy.
            if chosen.endswith(":"):
                chosen = chosen[:-1].rstrip() + "."
            elif chosen[-1] not in ".!?":
                chosen += "."

            if len(chosen) > max_len:
                cut = chosen[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,;:—- ")
                chosen = cut + "…"
            return chosen

    # Fallback for reference pages without an intro paragraph (e.g. Keywords).
    h2_labels = [label for lvl, _, label in headings if lvl == 2]
    if h2_labels:
        items = [lbl.lower() for lbl in h2_labels]
        if len(items) == 1:
            joined = items[0]
        elif len(items) == 2:
            joined = f"{items[0]} and {items[1]}"
        else:
            joined = ", ".join(items[:-1]) + f", and {items[-1]}"
        summary = f"Reference for {joined}."
        if len(summary) > max_len:
            cut = summary[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,; ")
            summary = cut + "…"
        return summary

    return ""


def process_content(fragment: str) -> tuple[str, list[tuple[int, str, str]]]:
    headings: list[tuple[int, str, str]] = []

    def replace_heading(match: re.Match[str]) -> str:
        level = int(match.group(1))
        hid = match.group(2)
        inner = match.group(3)
        label = strip_tags(inner)
        headings.append((level, hid, label))
        safe_id = html.escape(hid, quote=True)
        safe_label = html.escape(f"Link to {label}", quote=True)
        return (
            f'<h{level} id="{safe_id}">{inner}'
            f'<a class="anchor" href="#{safe_id}" aria-label="{safe_label}">#</a>'
            f"</h{level}>"
        )

    fragment = re.sub(
        r'<h([23])\s+id="([^"]+)">(.*?)</h\1>',
        replace_heading,
        fragment,
        flags=re.DOTALL,
    )

    def replace_callout(match: re.Match[str]) -> str:
        ctype = match.group(1)
        title = match.group(2)
        icon = CALLOUT_ICONS.get(ctype.lower(), CALLOUT_ICONS["note"])
        return (
            f'<div class="callout" data-callout="{html.escape(ctype, quote=True)}">\n'
            f'<div class="callout-title">{icon}<span>{title}</span></div>'
        )

    fragment = re.sub(
        r'<div class="callout" data-callout="([^"]+)">\s*<div class="callout-title">(.*?)</div>',
        replace_callout,
        fragment,
        flags=re.DOTALL,
    )

    # Wrap tables cleanly, avoiding redundant outer <div>s emitted by blackrock.
    fragment = re.sub(
        r"(?:<div>\s*)?<table>(.*?)</table>(?:\s*</div>)?",
        r'<div class="table-wrap"><table>\1</table></div>',
        fragment,
        flags=re.DOTALL,
    )

    # Wrap code blocks so CSS and progressive-enhancement copy controls have a clean frame.
    def replace_codeblock(match: re.Match[str]) -> str:
        attrs = match.group(1) or ""
        inner = match.group(2)
        lang_match = re.search(r'class="language-([^"]+)"', attrs)
        if lang_match:
            lang = html.escape(lang_match.group(1), quote=True)
            return (
                f'<div class="code-block" data-lang="{lang}">'
                f"<pre><code{attrs}>{inner}</code></pre>"
                f"</div>"
            )
        return f'<div class="code-block"><pre><code{attrs}>{inner}</code></pre></div>'

    fragment = re.sub(
        r"<pre><code([^>]*)>(.*?)</code></pre>",
        replace_codeblock,
        fragment,
        flags=re.DOTALL,
    )

    fragment = re.sub(
        r'<a href="(https?://[^"]+)">',
        r'<a class="ext" href="\1" target="_blank" rel="noopener noreferrer">',
        fragment,
    )

    return fragment, headings


def build_tree(directory: Path, url_prefix: str = "", parent: DocNode | None = None) -> DocNode:
    index_md = directory / "_index.md"
    meta = parse_metadata(index_md) if index_md.exists() else {}
    title = meta.get("title") or directory.name.replace("-", " ").title()
    weight = meta.get("weight")
    slug = "" if directory == CONTENT_DIR else directory.name

    rendered = run_blackrock(index_md).strip() if index_md.exists() else ""
    has_body = bool(rendered)
    node_url = (url_prefix + "/") if has_body else None

    body_html = ""
    plain_text = ""
    headings: list[tuple[int, str, str]] = []
    description = ""
    if has_body:
        body_html, headings = process_content(rendered)
        plain_text = strip_tags(rendered)
        description = extract_summary(rendered, headings)

    node = DocNode(
        slug=slug,
        title=title,
        url=node_url,
        source=index_md if index_md.exists() else None,
        weight=weight if isinstance(weight, int) else None,
        body_html=body_html,
        plain_text=plain_text,
        description=description,
        headings=headings,
        parent=parent,
    )

    for entry in sorted(directory.iterdir()):
        if entry.name.startswith(".") or entry.name == "_index.md":
            continue
        if entry.is_dir():
            child_prefix = f"{url_prefix}/{entry.name}"
            child = build_tree(entry, child_prefix, parent=node)
            if child.is_page or child.children:
                node.children.append(child)
        elif entry.suffix == ".md":
            p_meta = parse_metadata(entry)
            p_title = p_meta.get("title") or entry.stem.replace("-", " ").title()
            p_weight = p_meta.get("weight")
            p_raw = run_blackrock(entry).strip()
            p_html, p_headings = process_content(p_raw)
            p_plain = strip_tags(p_raw)
            p_desc = extract_summary(p_raw, p_headings)
            p_url = f"{url_prefix}/{entry.stem}/"
            node.children.append(
                DocNode(
                    slug=entry.stem,
                    title=p_title,
                    url=p_url,
                    source=entry,
                    weight=p_weight if isinstance(p_weight, int) else None,
                    body_html=p_html,
                    plain_text=p_plain,
                    description=p_desc,
                    headings=p_headings,
                    parent=node,
                )
            )

    node.children.sort(key=lambda n: n.sort_key())
    if not node.is_page and index_md.exists() and not node.children:
        node.url = url_prefix + "/"
    return node


def partition_children(node: DocNode) -> tuple[list[DocNode], list[DocNode]]:
    """Return (leaf_pages, grouped_subsections) under a section node in reading order."""
    singles = [c for c in node.children if not c.children and c.is_page]
    grouped = [c for c in node.children if c.children]
    if node.slug == "syntax":
        preferred = {"types": 0, "functions": 1, "builtin": 2}
        grouped.sort(key=lambda g: (preferred.get(g.slug, 50), g.sort_key()))
    return singles, grouped


def ordered_section_pages(section: DocNode) -> list[DocNode]:
    """Recursively return all pages within a section in sidebar reading order."""
    pages: list[DocNode] = []
    if section.is_page:
        pages.append(section)
    singles, grouped = partition_children(section)
    pages.extend(singles)
    for grp in grouped:
        pages.extend(ordered_section_pages(grp))
    return pages


def ordered_top_sections(root: DocNode) -> list[DocNode]:
    """Return top-level sections/pages under content/ in header & reading order."""
    preferred = {"syntax": 0}
    return sorted(
        root.children,
        key=lambda n: (
            n.weight if n.weight is not None else 9999,
            preferred.get(n.slug, 50),
            n.title.lower(),
        ),
    )


def ordered_doc_pages(root: DocNode) -> list[DocNode]:
    """Return all documentation pages across every top-level section in reading order."""
    pages: list[DocNode] = []
    for section in ordered_top_sections(root):
        pages.extend(ordered_section_pages(section))
    return pages


def section_entry_url(section: DocNode) -> str | None:
    """Return the landing URL for a top-level section link in the header."""
    if section.is_page and section.url:
        return section.url
    if section.slug == "syntax":
        for child in section.children:
            if child.slug == "variables" and child.url:
                return child.url
    pages = ordered_section_pages(section)
    return pages[0].url if pages else None


def top_section_for(root: DocNode, page: DocNode | None) -> DocNode | None:
    """Return the direct child of root containing page."""
    if page is None:
        return None
    for section in root.children:
        if is_ancestor(section, page):
            return section
    return None


def is_ancestor(ancestor: DocNode, target: DocNode | None) -> bool:
    cur = target
    while cur is not None:
        if cur is ancestor:
            return True
        cur = cur.parent
    return False


def page_section_name(page: DocNode) -> str:
    if page.parent is None:
        return page.title
    if page.parent.parent is None:
        return page.title
    if page.children and page.parent.parent.parent is None:
        return page.title
    if page.parent.slug:
        return page.parent.title
    return page.title


def render_nav_group(grp: DocNode, current: DocNode | None) -> str:
    """Render a collapsible sidebar group recursively."""
    sub_pages = ordered_section_pages(grp)
    is_open = is_ancestor(grp, current) or len(sub_pages) <= 4
    open_attr = " open" if is_open else ""

    items: list[str] = []
    if grp.is_page and grp.url:
        aria = ' aria-current="page"' if grp is current else ""
        items.append(
            f'<li><a href="{html.escape(grp.url, quote=True)}"{aria}>'
            f"{html.escape(grp.title)}</a></li>"
        )
    singles, nested = partition_children(grp)
    for child in singles:
        if not child.url:
            continue
        aria = ' aria-current="page"' if child is current else ""
        items.append(
            f'<li><a href="{html.escape(child.url, quote=True)}"{aria}>'
            f"{html.escape(child.title)}</a></li>"
        )

    nested_html = "".join(render_nav_group(sub, current) for sub in nested)
    list_html = f"<ul>{''.join(items)}</ul>" if items else ""

    return (
        f'<details class="nav-group"{open_attr}>'
        f"<summary>"
        f"<span>{html.escape(grp.title)}</span>"
        f"{CHEVRON_ICON}"
        f"</summary>"
        f"{list_html}{nested_html}"
        f"</details>"
    )


def render_nav_list(root: DocNode, current: DocNode | None) -> str:
    active_section = top_section_for(root, current)
    sections_html: list[str] = []

    if active_section and active_section.children:
        singles, grouped = partition_children(active_section)
        flat_items: list[str] = []
        if active_section.is_page and active_section.url:
            aria = ' aria-current="page"' if active_section is current else ""
            flat_items.append(
                f'<li><a href="{html.escape(active_section.url, quote=True)}"{aria}>'
                f"Overview</a></li>"
            )
        for item in singles:
            assert item.url is not None
            aria = ' aria-current="page"' if item is current else ""
            flat_items.append(
                f'<li><a href="{html.escape(item.url, quote=True)}"{aria}>'
                f"{html.escape(item.title)}</a></li>"
            )
        if flat_items:
            sections_html.append(
                '<div class="nav-group nav-flat">'
                f'<div class="nav-heading">{html.escape(active_section.title)}</div>'
                f"<ul>{''.join(flat_items)}</ul>"
                "</div>"
            )
        for grp in grouped:
            sections_html.append(render_nav_group(grp, current))
        return "\n".join(sections_html)

    # Standalone top-level page (e.g. content/libc/_index.md with no subpages yet):
    # show top-level sections so the sidebar stays useful.
    top_items: list[str] = []
    for section in ordered_top_sections(root):
        href = section_entry_url(section)
        if not href:
            continue
        aria = ' aria-current="page"' if is_ancestor(section, current) else ""
        top_items.append(
            f'<li><a href="{html.escape(href, quote=True)}"{aria}>'
            f"{html.escape(section.title)}</a></li>"
        )
    return (
        '<div class="nav-group nav-flat">'
        '<div class="nav-heading">Sections</div>'
        f"<ul>{''.join(top_items)}</ul>"
        "</div>"
    )


def render_spec_rows(nodes: list[DocNode]) -> str:
    rows: list[str] = []
    for node in nodes:
        if not node.url:
            continue
        desc = (
            f'<span class="spec-row-desc">{html.escape(node.description)}</span>'
            if node.description
            else ""
        )
        rows.append(
            f'<li><a class="spec-row" href="{html.escape(node.url, quote=True)}">'
            f'<span class="spec-row-title">{html.escape(node.title)}</span>'
            f"{desc}</a></li>"
        )
    return "".join(rows)


def render_home(root: DocNode) -> str:
    top_sections = ordered_top_sections(root)
    syntax_section = next((s for s in top_sections if s.slug == "syntax"), None)
    extra_sections = [s for s in top_sections if s is not syntax_section]

    sec_num = 1
    body_blocks: list[str] = []

    if syntax_section:
        singles, grouped = partition_children(syntax_section)
        types_group = next((g for g in grouped if g.slug == "types"), None)
        other_groups = [g for g in grouped if g is not types_group]

        if singles:
            body_blocks.append(
                f'  <section id="syntax" class="spec-section">\n'
                f'    <div class="section-head">\n'
                f'      <span class="section-num" aria-hidden="true">{sec_num:02d}</span>\n'
                f"      <h2>{html.escape(syntax_section.title)}</h2>\n"
                f"    </div>\n"
                f'    <ul class="spec-list spec-list-two">{render_spec_rows(singles)}</ul>\n'
                f"  </section>"
            )
            sec_num += 1

        if types_group:
            type_rows: list[str] = []
            for c in types_group.children:
                if not c.url:
                    continue
                sigil = TYPE_BADGES.get(c.slug, "")
                sigil_html = (
                    f'<code class="type-sigil">{html.escape(sigil)}</code>'
                    if sigil
                    else '<span class="type-sigil"></span>'
                )
                desc = (
                    f'<span class="type-row-desc">{html.escape(c.description)}</span>'
                    if c.description
                    else ""
                )
                type_rows.append(
                    f'<li><a class="type-row" href="{html.escape(c.url, quote=True)}">'
                    f'<span class="type-row-name">{html.escape(c.title)}</span>'
                    f"{sigil_html}"
                    f"{desc}</a></li>"
                )
            body_blocks.append(
                f'  <section id="types" class="spec-section">\n'
                f'    <div class="section-head">\n'
                f'      <span class="section-num" aria-hidden="true">{sec_num:02d}</span>\n'
                f"      <h2>{html.escape(types_group.title)}</h2>\n"
                f"    </div>\n"
                f'    <ul class="type-directory">{"".join(type_rows)}</ul>\n'
                f"  </section>"
            )
            sec_num += 1

        if other_groups:
            split_blocks: list[str] = []
            for grp in other_groups:
                grp_pages = ordered_section_pages(grp)
                split_blocks.append(
                    f'<section class="spec-section">'
                    f'<div class="section-head">'
                    f'<span class="section-num" aria-hidden="true">{sec_num:02d}</span>'
                    f"<h2>{html.escape(grp.title)}</h2>"
                    f"</div>"
                    f'<ul class="spec-list">{render_spec_rows(grp_pages)}</ul>'
                    f"</section>"
                )
                sec_num += 1
            body_blocks.append(
                f'  <div class="home-split-grid">\n    {"".join(split_blocks)}\n  </div>'
            )

    for extra in extra_sections:
        extra_pages = ordered_section_pages(extra)
        if not extra_pages:
            continue
        list_cls = "spec-list spec-list-two" if len(extra_pages) >= 4 else "spec-list"
        body_blocks.append(
            f'  <section id="{html.escape(extra.slug, quote=True)}" class="spec-section">\n'
            f'    <div class="section-head">\n'
            f'      <span class="section-num" aria-hidden="true">{sec_num:02d}</span>\n'
            f"      <h2>{html.escape(extra.title)}</h2>\n"
            f"    </div>\n"
            f'    <ul class="{list_cls}">{render_spec_rows(extra_pages)}</ul>\n'
            f"  </section>"
        )
        sec_num += 1

    cta_href = (
        section_entry_url(syntax_section)
        if syntax_section
        else (section_entry_url(top_sections[0]) if top_sections else "/")
    ) or "/"
    escaped_example = html.escape(HERO_CODE_EXAMPLE)
    sections_rendered = "\n\n".join(body_blocks)

    return f"""\
<div class="home">
  <section class="home-masthead">
    <div class="masthead-copy">
      <div class="masthead-brand">
        <span class="nc-logo nc-logo-hero" aria-hidden="true"><img class="logo-for-light" src="/logo-light.svg" alt="" width="40" height="45"><img class="logo-for-dark" src="/logo-dark.svg" alt="" width="40" height="45"></span>
        <div>
          <h1>NC</h1>
          <p class="masthead-sub">Language design specification</p>
        </div>
      </div>
      <div class="home-desc">
        {root.body_html}
      </div>
      <div class="masthead-cta">
        <a class="cta-link" href="{html.escape(cta_href, quote=True)}">Read the specification <span class="cta-arrow" aria-hidden="true">&rarr;</span></a>
      </div>
    </div>

    <div class="masthead-specimen">
      <div class="code-block" data-lang="nc"><pre><code class="language-nc">{escaped_example}</code></pre></div>
    </div>
  </section>

{sections_rendered}
</div>"""


def render_doc(
    root: DocNode,
    page: DocNode,
    prev_page: DocNode | None,
    next_page: DocNode | None,
) -> str:
    # Breadcrumbs
    chain: list[DocNode] = []
    cur: DocNode | None = page
    while cur is not None:
        chain.append(cur)
        cur = cur.parent
    chain.reverse()

    crumbs: list[str] = []
    for idx, crumb in enumerate(chain):
        if idx > 0:
            crumbs.append('<span class="crumb-sep" aria-hidden="true">/</span>')
        if crumb is page:
            crumbs.append(f'<span class="crumb-current">{html.escape(crumb.title)}</span>')
        elif crumb.url:
            crumbs.append(
                f'<a href="{html.escape(crumb.url, quote=True)}">{html.escape(crumb.title)}</a>'
            )
        else:
            crumbs.append(f"<span>{html.escape(crumb.title)}</span>")

    # Right sticky TOC rail (wide screens) + inline collapsible strip (medium/narrow screens)
    inline_toc_html = ""
    rail_toc_html = ""
    if page.headings:
        rail_items = "".join(
            f'<li class="toc-l{lvl}"><a href="#{html.escape(hid, quote=True)}">{html.escape(label)}</a></li>'
            for lvl, hid, label in page.headings
        )
        rail_toc_html = (
            '<aside class="toc-rail" aria-label="On this page">'
            '<div class="toc-rail-sticky">'
            '<div class="toc-heading">On this page</div>'
            f"<ul>{rail_items}</ul>"
            "</div></aside>"
        )

        h2s = [(hid, label) for lvl, hid, label in page.headings if lvl == 2]
        if len(h2s) >= 2:
            links = "".join(
                f'<li><a href="#{html.escape(hid, quote=True)}">{html.escape(label)}</a></li>'
                for hid, label in h2s
            )
            inline_toc_html = (
                '<nav class="page-toc" aria-label="On this page">'
                '<span class="page-toc-label">On this page</span>'
                f"<ul>{links}</ul>"
                "</nav>"
            )

    # Prev / Next pagination cards
    pager_parts: list[str] = []
    if prev_page and prev_page.url:
        prev_sec = html.escape(page_section_name(prev_page))
        pager_parts.append(
            f'<a class="pager-card pager-prev" href="{html.escape(prev_page.url, quote=True)}">'
            f'<span class="pager-dir">&larr; Previous &middot; {prev_sec}</span>'
            f'<span class="pager-title">{html.escape(prev_page.title)}</span>'
            f"</a>"
        )
    if next_page and next_page.url:
        next_sec = html.escape(page_section_name(next_page))
        pager_parts.append(
            f'<a class="pager-card pager-next" href="{html.escape(next_page.url, quote=True)}">'
            f'<span class="pager-dir">{next_sec} &middot; Next &rarr;</span>'
            f'<span class="pager-title">{html.escape(next_page.title)}</span>'
            f"</a>"
        )
    pager_html = (
        f'<nav class="pager" aria-label="Adjacent pages">{"".join(pager_parts)}</nav>'
        if pager_parts
        else ""
    )

    nav_html = render_nav_list(root, page)
    layout_cls = "doc-layout has-toc" if rail_toc_html else "doc-layout"

    return f"""\
<div class="{layout_cls}">
  <aside class="doc-sidebar" aria-label="Documentation">
    <details class="mobile-nav">
      <summary>
        <span class="mobile-nav-title">
          <svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true">
            <line x1="2.5" y1="4.5" x2="13.5" y2="4.5"></line>
            <line x1="2.5" y1="8" x2="13.5" y2="8"></line>
            <line x1="2.5" y1="11.5" x2="13.5" y2="11.5"></line>
          </svg>
          <span>Documentation Menu</span>
        </span>
        {CHEVRON_ICON}
      </summary>
      <nav class="sidebar-inner">{nav_html}</nav>
    </details>
    <nav class="desktop-nav sidebar-inner">{nav_html}</nav>
  </aside>

  <article class="doc-article">
    <header class="article-header">
      <nav class="breadcrumbs" aria-label="Breadcrumb">{"".join(crumbs)}</nav>
      <h1>{html.escape(page.title)}</h1>
    </header>
    {inline_toc_html}
    <div class="prose">
      {page.body_html}
    </div>
    {pager_html}
  </article>

  {rail_toc_html}
</div>"""


def render_header_nav(root: DocNode, current: DocNode | None) -> str:
    parts: list[str] = []
    for section in ordered_top_sections(root):
        href = section_entry_url(section)
        if not href:
            continue
        cls = ' class="is-active"' if is_ancestor(section, current) else ""
        parts.append(
            f'<a href="{html.escape(href, quote=True)}"{cls}>'
            f"{html.escape(section.title)}</a>"
        )
    return "".join(parts)


def generate_logo_variants() -> None:
    """Emit explicit light/dark logo SVGs from favicon.svg so manual theme toggle matches."""
    src = STATIC_DIR / "favicon.svg"
    if not src.exists():
        return
    svg = src.read_text(encoding="utf-8")
    style_pattern = re.compile(r"<style>.*?</style>", flags=re.DOTALL)
    light_svg = style_pattern.sub(
        "<style>.nc-lettering { fill: #1d292f; }</style>", svg, count=1
    )
    dark_svg = style_pattern.sub(
        "<style>.nc-lettering { fill: #eef4f5; }</style>", svg, count=1
    )
    (OUTPUT_DIR / "logo-light.svg").write_text(light_svg, encoding="utf-8")
    (OUTPUT_DIR / "logo-dark.svg").write_text(dark_svg, encoding="utf-8")


def write_search_index(doc_pages: list[DocNode]) -> None:
    entries: list[dict] = []
    for page in doc_pages:
        assert page.url is not None
        entries.append(
            {
                "title": page.title,
                "url": page.url,
                "section": page_section_name(page),
                "description": page.description,
                "headings": [[hid, label] for _, hid, label in page.headings],
                "text": page.plain_text,
            }
        )
    target = OUTPUT_DIR / "search-index.json"
    target.write_text(
        json.dumps(entries, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def render_template(template: str, values: dict[str, str]) -> str:
    out = template
    for key, val in values.items():
        out = out.replace("{{ " + key + " }}", val)
    return out


def write_page(rel_path: str, content: str) -> None:
    target = OUTPUT_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main() -> None:
    if not shutil.which("blackrock"):
        sys.stderr.write("error: `blackrock` CLI not found on PATH.\n")
        sys.exit(1)

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    root = build_tree(CONTENT_DIR)
    doc_pages = ordered_doc_pages(root)
    all_pages = ([root] if root.is_page else []) + doc_pages

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if STATIC_DIR.exists():
        for asset in STATIC_DIR.rglob("*"):
            if asset.is_file():
                rel = asset.relative_to(STATIC_DIR)
                dest = OUTPUT_DIR / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset, dest)
    generate_logo_variants()

    for page in all_pages:
        assert page.url is not None
        is_home = page is root

        if is_home:
            page_title = "NC — Language Design Specification"
            description = page.description or "Design specification for the NC programming language."
            main_html = render_home(root)
            body_class = "page-home"
            out_rel = "index.html"
            header_nav = render_header_nav(root, None)
        else:
            idx = doc_pages.index(page)
            prev_p = doc_pages[idx - 1] if idx > 0 else None
            next_p = doc_pages[idx + 1] if idx + 1 < len(doc_pages) else None
            page_title = f"{page.title} — NC"
            description = page.description or f"{page.title} in NC."
            main_html = render_doc(root, page, prev_p, next_p)
            body_class = "page-doc"
            out_rel = page.url.strip("/") + "/index.html"
            header_nav = render_header_nav(root, page)

        rendered = render_template(
            template,
            {
                "page_title": html.escape(page_title),
                "description": html.escape(description, quote=True),
                "canonical_url": html.escape(BASE_URL + page.url, quote=True),
                "body_class": body_class,
                "header_nav": header_nav,
                "main_html": main_html,
            },
        )
        write_page(out_rel, rendered)

    not_found_html = render_template(
        template,
        {
            "page_title": "Not found — NC",
            "description": "Page not found.",
            "canonical_url": f"{BASE_URL}/404.html",
            "body_class": "page-404",
            "header_nav": render_header_nav(root, None),
            "main_html": (
                '<div class="not-found">'
                '<p class="not-found-code">404</p>'
                "<h1>Page not found</h1>"
                '<p>The specification page you requested does not exist.</p>'
                '<p><a href="/">Return to the specification index &rarr;</a></p>'
                "</div>"
            ),
        },
    )
    write_page("404.html", not_found_html)
    write_search_index(doc_pages)

    print(
        f"Built {len(all_pages)} pages + 404.html + search-index.json "
        f"into {OUTPUT_DIR.relative_to(ROOT)}/"
    )


if __name__ == "__main__":
    main()
