"""Comprueba los enlaces de las colecciones PAES tras renderizar con Quarto."""
from html.parser import HTMLParser
from pathlib import Path
import json
import os
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("contenidos/paes")
SITIO = ROOT / "_site"

# Direcciones antiguas que deben llevar a la página que las reemplaza.
REDIRECCIONES = {
    "temarios/vigente.html": [
        "temarios/index.html", "temarios/como-leer.html", "m1/index.html", "m2/index.html",
    ],
    "temarios/comparacion.html": [
        "temarios.html", "temarios/fuentes.html", "temarios/evolucion/index.html",
        *(f"temarios/evolucion/admision-{anio}.html" for anio in range(2023, 2028)),
    ],
    **{
        f"{prueba}/admision-2027-{estacion}/index.html":
            [f"{prueba}/admision-2027-{estacion}/analisis-irt.html"]
        for prueba in ("m1", "m2") for estacion in ("invierno", "regular")
    },
}


class Enlaces(HTMLParser):
    def __init__(self, archivo):
        super().__init__()
        self.archivo = archivo
        self.nav = {}
        self.destinos = set()
        self.imagenes = set()
        self.opciones_visibles = False
        self.plegados = 0
        self.feed(archivo.read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        clases = dict(attrs).get("class", "").split()
        if tag == "div":
            if self.plegados or "collapse" in clases:
                self.plegados += 1
            if "answer-options" in clases and not self.plegados:
                self.opciones_visibles = True
        if tag not in ("a", "img"):
            return
        datos = dict(attrs)
        ruta = datos.get("href" if tag == "a" else "src", "")
        if not ruta or ":" in ruta or ruta.startswith("#"):
            return
        destino = Path(os.path.abspath(self.archivo.parent / ruta.split("#")[0]))
        self.destinos.add(destino)
        if tag == "img" and destino.parent == self.archivo.parent / "figuras":
            self.imagenes.add(destino)
        for clase in datos.get("class", "").split():
            if clase in ("question-previous", "question-index", "question-next"):
                self.nav[clase] = destino

    def handle_endtag(self, tag):
        if tag == "div" and self.plegados:
            self.plegados -= 1


class Colecciones(unittest.TestCase):
    def test_navegacion(self):
        principal = Enlaces(SITIO / BASE / "index.html")
        metodo = SITIO / BASE / "como-leer.html"
        self.assertTrue(metodo.is_file())
        self.assertIn(metodo, principal.destinos)
        for prueba, estacion, cantidad in [
            ("m1", "invierno", 65), ("m1", "regular", 45),
            ("m2", "invierno", 55), ("m2", "regular", 38),
        ]:
            carpeta = BASE / prueba / f"admision-2027-{estacion}"
            indice = SITIO / carpeta / "index.html"
            self.assertIn(indice, principal.destinos)
            enlaces = Enlaces(indice)
            self.assertIn(metodo, enlaces.destinos)
            paginas = sorted(indice.parent / p.with_suffix(".html").name
                             for p in (ROOT / carpeta).glob("pregunta-*.qmd"))
            self.assertEqual(len(paginas), cantidad)
            for i, pagina in enumerate(paginas):
                with self.subTest(pagina=pagina):
                    self.assertIn(pagina, enlaces.destinos)
                    ficha = Enlaces(pagina)
                    esperado = {"question-index": indice}
                    if i:
                        esperado["question-previous"] = paginas[i-1]
                    if i+1 < cantidad:
                        esperado["question-next"] = paginas[i+1]
                    self.assertEqual(ficha.nav, esperado)
                    fuente = (ROOT / carpeta / pagina.with_suffix(".qmd").name).read_text(encoding="utf8")
                    self.assertEqual(fuente.count("[Cómo leer este análisis](../../como-leer.qmd)"), 1)
                    self.assertIn(metodo, ficha.destinos)
                    figuras = re.findall(r"!\[[^\]]*\]\((figuras/[^)]+)\)", fuente)
                    self.assertEqual(ficha.imagenes, {pagina.parent / ruta for ruta in figuras})
                    for ruta in figuras:
                        self.assertTrue((ROOT / carpeta / ruta).is_file())
                        self.assertTrue((pagina.parent / ruta).is_file())
                    if (prueba, estacion) != ("m1", "invierno"):
                        self.assertNotIn("Enunciado en texto", fuente)
                        self.assertTrue(ficha.opciones_visibles)
                        self.assertNotIn("figuras/" + pagina.stem + ".png", figuras)
                        opciones = fuente.split("::: {.answer-options}", 1)[1].split(":::", 1)[0]
                        total_opciones = len(re.findall(r"^1\. ", opciones, re.M))
                        self.assertIn(total_opciones, (4, 5))
                        html = pagina.read_text(encoding="utf8")
                        self.assertNotIn("Enunciado en texto", html)
                        lista = html.split('<div class="answer-options">', 1)[1].split("</ol>", 1)[0]
                        self.assertEqual(lista.count("<ol"), 1, "Lista anidada en las opciones")
                        self.assertEqual(lista.count("<li>"), total_opciones)

    def test_direcciones_antiguas(self):
        for destino, antiguas in REDIRECCIONES.items():
            for antigua in antiguas:
                with self.subTest(antigua=antigua):
                    pagina = SITIO / BASE / antigua
                    self.assertTrue(pagina.is_file())
                    mapa = re.search(r"var redirects = (\{.*?\});", pagina.read_text(encoding="utf8"))
                    self.assertIsNotNone(mapa, "No es una página de redirección")
                    ruta = json.loads(mapa[1])[""].replace("\\", "/")
                    self.assertEqual(Path(os.path.abspath(pagina.parent / ruta)), SITIO / BASE / destino)


if __name__ == "__main__":
    unittest.main()
