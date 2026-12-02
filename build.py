#!/usr/bin/env python3
"""Static site generator for the NC language documentation.

Uses `blackrock` to parse YAML frontmatter and render Markdown to HTML
fragments, producing plain HTML and CSS with no JavaScript and no external
resources.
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
from typing import Iterable

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
STATIC_DIR = ROOT / "static"
TEMPLATE_PATH = ROOT / "templates" / "page.html"
OUTPUT_DIR = ROOT / "public"
BASE_URL = "https://nc.klado.dev"

CALLOUT_ICONS = {
    "note": (
        '<svg class="callout-icon" viewBox="0 0 16 16" width="15" height="15" '
        'fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
        '<circle cx="8" cy="8" r="6.5"></circle>'
        '<line x1="8" y1="7" x2="8" y2="11.2" stroke-linecap="round"></line>'
        '<circle cx="8" cy="4.8" r="0.65" fill="currentColor" stroke="none"></circle>'
        "</svg>"
    ),
    "caution": (
        '<svg class="callout-icon" viewBox="0 0 16 16" width="15" height="15" '
        'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M8 1.8 14.4 13.5H1.6Z"></path>'
        '<line x1="8" y1="6.2" x2="8" y2="9.6" stroke-linecap="round"></line>'
        '<circle cx="8" cy="11.6" r="0.65" fill="currentColor" stroke="none"></circle>'
        "</svg>"
    ),
}
CALLOUT_ICONS["warning"] = CALLOUT_ICONS["caution"]


@dataclass
class DocNode:
    slug: str
    title: str
    url: str | None
    source: Path | None
    weight: int | None = None
    body_html: str = ""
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
    text = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def first_paragraph_text(fragment: str) -> str:
    match = re.search(r"<p>(.*?)</p>", fragment, flags=re.DOTALL)
    if not match:
        return ""
    text = strip_tags(match.group(1))
    if len(text) > 160:
        text = text[:157].rsplit(" ", 1)[0] + "..."
    return text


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

    # Inject small crisp inline SVG icons into callout titles.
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

    fragment = re.sub(
        r"<table>(.*?)</table>",
        r'<div class="table-wrap"><table>\1</table></div>',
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
    headings: list[tuple[int, str, str]] = []
    description = ""
    if has_body:
        body_html, headings = process_content(rendered)
        description = first_paragraph_text(rendered)

    node = DocNode(
        slug=slug,
        title=title,
        url=node_url,
        source=index_md if index_md.exists() else None,
        weight=weight if isinstance(weight, int) else None,
        body_html=body_html,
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
            p_desc = first_paragraph_text(p_raw)
            p_url = f"{url_prefix}/{entry.stem}/"
            node.children.append(
                DocNode(
                    slug=entry.stem,
                    title=p_title,
                    url=p_url,
                    source=entry,
                    weight=p_weight if isinstance(p_weight, int) else None,
                    body_html=p_html,
                    description=p_desc,
                    headings=p_headings,
                    parent=node,
                )
            )

    node.children.sort(key=lambda n: n.sort_key())
    return node


def top_chapters(root: DocNode) -> list[DocNode]:
    if len(root.children) == 1 and not root.children[0].is_page:
        return root.children[0].children
    return root.children


def iter_pages(node: DocNode) -> Iterable[DocNode]:
    if node.is_page:
        yield node
    for child in node.children:
        yield from iter_pages(child)


def is_ancestor(ancestor: DocNode, target: DocNode | None) -> bool:
    cur = target
    while cur is not None:
        if cur is ancestor:
            return True
        cur = cur.parent
    return False


def render_nav_list(root: DocNode, current: DocNode | None) -> str:
    chapters = top_chapters(root)
    grouped = [c for c in chapters if c.children]
    singles = [c for c in chapters if not c.children and c.url]

    sections: list[str] = []

    for grp in grouped:
        open_attr = " open" if is_ancestor(grp, current) else ""
        items: list[str] = []
        if grp.is_page and grp.url:
            aria = ' aria-current="page"' if grp is current else ""
            items.append(
                f'<li><a href="{html.escape(grp.url, quote=True)}"{aria}>'
                f"{html.escape(grp.title)}</a></li>"
            )
        for child in grp.children:
            if not child.url:
                continue
            aria = ' aria-current="page"' if child is current else ""
            items.append(
                f'<li><a href="{html.escape(child.url, quote=True)}"{aria}>'
                f"{html.escape(child.title)}</a></li>"
            )
        sections.append(
            f'<details class="nav-group"{open_attr}>'
            f"<summary><span>{html.escape(grp.title)}</span></summary>"
            f"<ul>{''.join(items)}</ul>"
            f"</details>"
        )

    single_items: list[str] = []
    for item in singles:
        assert item.url is not None
        aria = ' aria-current="page"' if item is current else ""
        single_items.append(
            f'<li><a href="{html.escape(item.url, quote=True)}"{aria}>'
            f"{html.escape(item.title)}</a></li>"
        )

    sections.append(
        '<div class="nav-group nav-flat">'
        '<div class="nav-heading">Syntax</div>'
        f"<ul>{''.join(single_items)}</ul>"
        "</div>"
    )
    return "\n".join(sections)


def render_home(root: DocNode) -> str:
    chapters = top_chapters(root)
    grouped = [c for c in chapters if c.children]
    singles = [c for c in chapters if not c.children and c.url]

    group_blocks: list[str] = []
    for grp in grouped:
        heading = html.escape(grp.title)
        if len(grp.children) > 4:
            sub_items = "".join(
                f'<li><a class="type-link" href="{html.escape(c.url, quote=True)}">'
                f'<span>{html.escape(c.title)}</span></a></li>'
                for c in grp.children
                if c.url
            )
            body = f'<ul class="type-grid">{sub_items}</ul>'
        else:
            items: list[str] = []
            if grp.is_page and grp.url:
                desc = f'<span class="index-desc">{html.escape(grp.description)}</span>' if grp.description else ""
                items.append(
                    f'<li><a class="index-card" href="{html.escape(grp.url, quote=True)}">'
                    f'<span class="index-card-top"><span>{html.escape(grp.title)}</span>'
                    f'<span class="row-arrow" aria-hidden="true">&rarr;</span></span>{desc}</a></li>'
                )
            for c in grp.children:
                if not c.url:
                    continue
                desc = f'<span class="index-desc">{html.escape(c.description)}</span>' if c.description else ""
                items.append(
                    f'<li><a class="index-card" href="{html.escape(c.url, quote=True)}">'
                    f'<span class="index-card-top"><span>{html.escape(c.title)}</span>'
                    f'<span class="row-arrow" aria-hidden="true">&rarr;</span></span>{desc}</a></li>'
                )
            body = f'<ul class="index-cards index-cards-stack">{"".join(items)}</ul>'

        group_blocks.append(
            f'<section class="index-section">'
            f"<h2>{heading}</h2>"
            f"{body}"
            f"</section>"
        )

    syntax_items_list: list[str] = []
    for c in singles:
        if not c.url:
            continue
        desc = f'<span class="index-desc">{html.escape(c.description)}</span>' if c.description else ""
        syntax_items_list.append(
            f'<li><a class="index-card" href="{html.escape(c.url, quote=True)}">'
            f'<span class="index-card-top"><span>{html.escape(c.title)}</span>'
            f'<span class="row-arrow" aria-hidden="true">&rarr;</span></span>{desc}</a></li>'
        )
    syntax_items = "".join(syntax_items_list)

    return f"""\
