#!/usr/bin/env python3
"""Valida los objetos de conocimiento y genera el registro derivado.

Uso:
    python scripts/build_registry.py             valida y escribe _generated/
    python scripts/build_registry.py --next-tag  muestra el primer código libre

El trabajo sigue cuatro pasos:
    1. discover()          lee los QMD y reúne objetos y errores de formato.
    2. index_by_tag()      comprueba que ningún código se repita.
    3. build_backlinks()   resuelve las relaciones entre objetos.
    4. check_tag_sequence() compara los códigos con los retirados y busca saltos.
Si algún paso encuentra errores, los muestra todos y no escribe nada.
"""

from __future__ import annotations

import json
import posixpath
import re
import shlex
import sys
from collections import defaultdict
from dataclasses import dataclass, field

from project import ROOT, line_number, source_files

GENERATED = ROOT / "_generated"
RETIRED_TAGS = ROOT / "scripts" / "retired_tags.json"

# --- Identificadores -------------------------------------------------------

BASE36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TAG_LENGTH = 4
MAX_TAGS = len(BASE36) ** TAG_LENGTH
TAG_RE = re.compile(r"^[0-9A-Z]{4}$")

# --- Sintaxis de las fuentes QMD -------------------------------------------

OPEN_RE = re.compile(r"^\s*:{3,}\s*\{([^}]*)\}\s*$")
CLOSE_RE = re.compile(r":{3,}")
CODE_FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
FRONT_MATTER_RE = re.compile(r"\A---\s*\n(?P<yaml>.*?)\n---(?:\s*\n|\Z)", re.DOTALL)
PAES_NUMBER_RE = re.compile(r"^paes-question:\s*(\d+)\s*$", re.MULTILINE)
KNOWLEDGE_TAG_RE = re.compile(r'^knowledge-tag:\s*"([0-9A-Z]{4})"\s*$', re.MULTILINE)
TITLE_RE = re.compile(r'^title:\s*"(.*?)"\s*$', re.MULTILINE)
NATIVE_LABEL_RE = re.compile(
    r"\{#(?P<label>(?:def|prp|thm|lem|cor|exm|rem|concept)-[0-9A-Z]{4})(?=\s|\})"
)

# --- Convenciones editoriales ----------------------------------------------

# Capítulos donde cada objeto debe tener un entorno conceptual y un ejemplo.
ENRICHED_CHAPTERS = {
    "contenidos/libro/numeros/magnitudes-medicion-unidades.qmd",
    "contenidos/libro/numeros/numeros-naturales.qmd",
    "contenidos/libro/numeros/numeros-enteros.qmd",
    "contenidos/libro/numeros/numeros-racionales.qmd",
    "contenidos/libro/numeros/numeros-reales.qmd",
    "contenidos/libro/numeros/razones-proporcionalidad.qmd",
    "contenidos/libro/numeros/porcentajes.qmd",
    "contenidos/libro/algebra/potencias-raices-logaritmos.qmd",
    "contenidos/libro/algebra/algebra-elemental.qmd",
    "contenidos/libro/algebra/ecuaciones-inecuaciones.qmd",
    "contenidos/libro/algebra/sucesiones-series.qmd",
    "contenidos/libro/algebra/funciones.qmd",
    "contenidos/libro/probabilidad/combinatoria-probabilidad.qmd",
    "contenidos/libro/estadistica/index.qmd",
}

# Prefijo de Quarto -> familia visual (.theorem-style-*).
ENVIRONMENT_STYLES = {
    "def": "definition",
    "prp": "plain",
    "thm": "plain",
    "lem": "plain",
    "cor": "plain",
    "cnj": "plain",
    "axm": "plain",
    "exm": "remark",
    "rem": "remark",
}

# Tipo de objeto -> prefijo de su entorno. Los demás tipos usan "concept".
ENV_PREFIX = {
    "principio": "prp",
    "propiedad": "prp",
    "teorema": "thm",
    "definicion": "def",
}

# Tipos que admiten tanto su antigua ancla "concept-" como un entorno nativo.
NATIVE_PREFIX = {
    "observacion": "rem",
    "proposicion": "prp",
    "corolario": "cor",
}

# Objetos que se presentan como definición aunque su tipo sea otro.
DEFINITION_REPRESENTATIONS = {"008W", "007V"}

# Tupla, no conjunto: fija el orden en que se escriben en registry.json.
RELATIONS = (
    "usa",
    "requiere",
    "demuestra",
    "generaliza",
    "especializa",
    "relacionado",
    "error_asociado",
    "alternativa",
    "prerequisito",
    "pertenece_a",
    "evalua",
    "profundiza",
    "aplica",
    "similar_a",
)


