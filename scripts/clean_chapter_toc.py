"""Retira del índice HTML los encabezados auxiliares de numeración.

`filters/chapter-numbering.lua` añade encabezados ocultos (#mgp-chapter-N) para
que Quarto numere bien las secciones. Este script, que se ejecuta después de cada
render, quita sus entradas del índice lateral y conserva las secciones reales.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from project import ROOT

TOC_RE = re.compile(r"<nav\b[^>]*\bid=[\"']TOC[\"'][^>]*>.*?</nav>", re.S)

# Elementos HTML que no tienen etiqueta de cierre.
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

# Atributos que delatan un enlace a un encabezado auxiliar.
MARKER_ATTRIBUTES = (
    ("href", "#mgp-chapter"),
    ("data-scroll-target", "#mgp-chapter"),
    ("id", "toc-mgp-chapter"),
)


@dataclass
class Node:
    """Elemento HTML, descrito por sus posiciones en el texto original.

    <li>contenido</li>
    ^   ^        ^    ^
    |   open_end |    end
    start        close_start
    """

    tag: str
    start: int
    open_end: int
    close_start: int = 0
    end: int = 0
    children: list[Node] = field(default_factory=list)
    in_toc: bool = False
    is_marker: bool = False  # entrada del índice que debe retirarse


class TocParser(HTMLParser):
    """Construye el árbol del índice y marca las entradas auxiliares."""

    def __init__(self, source: str):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.line_starts = [0] + [i + 1 for i, char in enumerate(source) if char == "\n"]
        self.root = Node("root", 0, 0, len(source), len(source))
        self.stack = [self.root]

    def position(self) -> int:
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        start = self.position()
        node = Node(tag, start, start + len(self.get_starttag_text()))
        node.in_toc = self.stack[-1].in_toc or (tag == "nav" and attrs.get("id") == "TOC")
        self.stack[-1].children.append(node)
        if node.in_toc and tag == "a" and is_marker_link(attrs):
            self.mark_enclosing_item()
        if tag in VOID_TAGS:
            node.close_start = node.end = node.open_end
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            node = self.stack.pop()
            node.close_start = node.end = node.open_end

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                node = self.stack[i]
                node.close_start = self.position()
                node.end = self.source.index(">", node.close_start) + 1
                self.stack = self.stack[:i]
                break

    def mark_enclosing_item(self) -> None:
        for ancestor in reversed(self.stack):
            if ancestor.tag == "li":
                ancestor.is_marker = True
                break


def is_marker_link(attrs: dict[str, str]) -> bool:
    return any(attrs.get(name, "").startswith(prefix) for name, prefix in MARKER_ATTRIBUTES)


def render_contents(node: Node, source: str) -> str:
    """Reproduce el interior de un elemento, sin las entradas marcadas."""
    parts = []
    cursor = node.open_end
    for child in node.children:
        parts.append(source[cursor:child.start])
        parts.append(render_node(child, source))
        cursor = child.end
    parts.append(source[cursor:node.close_start])
    return "".join(parts)


def render_node(node: Node, source: str) -> str:
    if node.is_marker:
        # Si Quarto anida secciones reales debajo, las eleva en el índice.
        nested_lists = (child for child in node.children if child.tag in {"ul", "ol"})
        return "".join(render_contents(child, source) for child in nested_lists)
    opening = source[node.start:node.open_end]
    closing = source[node.close_start:node.end]
    return opening + render_contents(node, source) + closing


def clean_toc(document: str) -> str:
    """Devuelve la página con el índice depurado; el resto no se modifica."""
    match = TOC_RE.search(document)
    if not match:
        return document
    toc = match[0]
    parser = TocParser(toc)
    parser.feed(toc)
    return document[:match.start()] + render_contents(parser.root, toc) + document[match.end():]


def main() -> None:
    output = Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site"))
    if not output.is_absolute():
        output = ROOT / output
    changed = 0
    for path in output.rglob("*.html"):
        source = path.read_text(encoding="utf-8")
        if "toc-mgp-chapter" not in source:
            continue
        cleaned = clean_toc(source)
        if cleaned != source:
            path.write_text(cleaned, encoding="utf-8", newline="\n")
            changed += 1
    print(f"Índices de capítulo depurados: {changed} páginas.")


if __name__ == "__main__":
    main()