<div class="home">
  <section class="home-intro">
    <div class="home-title-row">
      <img src="/favicon.svg" alt="" width="44" height="50">
      <div>
        <h1>NC</h1>
        <p class="home-kicker">Language design specification</p>
      </div>
    </div>
    <div class="home-desc">
      {root.body_html}
    </div>
  </section>

  <div class="home-grid">
    <section class="index-section">
      <h2>Syntax</h2>
      <ul class="index-cards index-cards-three">{syntax_items}</ul>
    </section>

    <div class="home-side-col">
      {"".join(group_blocks)}
    </div>
  </div>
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

    # Right sticky TOC rail (wide screens) + inline strip (medium/narrow screens)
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
            '<div class="nav-heading">On this page</div>'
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

    # Tactile prev / next pagination cards
    pager_parts: list[str] = []
    if prev_page and prev_page.url:
        pager_parts.append(
            f'<a class="pager-card pager-prev" href="{html.escape(prev_page.url, quote=True)}">'
            f'<span class="pager-dir">&larr; Previous</span>'
            f'<span class="pager-title">{html.escape(prev_page.title)}</span>'
            f"</a>"
        )
    if next_page and next_page.url:
        pager_parts.append(
            f'<a class="pager-card pager-next" href="{html.escape(next_page.url, quote=True)}">'
            f'<span class="pager-dir">Next &rarr;</span>'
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
      <summary><span>Navigation</span></summary>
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
    pages = list(iter_pages(root))
    doc_pages = [p for p in pages if p is not root]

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

    for page in pages:
        assert page.url is not None
        is_home = page is root

        if is_home:
            page_title = "NC"
            description = page.description or "Design specification for the NC programming language."
            main_html = render_home(root)
            body_class = "page-home"
            out_rel = "index.html"
        else:
            idx = doc_pages.index(page)
            prev_p = doc_pages[idx - 1] if idx > 0 else None
            next_p = doc_pages[idx + 1] if idx + 1 < len(doc_pages) else None
            page_title = f"{page.title} — NC"
            description = page.description or f"{page.title} in NC."
            main_html = render_doc(root, page, prev_p, next_p)
            body_class = "page-doc"
            out_rel = page.url.strip("/") + "/index.html"

        rendered = render_template(
            template,
            {
                "page_title": html.escape(page_title),
                "description": html.escape(description, quote=True),
                "canonical_url": html.escape(BASE_URL + page.url, quote=True),
                "body_class": body_class,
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
            "main_html": (
                '<div class="not-found">'
                "<h1>404</h1>"
                '<p>Page not found. <a href="/">Return to the index</a>.</p>'
                "</div>"
            ),
        },
    )
    write_page("404.html", not_found_html)

    print(f"Built {len(pages)} pages + 404.html into {OUTPUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