def parse_attributes(raw: str) -> tuple[set[str], dict[str, str]]:
    """Separa las clases y los atributos de `{.clase #id clave="valor"}`."""
    classes: set[str] = set()
    attrs: dict[str, str] = {}
    for token in shlex.split(raw, posix=True):
        if token.startswith("."):
            classes.add(token[1:])
        elif token.startswith("#"):
            attrs["id"] = token[1:]
        elif "=" in token:
            key, value = token.split("=", 1)
            attrs[key.replace("-", "_")] = value
    return classes, attrs


# --- Paso 1: lectura de las fuentes ----------------------------------------


def validate_environments(source: str, relpath: str) -> list[str]:
    """Comprueba aperturas, cierres y estilos de los bloques `:::`.

    Impide que una misma barra agrupe un enunciado y su ejemplo.
    """
    errors: list[str] = []
    stack: list[tuple[str, int]] = []  # (prefijo del entorno, línea de apertura)
    code_fence = None

    for lineno, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()

        code_match = CODE_FENCE_RE.match(stripped)
        if code_match:
            fence = code_match.group(1)[0]
            if code_fence is None:
                code_fence = fence
            elif fence == code_fence:
                code_fence = None
            continue
        if code_fence:
            continue

        opening = OPEN_RE.match(line)
        if opening:
            classes, attrs = parse_attributes(opening.group(1))
            prefix = attrs.get("id", "").split("-", 1)[0]
            style = ENVIRONMENT_STYLES.get(prefix)
            if style:
                if not TAG_RE.fullmatch(attrs.get("data_environment_tag", "")):
                    errors.append(f"{relpath}:{lineno}: el entorno requiere data-environment-tag válido")
                expected = f"theorem-style-{style}"
                if expected not in classes:
                    errors.append(f"{relpath}:{lineno}: falta .{expected}")
                if any(parent in ENVIRONMENT_STYLES for parent, _ in stack):
                    errors.append(f"{relpath}:{lineno}: un entorno formal no debe contener otro entorno")
            has_bar = any(name.startswith("theorem-style-") for name in classes)
            if "knowledge-object" in classes and has_bar:
                errors.append(f"{relpath}:{lineno}: el contenedor de identidad no debe llevar barra")
            stack.append((prefix, lineno))
        elif CLOSE_RE.fullmatch(stripped):
            if stack:
                stack.pop()
            else:
                errors.append(f"{relpath}:{lineno}: cierre de entorno sin apertura")

    for _, lineno in stack:
        errors.append(f"{relpath}:{lineno}: entorno sin cierre")
    return errors


