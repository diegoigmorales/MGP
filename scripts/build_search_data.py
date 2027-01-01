"""Reúne los datos del buscador en assets/datos.js.

Lee las preguntas PAES, los capítulos de `_capitulos.yml` y los conceptos de
`_generated/registry.json`. Se ejecuta antes de cada compilación, después de
build_registry.py. Si a una pregunta le falta un dato, avisa y no escribe nada.
"""

from __future__ import annotations

import json
import posixpath
import re
import sys

import yaml

from project import ROOT

OUTPUT = ROOT / "assets/datos.js"

COLLECTIONS = {
    "M1 Invierno": "contenidos/paes/m1/admision-2027-invierno",
    "M1 Regular": "contenidos/paes/m1/admision-2027-regular",
    "M2 Invierno": "contenidos/paes/m2/admision-2027-invierno",
    "M2 Regular": "contenidos/paes/m2/admision-2027-regular",
}

# Carpeta del capítulo -> eje donde se muestra.
AXES = {
    "numeros": "Números",
    "algebra": "Álgebra y funciones",
    "geometria": "Geometría",
    "probabilidad": "Probabilidad y estadística",
    "estadistica": "Probabilidad y estadística",
}

# Curso -> ancla de sus objetivos en contenidos/curriculum/objetivos.qmd.
COURSES = {
    "4.º": ("4.º básico", "oa-cuarto-basico"),
    "5.º": ("5.º básico", "oa-quinto-basico"),
    "6.º": ("6.º básico", "oa-sexto-basico"),
    "7.º": ("7.º básico", "oa-septimo-basico"),
    "8.º": ("8.º básico", "oa-octavo-basico"),
    "1.º medio": ("1.º medio", "oa-primero-medio"),
    "2.º medio": ("2.º medio", "oa-segundo-medio"),
}

FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---[^\n]*\n", re.S)
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)#\s]+)\.qmd(#[^)\s]*)?\)")


def read_page(path):
    """Devuelve los metadatos y el texto completo de una página."""
    source = path.read_text(encoding="utf-8")
    match = FRONT_MATTER_RE.match(source)
    return (yaml.safe_load(match[1]) or {}) if match else {}, source


def field(source: str, label: str) -> str:
    """Lee `- **Etiqueta:** valor.` del análisis de una pregunta."""
    match = re.search(rf"^- \*\*{re.escape(label)}:\*\*\s*(.+?)\s*$", source, re.M)
    return match[1].rstrip(".") if match else ""


def split_words(text: str) -> list[str]:
    return [word.strip() for word in text.replace("$", "").split(",") if word.strip()]


def objective(text: str) -> dict:
    """Convierte "7.º, OA 4" en su rótulo y su enlace al currículo."""
    course, number = (part.strip() for part in text.split(",", 1))
    label, anchor = COURSES[course]
    # El ancla de cada objetivo la pone filters/objetivos.lua.
    target = f"{anchor}-{number.removeprefix('OA ')}"
    return {"t": f"{label}, {number}", "u": f"contenidos/curriculum/objetivos.html#{target}"}


def read_questions(errors: list[str]) -> list[dict]:
    questions = []
    for name, folder in COLLECTIONS.items():
        extra_path = ROOT / folder / "_enlaces.yml"
        extra = yaml.safe_load(extra_path.read_text(encoding="utf-8")) if extra_path.exists() else {}
        for path in sorted((ROOT / folder).glob("pregunta-*.qmd")):
            meta, source = read_page(path)
            number = int(meta["paes-question"])
            words, _, goal = extra.get(number, "").partition("|")
            keywords = field(source, "Palabras clave") or words
            theory = [
                [text, posixpath.normpath(posixpath.join(folder, target)) + ".html" + (anchor or "")]
                for text, target, anchor in LINK_RE.findall(field(source, "Teoría necesaria"))
            ]
            question = {
                "p": name,
                "n": number,
                "u": f"{folder}/{path.stem}.html",
                "e": field(source, "Eje"),
                "c": field(source, "Contenido"),
                "h": field(source, "Habilidad principal"),
                "k": split_words(keywords),
                "t": theory,
                "o": objective(goal) if goal.strip() else None,
            }
            for key, label in (("e", "Eje"), ("c", "Contenido"), ("h", "Habilidad principal")):
                if not question[key]:
                    errors.append(f"{folder}/{path.name}: falta {label}")
            questions.append(question)
    return questions


def chapter_paths(entries: list):
    for entry in entries:
        if isinstance(entry, dict):
            yield from chapter_paths(entry.get("chapters", []))
        elif entry.startswith("contenidos/libro/"):
            yield entry


def read_chapters() -> list[dict]:
    book = yaml.safe_load((ROOT / "_capitulos.yml").read_text(encoding="utf-8"))
    chapters = []
    for relative in chapter_paths(book["chapters"]):
        meta, _ = read_page(ROOT / relative)
        axis = AXES[relative.split("/")[2]]
        chapters.append({"t": meta["title"], "e": axis, "u": relative.removesuffix(".qmd") + ".html"})
    return chapters


def read_concepts(chapters: list[dict]) -> list[dict]:
    """Toma los objetos de los capítulos, sin sus ejemplos."""
    titles = {chapter["u"]: chapter["t"] for chapter in chapters}
    registry = json.loads((ROOT / "_generated/registry.json").read_text(encoding="utf-8"))
    concepts = []
    for obj in registry["objects"]:
        page = obj["source"].removesuffix(".qmd") + ".html"
        if page in titles and obj["type"] not in {"ejemplo", "entorno"}:
            concepts.append({"t": obj["title"], "c": titles[page], "u": f"{page}#tag-{obj['tag']}"})
    return concepts


def main() -> int:
    errors: list[str] = []
    questions = read_questions(errors)
    if errors:
        print("\n".join(f"ERROR: {message}" for message in errors), file=sys.stderr)
        return 1
    chapters = read_chapters()
    concepts = read_concepts(chapters)

    data = {"preguntas": questions, "capitulos": chapters, "conceptos": concepts}
    content = (
        "/* Generado por scripts/build_search_data.py: no editar a mano. */\n"
        "window.MGP = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )
    OUTPUT.parent.mkdir(exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    print(f"Buscador: {len(questions)} preguntas, {len(chapters)} capítulos y {len(concepts)} conceptos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
