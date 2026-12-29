#!/usr/bin/env python3
"""Normaliza y valida la notación matemática compartida por QMD y TeX.

Uso:
    python scripts/math_notation.py           enumera los archivos por normalizar
    python scripts/math_notation.py --write   los reescribe
    python scripts/math_notation.py --check   valida; falla si hay errores

Las reglas se explican en docs/convenciones-notacion-matematica.md.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from project import ROOT, line_number, source_files

# --- Distribuciones de probabilidad ----------------------------------------

DISTRIBUTION_NAMES = (
    "Bernoulli", "Binomial", "Exponencial", "Geométrica", "Hipergeométrica",
    "Multinomial", "Poisson", "Uniforme",
)
# Los nombres largos van primero para que ninguno quede tapado por otro más corto.
DISTRIBUTION_NAME_PATTERN = "|".join(
    sorted(map(re.escape, DISTRIBUTION_NAMES), key=len, reverse=True)
)
# Paréntesis de argumentos: distingue N(0,1) de la unidad newton.
ARGUMENTS_AHEAD = r"(?=\s*(?:\\left)?\()"

# --- Números, unidades y macros --------------------------------------------

# Solo tokens numéricos completos: nunca interpretar comas de listas como decimales.
NUMBER = re.compile(
    r"(?<![\w.])(?:\d+(?:\\,\d{3})*(?:(?:\.|\{,\})\d+(?:\\,\d{3})*)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?(?!\d|\.\d)"
)
NUMBER_AFTER_COMMAND = re.compile(
    r"(\\[A-Za-z]+)([0-9]+(?:\\,[0-9]{3})*(?:\.[0-9]+(?:\\,[0-9]{3})*)?)"
)
UNIT_FACTOR = re.compile(r"([A-Za-z]+)(?:\^(?:\{(-?\d+)\}|(-?\d+)))?")

# Macros locales antiguas -> cantidad de argumentos y TeX estándar equivalente.
CUSTOM_MACROS = {
    "numero": (1, lambda number: number),
    "unidad": (1, lambda unit: rf"\mathrm{{{unit}}}"),
    "cantidad": (2, lambda number, unit: rf"{number}\,\mathrm{{{unit}}}"),
    "porcentaje": (1, lambda number: rf"{number}\,\%"),
    "pesos": (1, lambda number: rf"\${number}"),
}
CUSTOM_MACRO_PATTERN = rf"\\({'|'.join(CUSTOM_MACROS)})\{{"

# --- Estructura de los QMD -------------------------------------------------

# Metadatos, bloques de código y código en línea: se conservan intactos.
PROTECTED = re.compile(
    r"\A---\n.*?\n---(?:\n|$)|^([`~]{3,})[^\n]*\n.*?^\1[^\n]*(?:\n|$)|`[^`\n]+`",
    re.MULTILINE | re.DOTALL,
)
FORMULA = re.compile(
    r"(?<!\\)(?P<delimiter>\$\$|\$)(?P<body>.*?)(?<!\\)(?P=delimiter)", re.DOTALL
)

# --- Reglas de validación: patrón prohibido -> mensaje ---------------------

SHARED_RULES = {
    CUSTOM_MACRO_PATTERN: "no use macros locales no solicitadas",
    (
        rf"\\mathcal\s*\{{?N\}}?|\\mathrm\{{(?:{DISTRIBUTION_NAME_PATTERN}|Normal)\}}"
        rf"|\\mathrm\{{N\}}{ARGUMENTS_AHEAD}"
    ): "use \\operatorname para distribuciones",
}
QMD_RULES = {
    r"\\\(|\\\)": "use $...$ para matemática en línea",
    r"\\\[|\\\]": "use $$...$$ para matemática desplegada",
    **SHARED_RULES,
}
TEX_RULES = {
    r"\\(?:SI|si|num|qty|unit)\{": "use LaTeX estándar explícito",
    r"\\usepackage(?:\[[^]]*\])?\{siunitx\}": "siunitx no está permitido",
    **SHARED_RULES,
}


# --- Transformaciones ------------------------------------------------------


def format_number(raw: str) -> str:
    """Punto decimal y grupos finos desde cinco cifras, sin perder ceros."""
    raw = raw.replace(r"\,", "").replace("{,}", ".").strip()
    scientific = re.fullmatch(r"(.+?)[eE]([+-]?\d+)", raw)
    if scientific:
        return format_number(scientific[1]) + rf"\cdot10^{{{int(scientific[2])}}}"
    integer, dot, decimal = raw.partition(".")
    sign = ""
    if integer.startswith(("-", "+")):
        sign, integer = integer[0], integer[1:]
    integer = integer or "0"
    if len(integer) >= 5:
        integer = re.sub(r"(?<=\d)(?=(?:\d{3})+$)", lambda _: r"\,", integer)
    return sign + integer + ("." + decimal if dot else "")


def read_group(source: str, start: int) -> tuple[str, int] | None:
    """Lee un grupo `{...}`, con llaves anidadas; devuelve contenido y final."""
    if start >= len(source) or source[start] != "{":
        return None
    depth = 0
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start + 1:index], index + 1
    return None


def expand_custom_macros(text: str) -> str:
    """Retira las macros locales antiguas y deja TeX estándar explícito."""
    while match := re.search(CUSTOM_MACRO_PATTERN, text):
        arity, template = CUSTOM_MACROS[match.group(1)]
        cursor = match.end() - 1
        arguments: list[str] = []
        for _ in range(arity):
            group = read_group(text, cursor)
            if group is None:  # macro incompleta: no se modifica
                return text
            argument, cursor = group
            arguments.append(argument)
        text = text[:match.start()] + template(*arguments) + text[cursor:]
    return text


def normalize_distributions(body: str) -> str:
    """Escribe distribuciones con operatorname sin introducir macros propias."""
    normal = r"\\operatorname{N}"
    body = re.sub(r"\\mathcal\s*\{?N\}?", normal, body)
    body = re.sub(r"\\mathrm\{Normal\}", normal, body)
    body = re.sub(
        rf"\\mathrm\{{({DISTRIBUTION_NAME_PATTERN})\}}", r"\\operatorname{\1}", body
    )
    body = re.sub(r"\\mathrm\{N\}" + ARGUMENTS_AHEAD, normal, body)
    body = re.sub(r"\\operatorname\{Normal\}", normal, body)

    # Nombres sin comando después de \sim: X \sim Binomial(n, p).
    body = re.sub(rf"(\\sim\s*)(?:Normal|N){ARGUMENTS_AHEAD}", rf"\1{normal}", body)
    return re.sub(
        rf"(\\sim\s*)({DISTRIBUTION_NAME_PATTERN}){ARGUMENTS_AHEAD}",
        r"\1\\operatorname{\2}",
        body,
    )


def normalize_unit(raw: str) -> str:
    """Cocientes de símbolos en redonda -> producto con potencias negativas."""
    parts = raw.split("/")
    if len(parts) != 2:
        return raw
    result = []
    for part, sign in zip(parts, (1, -1)):
        factors = list(UNIT_FACTOR.finditer(part))
        rest = UNIT_FACTOR.sub("", part).replace(r"\,", "").strip()
        if not factors or rest:
            return raw
        for symbol, braced_power, plain_power in (factor.groups() for factor in factors):
            power = sign * int(braced_power or plain_power or 1)
            result.append(symbol + (rf"^{{{power}}}" if power != 1 else ""))
    return r"\,".join(result)


def normalize_math(body: str) -> str:
    """Normaliza el contenido de una fórmula, sin sus delimitadores."""
    body = normalize_distributions(expand_custom_macros(body))

    # Números: signo menos, punto decimal, grupos y notación científica.
    body = body.replace("−", "-").replace("{,}", ".")
    body = NUMBER_AFTER_COMMAND.sub(lambda m: m[1] + format_number(m[2]), body)
    body = NUMBER.sub(lambda m: format_number(m[0]), body)
    body = re.sub(r"\\(?:times|dot)(?=\s*10\s*\^)", r"\\cdot", body)

    # Unidades y porcentajes. El espacio fino es común a HTML/MathJax y PDF/LaTeX.
    body = re.sub(
        r"\\mathrm\{((?:[^{}]|\{[^{}]*\})*)\}",
        lambda m: rf"\mathrm{{{normalize_unit(m[1])}}}",
        body,
    )
    body = re.sub(r"(?<=[\d}])\s*(?=\\mathrm\{)", lambda _: r"\,", body)
    return re.sub(
        r"(\d|[A-Za-z]|\})(?:\s|\\,|\\;|\\ |~)*\\%", lambda m: m[1] + r"\,\%", body
    )


def normalize_prose(text: str) -> str:
    """Unifica los delimitadores y normaliza cada fórmula de un texto."""
    text = text.replace(r"\(", "$").replace(r"\)", "$")
    text = text.replace(r"\[", "$$").replace(r"\]", "$$")
    return FORMULA.sub(
        lambda m: m["delimiter"] + normalize_math(m["body"]) + m["delimiter"], text
    )


def normalize_qmd(text: str) -> str:
    """Transforma únicamente fórmulas; conserva metadatos, URLs y código."""
    result, cursor = [], 0
    for match in PROTECTED.finditer(text):
        result.append(normalize_prose(text[cursor:match.start()]))
        result.append(match[0])
        cursor = match.end()
    result.append(normalize_prose(text[cursor:]))
    return "".join(result)


def normalize_tex(text: str) -> str:
    """Reemplaza comandos de siunitx y normaliza el fragmento completo.

    Los fragmentos PAES contienen también cantidades sin delimitadores.
    """
    text = re.sub(
        r"\\SI\{(-?\d+(?:\.\d+)?)\}\[\\\$\]\{\}",
        lambda m: rf"\${format_number(m[1])}",
        text,
    )
    text = re.sub(
        r"\\(?:SI|qty)\{([^{}]+)\}\{([^{}]+)\}",
        lambda m: rf"{format_number(m[1])}\,\mathrm{{{m[2]}}}",
        text,
    )
    text = re.sub(r"\\(?:si|unit)\{([^{}]+)\}", lambda m: rf"\mathrm{{{m[1]}}}", text)
    text = re.sub(r"\\num\{([^{}]+)\}", lambda m: format_number(m[1]), text)
    return normalize_math(text)


# --- Órdenes ---------------------------------------------------------------


def tex_fragments() -> list[Path]:
    """Archivos TeX de contenido; excluye la configuración de includes/."""
    includes = ROOT / "includes"
    return [path for path in source_files(".tex") if not path.is_relative_to(includes)]


def normalize(write: bool) -> int:
    """Enumera los archivos que cambiarían y, con `write`, los reescribe."""
    changed: list[Path] = []
    for paths, transform in (
        (source_files(".qmd"), normalize_qmd),
        (tex_fragments(), normalize_tex),
    ):
        for path in paths:
            old = path.read_text(encoding="utf-8-sig")
            new = transform(old)
            if new == old:
                continue
            changed.append(path)
            if write:
                path.write_text(new, encoding="utf-8", newline="\n")

    action = "normalizados" if write else "por normalizar"
    print(f"Archivos {action}: {len(changed)}")
    for path in changed:
        print(path.relative_to(ROOT).as_posix())
    return 0


def find_errors(paths: list[Path], rules: dict[str, str], transform, pending: str) -> list[str]:
    """Aplica las reglas a cada archivo y detecta normalizaciones pendientes."""
    errors: list[str] = []
    for path in paths:
        relative = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8-sig")
        for pattern, message in rules.items():
            for match in re.finditer(pattern, text):
                errors.append(f"{relative}:{line_number(text, match.start())}: {message}")
        if transform(text) != text:
            errors.append(f"{relative}: {pending}")
    return errors


def check() -> int:
    errors = find_errors(
        source_files(".qmd"), QMD_RULES, normalize_qmd,
        "quedan números o magnitudes por normalizar",
    )
    errors += find_errors(
        tex_fragments(), TEX_RULES, normalize_tex,
        "queda notación matemática por normalizar",
    )
    if errors:
        print("\n".join(f"ERROR: {item}" for item in errors), file=sys.stderr)
        return 1
    print("Notación matemática válida: punto decimal, agrupación desde cinco cifras y unidades en redonda.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Normaliza y valida la notación matemática.")
    parser.add_argument("--write", action="store_true", help="reescribe las fuentes")
    parser.add_argument("--check", action="store_true", help="valida las convenciones")
    args = parser.parse_args()
    if args.check:
        return check()
    return normalize(args.write)


if __name__ == "__main__":
    raise SystemExit(main())