@dataclass
class Discovery:
    """Acumula los objetos y errores encontrados al recorrer los QMD."""

    objects: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    native_labels: dict[str, tuple[str, int]] = field(default_factory=dict)
    environment_tags: set[str] = field(default_factory=set)

    def read_source(self, source: str, relpath: str) -> None:
        """Procesa un archivo: una pregunta PAES o una página con objetos."""
        self.errors.extend(validate_environments(source, relpath))
        self.check_native_labels(source, relpath)

        front_matter = FRONT_MATTER_RE.match(source)
        if front_matter and PAES_NUMBER_RE.search(front_matter.group("yaml")):
            self.add_paes_question(front_matter.group("yaml"), relpath)
            return

        for lineno, line in enumerate(source.splitlines(), 1):
            opening = OPEN_RE.match(line)
            if not opening:
                continue
            classes, attrs = parse_attributes(opening.group(1))
            if attrs.get("data_environment_tag"):
                self.add_environment(attrs, relpath, lineno)
            if "knowledge-object" in classes:
                self.add_knowledge_object(attrs, source, relpath, lineno)

    def check_native_labels(self, source: str, relpath: str) -> None:
        """Rechaza etiquetas de Quarto repetidas en cualquier parte del proyecto."""
        for match in NATIVE_LABEL_RE.finditer(source):
            label = match.group("label")
            line = line_number(source, match.start())
            if label in self.native_labels:
                first_source, first_line = self.native_labels[label]
                self.errors.append(
                    f"etiqueta Quarto duplicada {label}: "
                    f"{first_source}:{first_line} y {relpath}:{line}"
                )
            else:
                self.native_labels[label] = (relpath, line)

    def add_paes_question(self, yaml: str, relpath: str) -> None:
        """Registra una pregunta PAES, cuya identidad está en los metadatos."""
        tag_match = KNOWLEDGE_TAG_RE.search(yaml)
        title_match = TITLE_RE.search(yaml)
        if not tag_match:
            self.errors.append(f"{relpath}: falta knowledge-tag para la pregunta PAES")
        if not title_match:
            self.errors.append(f"{relpath}: falta title para la pregunta PAES")
        if tag_match and title_match:
            tag = tag_match.group(1)
            self.objects.append({
                "tag": tag,
                "type": "pregunta",
                "title": title_match.group(1),
                "source": relpath,
                "line": 1,
                "href": f"../{relpath}#tag-{tag}",
                "relations": {},
            })

    def add_environment(self, attrs: dict[str, str], relpath: str, lineno: int) -> None:
        """Registra un entorno con código propio, normalmente un ejemplo."""
        tag = attrs["data_environment_tag"]
        if not TAG_RE.fullmatch(tag):
            self.errors.append(f"{relpath}:{lineno}: identificador de entorno inválido {tag!r}")
        if tag in self.environment_tags:
            self.errors.append(f"{relpath}:{lineno}: identificador de entorno duplicado {tag}")
        self.environment_tags.add(tag)

        # El entorno principal conserva el tag ya registrado del objeto.
        if any(obj["tag"] == tag for obj in self.objects):
            return

        parent = self.last_concept(relpath)
        is_example = attrs.get("id", "").startswith("exm-")
        self.objects.append({
            "tag": tag,
            "type": "ejemplo" if is_example else "entorno",
            "title": "Ejemplo: " + parent["title"] if parent else attrs.get("id", tag),
            "source": relpath,
            "line": lineno,
            "href": f"../{relpath}#{attrs['id']}",
            "relations": {"aplica": [parent["tag"]]} if parent else {},
        })

    def last_concept(self, relpath: str) -> dict | None:
        """Devuelve el último objeto de la página que no es un ejemplo."""
        for obj in reversed(self.objects):
            if obj["source"] == relpath and obj["type"] != "ejemplo":
                return obj
        return None

    def add_knowledge_object(
        self, attrs: dict[str, str], source: str, relpath: str, lineno: int
    ) -> None:
        """Valida y registra un contenedor `.knowledge-object`."""
        tag = attrs.get("tag", "")
        if not TAG_RE.fullmatch(tag):
            self.errors.append(f"{relpath}:{lineno}: tag inválido {tag!r}; use 4 caracteres [0-9A-Z]")
        if attrs.get("id") != f"tag-{tag}":
            self.errors.append(f"{relpath}:{lineno}: el id debe ser #tag-{tag}")
        if not attrs.get("type") or not attrs.get("title"):
            self.errors.append(f"{relpath}:{lineno}: faltan type o title")
        if relpath in ENRICHED_CHAPTERS and tag:
            self.check_enriched_object(tag, attrs.get("type", ""), source, relpath, lineno)

        self.objects.append({
            "tag": tag,
            "type": attrs.get("type", ""),
            "title": attrs.get("title", ""),
            "source": relpath,
            "line": lineno,
            "href": f"../{relpath}#tag-{tag}",
            "relations": parse_relations(attrs),
        })

    def check_enriched_object(
        self, tag: str, object_type: str, source: str, relpath: str, lineno: int
    ) -> None:
        """Exige un entorno conceptual y un ejemplo por cada objeto."""
        if tag in DEFINITION_REPRESENTATIONS:
            prefix = "def"
        else:
            prefix = ENV_PREFIX.get(object_type, "concept")
        concept_label = f"#{prefix}-{tag}"
        accepted_labels = {concept_label}
        if object_type in NATIVE_PREFIX:
            accepted_labels.add(f"#{NATIVE_PREFIX[object_type]}-{tag}")

        if sum(source.count(label) for label in accepted_labels) != 1:
            self.errors.append(f"{relpath}:{lineno}: falta el entorno conceptual {concept_label}")
        example_label = f"#exm-{tag}"
        if source.count(example_label) != 1:
            self.errors.append(f"{relpath}:{lineno}: falta el ejemplo etiquetado {example_label}")


def parse_relations(attrs: dict[str, str]) -> dict[str, list[str]]:
    """Convierte `usa="0001,0002"` en `{"usa": ["0001", "0002"]}`."""
    return {
        relation: [target.strip() for target in attrs[relation].split(",") if target.strip()]
        for relation in RELATIONS
        if attrs.get(relation)
    }


def discover() -> tuple[list[dict], list[str]]:
    """Recorre todas las fuentes QMD y devuelve sus objetos y errores."""
    discovery = Discovery()
    for path in source_files(".qmd"):
        relpath = path.relative_to(ROOT).as_posix()
        discovery.read_source(path.read_text(encoding="utf-8"), relpath)
    return discovery.objects, discovery.errors


