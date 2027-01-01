"""Sincroniza títulos, menú y numeración HTML con el orden del libro.

La única fuente del orden es `chapters`, en `_capitulos.yml`. A partir de
ella, synchronize():
    1. asigna un prefijo a cada capítulo: (6,), (7,)...
    2. asigna un prefijo a cada página de sección según el encabezado que la
       enlaza: (16, 2, 1)...
    3. escribe títulos y desplazamientos en el YAML de esas páginas.
    4. actualiza los rótulos de `contenidos/index.qmd` y el menú de `_quarto.yml`.
"""

from __future__ import annotations

import re
from collections import deque
from pathlib import Path

import yaml

from project import ROOT

Prefix = tuple[int, ...]
Document = tuple[dict, str]  # metadatos YAML y cuerpo de la página

MAX_DEPTH = 6

# Páginas del libro que no son capítulos, con su rótulo en el menú.
FRONT_PAGES = {"index.qmd": "Portada", "acerca.qmd": "Sobre MGP"}

FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---[^\n]*\n", re.S)
CODE_FENCE_RE = re.compile(r"^\s*(```|~~~)")
HEADING_RE = re.compile(r"^(#{2,6}) ")
QMD_LINK_RE = re.compile(r"\]\(([^)\s]+\.qmd)(?:#[^)]*)?\)")
NUMBERED_TITLE_RE = re.compile(r"^# (\d+(?:\.\d+)+)\s+(.+)$", re.M)
NUMBERED_HEADING_RE = re.compile(r"^(#{2,6}) \d+(?:\.\d+)+\.?\s+", re.M)

# En contenidos/index.qmd: "### Capítulo N. ..." seguido de su primer enlace.
INDEX_CHAPTER_RE = re.compile(
    r"^(### )(Capítulo \d+\.[^\n]*)(\n\n- \[[^\]]+\]\(([^)]+)\))", re.M
)
# En contenidos/index.qmd: "[16.2.1 Título](página.qmd)".
INDEX_SECTION_RE = re.compile(r"\[\d+(?:\.\d+)+ ([^\]]+)\]\(([^)]+)\)")


# --- Lectura y escritura ---------------------------------------------------


def read_document(path: Path) -> Document:
    source = path.read_text(encoding="utf-8")
    match = FRONT_MATTER_RE.match(source)
    if not match:
        raise ValueError(f"Falta encabezado YAML en {path}")
    return yaml.safe_load(match[1]) or {}, source[match.end():]


def write_if_changed(path: Path, content: str) -> None:
    if path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8", newline="\n")


def dump_yaml(data: dict) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000)


def dotted(prefix: Prefix) -> str:
    """(16, 2, 1) -> "16.2.1"."""
    return ".".join(map(str, prefix))


# --- Descubrimiento de capítulos y páginas de sección ----------------------


def chapter_order(entries: list):
    """Recorre las partes del libro y entrega sus capítulos en orden."""
    for entry in entries:
        if isinstance(entry, dict):
            yield from chapter_order(entry.get("chapters", []))
        elif entry not in FRONT_PAGES:
            yield entry


def linked_documents(root: Path, chapters: set[str]) -> dict[str, Document]:
    """Reúne las páginas de sección: las que no son capítulos y se numeran.

    Son las marcadas con `mgp-linked-section: true` y las que todavía llevan un
    número escrito en el título, que se retira aquí.
    """
    documents = {}
    for path in root.rglob("*.qmd"):
        relative = path.relative_to(root)
        if relative.parts[0] == "archive" or any(part.startswith((".", "_")) for part in relative.parts):
            continue
        if relative.as_posix() in chapters:
            continue
        try:
            meta, body = read_document(path)
        except ValueError:
            continue
        heading = NUMBERED_TITLE_RE.search(body)
        if not heading and not meta.get("mgp-linked-section"):
            continue
        if heading:
            meta["title"] = re.sub(r"\s*\{.*?\}\s*$", "", heading[2])
            body = body[:heading.start()] + body[heading.end():]
        meta["mgp-linked-section"] = True
        documents[relative.as_posix()] = (meta, body)
    return documents


def linked_groups(root: Path, relative: str, body: str, candidates) -> dict[Prefix, list[str]]:
    """Agrupa páginas de sección por el encabezado que contiene sus enlaces."""
    counters = [0] * 5  # uno por cada nivel, de ## a ######
    current: Prefix = ()
    groups: dict[Prefix, list[str]] = {}
    in_code = False
    for line in body.splitlines():
        if CODE_FENCE_RE.match(line):
            in_code = not in_code
        if in_code:
            continue
        heading = HEADING_RE.match(line)
        if heading:
            level = len(heading[1]) - 2
            counters[level] += 1
            counters[level + 1:] = [0] * (4 - level)
            current = tuple(counters[:level + 1])
        for link in QMD_LINK_RE.findall(line):
            target = (root / relative).parent.joinpath(link).resolve()
            try:
                target = target.relative_to(root.resolve()).as_posix()
            except ValueError:  # el enlace sale del proyecto
                continue
            if target in candidates:
                group = groups.setdefault(current, [])
                if target not in group:
                    group.append(target)
    return groups


# --- Numeración ------------------------------------------------------------


def number_pages(
    root: Path, chapters: list[str], documents: dict[str, Document]
) -> dict[str, Prefix]:
    """Asigna un prefijo a cada capítulo y, desde ellos, a cada sección enlazada."""
    prefixes: dict[str, Prefix] = {relative: (n,) for n, relative in enumerate(chapters, 1)}
    pending = deque(chapters)
    while pending:
        relative = pending.popleft()
        _, body = documents.get(relative) or read_document(root / relative)
        for heading, targets in linked_groups(root, relative, body, documents).items():
            for index, target in enumerate(targets, 1):
                if target in prefixes:
                    continue
                # Si el encabezado enlaza varias páginas, se numeran por su orden.
                position = (index,) if len(targets) > 1 else ()
                prefixes[target] = prefixes[relative] + heading + position
                pending.append(target)

    return prefixes


