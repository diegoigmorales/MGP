#!/usr/bin/env python3
"""Importó los fragmentos LaTeX de PAES M1 Invierno 2027 a páginas Quarto.

La importación ya se hizo y las páginas `pregunta-NN.qmd` se corrigieron después
a mano: hoy esas páginas son la fuente. Repetir la conversión perdería las
correcciones, así que el script se detiene si las páginas existen.

Uso:
    python scripts/convert_paes_invierno_2027.py              crea las páginas
    python scripts/convert_paes_invierno_2027.py --overwrite  reemplaza las existentes
"""

from __future__ import annotations

import argparse
import re
import textwrap

from build_registry import KNOWLEDGE_TAG_RE, discover, next_tag
from project import ROOT

QUESTIONS = ROOT / "contenidos" / "paes" / "m1" / "admision-2027-invierno"
QUESTION_COUNT = 65

COMMAND_RE = re.compile(
    r"\\SI\{(?P<si_value>[^{}]*)\}(?:\[(?P<si_prefix>[^]]*)\])?\{(?P<si_unit>[^{}]*)\}"
    r"|\\num\{(?P<num>[^{}]*)\}"
    r"|\\si\{(?P<unit>[^{}]*)\}"
    r"|\\ang\{(?P<angle>[^{}]*)\}"
)
ITEM_RE = re.compile(r"\s*\\item\s+(.*)")

# Línea LaTeX que abre o cierra un entorno -> líneas Markdown equivalentes.
ENVIRONMENT_LINES = {
    r"\end{enumerate}": [":::", ""],
    r"\begin{itemize}": [""],
    r"\end{itemize}": [""],
    r"\begin{center}": ["", "::: {.text-center}"],
    r"\end{center}": [":::", ""],
}


def is_math_at(line: str, position: int, initial: bool) -> bool:
    """Indica si una posición de la línea está dentro de una fórmula.

    `initial` es el estado al comenzar la línea, heredado de la anterior.
    """
    state = initial
    i = 0
    while i < position:
        if line.startswith((r"\[", r"\("), i):
            state = True
            i += 2
        elif line.startswith((r"\]", r"\)"), i):
            state = False
            i += 2
        elif line[i] == "$" and (i == 0 or line[i - 1] != "\\"):
            state = not state
            i += 2 if line.startswith("$$", i) else 1
        else:
            i += 1
    return state


def format_unit(unit: str) -> str:
    if not unit or unit == r"\%" or r"\pi" in unit:
        return unit
    return rf"\mathrm{{{unit}}}"


def format_command(match: re.Match[str]) -> str:
    r"""Traduce \num, \ang, \si o \SI a TeX estándar."""
    if match["num"] is not None:
        return match["num"]
    if match["angle"] is not None:
        return rf"{match['angle']}^\circ"
    if match["unit"] is not None:
        return format_unit(match["unit"])

    value, prefix = match["si_value"], match["si_prefix"] or ""
    unit = format_unit(match["si_unit"])
    separator = r"\," if unit else ""
    return f"{prefix}{value}{separator}{unit}"


def replace_commands(line: str, starts_in_math: bool) -> str:
    """Reemplaza los comandos de siunitx y añade `$` si están fuera de fórmulas."""

    def replacement(match: re.Match[str]) -> str:
        expression = format_command(match)
        if is_math_at(line, match.start(), starts_in_math):
            return expression
        return f"${expression}$"

    return COMMAND_RE.sub(replacement, line)


def convert_body(source: str) -> list[str]:
    """Convierte el entorno `problem` de LaTeX a líneas Markdown."""
    body = re.sub(r"^\s*\\begin\{problem\}\s*", "", source)
    body = re.sub(r"\s*\\end\{problem\}\s*$", "", body)
    body = textwrap.dedent(body).strip()

    converted: list[str] = []
    item_marker = "-"
    in_math = False
    for original_line in body.splitlines():
        stripped = original_line.strip()
        if stripped.startswith(r"\begin{enumerate}"):
            item_marker = "1."
            converted.extend(["", "::: {.answer-options}"])
            continue
        if stripped in ENVIRONMENT_LINES:
            if "center" not in stripped:
                item_marker = "-"
            converted.extend(ENVIRONMENT_LINES[stripped])
            continue

        line = stripped if original_line.startswith("    ") else original_line
        item = ITEM_RE.match(line)
        if item:
            line = f"{item_marker} {item.group(1)}"
        if stripped in {r"\[", r"\]"}:
            line = "$$"

        converted.append(replace_commands(line, in_math).rstrip())
        in_math = is_math_at(original_line, len(original_line), in_math)
    return converted


def convert_question(source: str, number: int, tag: str) -> str:
    """Construye la página Quarto completa de una pregunta."""
    header = [
        "---",
        f'title: "Pregunta {number} · PAES M1 Invierno — Admisión 2027"',
        f"paes-question: {number}",
        f'knowledge-tag: "{tag}"',
        "---",
        "",
        "",
    ]
    return "\n".join(header + convert_body(source) + [""])


def main() -> int:
    parser = argparse.ArgumentParser(description="Importa las preguntas LaTeX a Quarto.")
    parser.add_argument(
        "--overwrite", action="store_true",
        help="reemplaza las páginas existentes y pierde sus correcciones manuales",
    )
    args = parser.parse_args()

    sources = sorted(QUESTIONS.glob("pregunta-*.tex"))
    if len(sources) != QUESTION_COUNT:
        raise SystemExit(f"Se esperaban {QUESTION_COUNT} archivos TeX y se encontraron {len(sources)}")

    existing = [path for path in sources if path.with_suffix(".qmd").exists()]
    if existing and not args.overwrite:
        raise SystemExit(
            f"Ya existen {len(existing)} páginas QMD, corregidas después de importarlas. "
            "Usa --overwrite solo si quieres reemplazarlas."
        )

    objects, errors = discover()
    if errors:
        raise SystemExit("\n".join(errors))
    used = {obj["tag"] for obj in objects}

    for number, source in enumerate(sources, 1):
        destination = source.with_suffix(".qmd")
        previous = None
        if destination.exists():
            previous = KNOWLEDGE_TAG_RE.search(destination.read_text(encoding="utf-8"))
        tag = previous.group(1) if previous else next_tag(used)
        used.add(tag)
        page = convert_question(source.read_text(encoding="utf-8"), number, tag)
        destination.write_text(page, encoding="utf-8")

    print(f"Conversión terminada: {QUESTION_COUNT} preguntas QMD.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