# --- Pasos 2 a 4: comprobaciones globales ----------------------------------


def index_by_tag(objects: list[dict], errors: list[str]) -> dict[str, dict]:
    """Indexa los objetos por código y anota los códigos duplicados."""
    by_tag: dict[str, dict] = {}
    for obj in objects:
        first = by_tag.setdefault(obj["tag"], obj)
        if first is not obj:
            errors.append(
                f"tag duplicado {obj['tag']}: "
                f"{first['source']}:{first['line']} y {obj['source']}:{obj['line']}"
            )
    return by_tag


def build_backlinks(
    objects: list[dict], by_tag: dict[str, dict], errors: list[str]
) -> dict[str, list[dict]]:
    """Invierte las relaciones: para cada código, qué objetos lo mencionan."""
    backlinks: dict[str, list[dict]] = defaultdict(list)
    for obj in objects:
        for relation, targets in obj["relations"].items():
            for target in targets:
                if not TAG_RE.fullmatch(target):
                    errors.append(f"{obj['source']}:{obj['line']}: referencia inválida {target!r}")
                elif target not in by_tag:
                    errors.append(f"{obj['source']}:{obj['line']}: referencia rota a {target}")
                else:
                    backlinks[target].append({
                        "tag": obj["tag"],
                        "title": obj["title"],
                        "source": obj["source"],
                        "href": relative_href(obj, by_tag[target]),
                        "relation": relation,
                    })
    return backlinks


def relative_href(obj: dict, seen_from: dict) -> str:
    """Enlace a un objeto, relativo a la página de otro."""
    start = posixpath.dirname(seen_from["source"]) or "."
    anchor = obj["href"].split("#", 1)[1]
    return f"{posixpath.relpath(obj['source'], start=start)}#{anchor}"


def check_tag_sequence(tags: set[str], errors: list[str]) -> set[str]:
    """Comprueba retirados y saltos; devuelve todos los códigos ocupados.

    Los códigos retirados siguen reservados: no se publican ni se reutilizan.
    """
    retired = set(json.loads(RETIRED_TAGS.read_text(encoding="utf-8")))
    for tag in retired:
        if not TAG_RE.fullmatch(tag):
            errors.append(f"identificador retirado inválido: {tag!r}")
        if tag in tags:
            errors.append(f"identificador retirado reutilizado: {tag}")

    used = {tag for tag in tags | retired if TAG_RE.fullmatch(tag)}
    if used and len(used) < MAX_TAGS:
        first_free = next_tag(used)
        if int(first_free, 36) < max(int(tag, 36) for tag in used):
            errors.append(
                f"secuencia de identificadores con saltos: falta {first_free}; use el primer código libre"
            )
    return used


def next_tag(used: set[str]) -> str:
    """Devuelve el primer identificador libre en orden base 36, desde 0000."""
    for number in range(MAX_TAGS):
        code = ""
        for _ in range(TAG_LENGTH):
            number, remainder = divmod(number, len(BASE36))
            code = BASE36[remainder] + code
        if code not in used:
            return code
    raise ValueError("Se agotaron los identificadores de cuatro caracteres")


# --- Escritura -------------------------------------------------------------


def write_registry(objects: list[dict], backlinks: dict[str, list[dict]]) -> None:
    """Escribe el registro JSON y el catálogo navegable en _generated/."""
    GENERATED.mkdir(exist_ok=True)
    registry = {"objects": objects, "backlinks": backlinks}
    (GENERATED / "registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "---",
        'title: "Catálogo de objetos"',
        "---",
        "",
        "Este índice se genera automáticamente.",
        "",
    ]
    for obj in sorted(objects, key=lambda item: (item["type"], item["tag"])):
        lines.append(f"- `{obj['tag']}` · **{obj['type']}** · [{obj['title']}]({obj['href']})")
    (GENERATED / "catalogo.qmd").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    objects, errors = discover()
    by_tag = index_by_tag(objects, errors)
    backlinks = build_backlinks(objects, by_tag, errors)
    used_tags = check_tag_sequence(set(by_tag), errors)

    if errors:
        print("\n".join(f"ERROR: {message}" for message in errors), file=sys.stderr)
        return 1

    if "--next-tag" in sys.argv[1:]:
        print(next_tag(used_tags))
        return 0

    write_registry(objects, backlinks)
    relation_count = sum(len(links) for links in backlinks.values())
    print(f"Registro válido: {len(objects)} objetos, {relation_count} relaciones.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