def html_options(meta: dict) -> dict:
    """Devuelve `format.html` como diccionario editable y lo crea si falta."""
    formats = meta.setdefault("format", {})
    if not isinstance(formats, dict):
        formats = {formats: "default"} if isinstance(formats, str) else {}
        meta["format"] = formats
    if not isinstance(formats.get("html"), dict):
        formats["html"] = {}
    return formats["html"]


def number_document(
    root: Path, relative: str, prefix: Prefix, meta: dict, body: str, chapter: bool = False
) -> str:
    """Escribe la numeración de una página y devuelve su rótulo visible."""
    title = meta.get("title")
    if title is None:
        heading = re.search(r"^# (.+)\n", body, re.M)
        if not heading:
            raise ValueError(f"Falta título en {relative}")
        title = heading[1]
        body = body[:heading.start()] + body[heading.end():]
    title = re.sub(r"^Capítulo \d+\.\s*", "", title)
    label = f"Capítulo {prefix[0]}. {title}" if chapter else f"{dotted(prefix)} {title}"

    meta["title"] = title
    meta["number-sections"] = True
    meta["number-depth"] = MAX_DEPTH
    html = html_options(meta)
    html["title"] = label
    html["number-offset"] = [value - 1 for value in prefix] + [0] * (MAX_DEPTH - len(prefix))
    meta.pop("mgp-chapter-number", None)
    meta["mgp-number-prefix"] = dotted(prefix)

    # Los números escritos a mano en los encabezados duplicarían los generados.
    body = NUMBERED_HEADING_RE.sub(r"\1 ", body)
    write_if_changed(root / relative, "---\n" + dump_yaml(meta) + "---\n" + body)
    return label


def clear_numbering(root: Path, relative: str, meta: dict, body: str) -> None:
    """Publica sin número una página de sección que no cuelga de un capítulo."""
    html = html_options(meta)
    html.pop("title", None)
    html.pop("number-offset", None)
    if not html:
        meta["format"].pop("html")
    if not meta["format"]:
        meta.pop("format")
    meta["number-sections"] = False
    meta.pop("number-depth", None)
    meta.pop("mgp-number-prefix", None)
    write_if_changed(root / relative, "---\n" + dump_yaml(meta) + "---\n" + body)


# --- Índice publicado y menú -----------------------------------------------


def update_published_index(root: Path, labels: dict[str, str], prefixes: dict[str, Prefix]) -> None:
    """Deriva los rótulos de contenidos/index.qmd de las páginas que enlazan."""
    index_path = root / "contenidos/index.qmd"
    if not index_path.exists():
        return

    def target_key(link: str) -> str:
        return (index_path.parent / link).resolve().relative_to(root.resolve()).as_posix()

    def chapter_label(match: re.Match[str]) -> str:
        marker, old_label, first_link, link = match.groups()
        return marker + labels.get(target_key(link), old_label) + first_link

    def section_label(match: re.Match[str]) -> str:
        title, link = match.groups()
        prefix = prefixes.get(target_key(link))
        number = dotted(prefix) + " " if prefix else ""
        return f"[{number}{title}]({link})"

    source = index_path.read_text(encoding="utf-8")
    source = INDEX_CHAPTER_RE.sub(chapter_label, source)
    source = INDEX_SECTION_RE.sub(section_label, source)
    write_if_changed(index_path, source)


def navigation(root: Path, entries: list, labels: dict[str, str]) -> list[dict]:
    """Construye el menú lateral con la misma jerarquía del libro."""
    result = []
    for entry in entries:
        if isinstance(entry, dict):
            _, body = read_document(root / entry["part"])
            heading = re.search(r"^# (.+?)(?: \{.*?\})?\s*$", body, re.M)
            result.append({
                "section": heading[1],
                "href": entry["part"],
                "contents": navigation(root, entry["chapters"], labels),
            })
        else:
            text = labels[entry] if entry in labels else FRONT_PAGES[entry]
            result.append({"text": text, "href": entry})
    return result


def update_sidebar(root: Path, entries: list, labels: dict[str, str]) -> None:
    config_path = root / "_quarto.yml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if "sidebar" not in config["website"]:  # el sitio usa solo el menú superior
        return
    config["website"]["sidebar"]["contents"] = navigation(root, entries, labels)
    write_if_changed(config_path, dump_yaml(config))


def synchronize(root: Path = ROOT) -> None:
    book = yaml.safe_load((root / "_capitulos.yml").read_text(encoding="utf-8"))
    chapters = list(chapter_order(book["chapters"]))
    if len(chapters) != len(set(chapters)):
        raise ValueError("Un capítulo aparece más de una vez en el índice del libro")

    documents = linked_documents(root, set(chapters))
    prefixes = number_pages(root, chapters, documents)

    labels = {}
    for relative, prefix in prefixes.items():
        is_chapter = relative not in documents
        meta, body = documents.get(relative) or read_document(root / relative)
        label = number_document(root, relative, prefix, meta, body, chapter=is_chapter)
        if is_chapter:
            labels[relative] = label

    for relative in sorted(set(documents) - set(prefixes)):
        clear_numbering(root, relative, *documents[relative])

    update_published_index(root, labels, prefixes)
    update_sidebar(root, book["chapters"], labels)
    print(f"Numeración sincronizada: {len(chapters)} capítulos y {len(documents)} páginas de sección.")


if __name__ == "__main__":
    synchronize()
