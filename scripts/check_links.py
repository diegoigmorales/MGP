"""Comprueba los enlaces internos del sitio generado en _site/.

Uso:
    python scripts/check_links.py

Solo lee archivos: no escribe nada ni usa la red. Los enlaces externos se
cuentan, pero no se visitan. Termina con código 1 si hay enlaces rotos.
"""

from __future__ import annotations

import json
import posixpath
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlsplit

from project import ROOT

SITE = ROOT / "_site"
SITE_URL = "https://diegoigmorales.github.io/MGP/"
BOARD = "contenidos/paes/index.html"
SKILLS = "contenidos/curriculum/habilidades.html"

# Archivos que includes/tablero.html carga en todas las páginas.
LOADED = ("assets/barra.js", "assets/datos.js", "assets/conceptos.js", "assets/tablero.js")

URL_ATTRIBUTES = {
    "a": ("href",), "area": ("href",), "link": ("href",), "script": ("src",),
    "img": ("src",), "iframe": ("src",), "source": ("src",), "video": ("src", "poster"),
    "audio": ("src",), "object": ("data",), "embed": ("src",),
    "image": ("href", "xlink:href"), "use": ("href", "xlink:href"),
}
REDIRECTS_RE = re.compile(r"var redirects = (\{.*?\});", re.S)
CSS_URL_RE = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)")
CONCEPT_RE = re.compile(r'^  "(\w{4})": \{(.*?)^  \},', re.S | re.M)


class Page(HTMLParser):
    """Anclas y direcciones de una página."""

    def __init__(self, source: str):
        super().__init__()
        self.ids: set[str] = set()
        self.urls: list[str] = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a" and data.get("name"):
            self.ids.add(data["name"])
        for name in URL_ATTRIBUTES.get(tag, ()):
            if data.get(name) is not None:
                self.urls.append(data[name])
        for candidate in (data.get("srcset") or "").split(", "):
            if candidate.strip() and not candidate.strip().startswith("data:"):
                self.urls.append(candidate.split()[0])


class Checker:
    def __init__(self):
        # Nombres tal como están en el disco: la comparación distingue mayúsculas.
        self.files = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
        self.sources = {
            name: (SITE / name).read_text(encoding="utf-8")
            for name in sorted(self.files) if name.endswith(".html")
        }
        self.pages = {name: Page(source) for name, source in self.sources.items()}
        self.broken: dict[str, set[str]] = defaultdict(set)
        self.external: set[str] = set()
        self.targets: set[str] = set()
        self.counts: dict[str, int] = defaultdict(int)
        self.tests: set[str] = set()
        self.skills: set[str] = set()

    def report(self, target: str, reason: str, origin: str) -> None:
        self.broken[f"{target}  [{reason}]"].add(origin)

    def check(self, url: str, origin: str, kind: str, base: str | None = None) -> None:
        """Revisa una dirección escrita en `origin`, relativa a la carpeta de `base`."""
        url = url.strip()
        if url.startswith(SITE_URL):
            url, base = url[len(SITE_URL):] or "index.html", ""
        parts = urlsplit(url)
        if parts.scheme or parts.netloc:
            if parts.scheme in ("http", "https", ""):
                self.external.add(url)
            return
        if url in ("", "#"):  # botones de Quarto, sin destino
            return

        self.counts[kind] += 1
        origin_page = origin if base is None else base
        path = unquote(parts.path).replace("\\", "/")
        if path.startswith("/"):
            self.report(url, "ruta desde la raíz: falla bajo /MGP/", origin)
            return
        if path:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(origin_page), path))
        else:
            target = origin_page
        if path.endswith("/") or target == ".":
            target = posixpath.normpath(posixpath.join(target, "index.html"))
        elif target not in self.files and f"{target}/index.html" in self.files:
            target = f"{target}/index.html"

        anchor = unquote(parts.fragment)
        label = target + (f"#{anchor}" if anchor else "")
        self.targets.add(label)
        if target not in self.files:
            self.report(label, "no existe el archivo", origin)
            return
        if anchor and target in self.pages and not self.has_anchor(target, anchor):
            self.report(label, "no existe el ancla", origin)
        if parts.query and target == BOARD:
            self.check_query(parts.query, label, origin)

    def has_anchor(self, page: str, anchor: str) -> bool:
        if anchor in self.pages[page].ids:
            return True
        # assets/tablero.js crea esta ancla en los capítulos con conceptos.
        return anchor == "capitulo" and page.startswith("contenidos/libro/")

    def check_query(self, query: str, label: str, origin: str) -> None:
        """El tablero ignora sin avisar una prueba o habilidad que no reconoce."""
        values = parse_qs(query)
        for name, valid in (("prueba", self.tests), ("habilidad", self.skills)):
            for value in values.get(name, []):
                if value not in valid:
                    self.report(f"{label}?{name}={value}", "valor desconocido", origin)

    # --- Fuentes de direcciones --------------------------------------------

    def read_data(self) -> dict:
        source = (SITE / "assets/datos.js").read_text(encoding="utf-8")
        data = json.loads(source.split("window.MGP = ", 1)[1].rstrip().rstrip(";"))
        self.tests = {question["p"] for question in data["preguntas"]}
        self.skills = {question["h"] for question in data["preguntas"]}
        return data

    def check_pages(self) -> None:
        for name, page in self.pages.items():
            redirects = REDIRECTS_RE.search(self.sources[name])
            if redirects:
                self.counts["páginas de redirección"] += 1
                for url in json.loads(redirects[1]).values():
                    self.check(url, name, "redirecciones")
            for url in page.urls:
                self.check(url, name, "enlaces y recursos de las páginas")

    def check_styles(self) -> None:
        for name in sorted(self.files):
            if name.endswith(".css"):
                source = (SITE / name).read_text(encoding="utf-8")
                source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
                for match in CSS_URL_RE.finditer(source):
                    if not match[2].startswith(("#", "data:")):
                        self.check(match[2], name, "recursos de los estilos")

    def check_data(self, data: dict) -> None:
        origin, kind = "assets/datos.js", "rutas de los datos"
        for question in data["preguntas"]:
            self.check(question["u"], origin, kind, base="")
            for _, url in question["t"]:
                self.check(url, f"{origin}: {question['p']} {question['n']}", kind, base="")
            if question["o"]:
                self.check(question["o"]["u"], f"{origin}: {question['p']} {question['n']}", kind, base="")
            skill = question["h"].lower().replace(" ", "-")
            self.check(f"{SKILLS}#{skill}", "assets/tablero.js", kind, base="")
        for item in data["capitulos"] + data["conceptos"]:
            self.check(item["u"], origin, kind, base="")
        for name in LOADED:
            self.check(name, "includes/tablero.html", kind, base="")

        # Los resúmenes apuntan a conceptos y a preguntas de M1 Invierno.
        numbers = {q["n"] for q in data["preguntas"] if q["p"] == "M1 Invierno"}
        tags = {url["u"].split("#")[1] for url in data["conceptos"]}
        source = (SITE / "assets/conceptos.js").read_text(encoding="utf-8")
        concepts = CONCEPT_RE.findall(source)
        if not concepts:
            self.report("assets/conceptos.js", "no se pudo leer", "check_links.py")
        for tag, body in concepts:
            self.counts[kind] += 1
            if f"tag-{tag}" not in tags:
                self.report(f"concepto {tag}", "no existe el concepto", "assets/conceptos.js")
            listed = re.search(r"q: \[([\d, ]*)\]", body)
            for number in re.findall(r"\d+", listed[1] if listed else ""):
                if int(number) not in numbers:
                    self.report(f"M1 Invierno {number}", "no existe la pregunta", "assets/conceptos.js")

    def check_search(self) -> None:
        for item in json.loads((SITE / "search.json").read_text(encoding="utf-8")):
            self.check(item["href"], "search.json", "resultados del buscador", base="")

    def summary(self) -> int:
        print(f"Páginas HTML: {len(self.pages)}")
        for kind, count in self.counts.items():
            print(f"{kind[0].upper()}{kind[1:]}: {count}")
        print(f"Destinos internos distintos: {len(self.targets)}")
        print(f"Direcciones externas distintas, sin visitar: {len(self.external)}")
        if not self.broken:
            print("Sin enlaces internos rotos.")
            return 0
        print(f"\nDestinos rotos: {len(self.broken)}")
        for target, origins in sorted(self.broken.items()):
            print(f"- {target}: {len(origins)} origen(es)")
            for origin in sorted(origins)[:5]:
                print(f"    {origin}")
            if len(origins) > 5:
                print(f"    y {len(origins) - 5} más")
        return 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not (SITE / "index.html").is_file():
        print("No hay sitio generado en _site/.", file=sys.stderr)
        return 1
    checker = Checker()
    data = checker.read_data()
    checker.check_pages()
    checker.check_styles()
    checker.check_data(data)
    checker.check_search()
    return checker.summary()


if __name__ == "__main__":
    raise SystemExit(main())
