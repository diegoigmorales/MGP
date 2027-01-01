"""Comprueba los enlaces de las colecciones PAES tras renderizar con Quarto."""
from html.parser import HTMLParser
from pathlib import Path
import os
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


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
        base = Path("contenidos/paes")
        sitio = ROOT / "_site"
        principal = Enlaces(sitio / base / "index.html")
        for prueba, estacion, cantidad in [
            ("m1", "invierno", 65), ("m1", "regular", 45),
            ("m2", "invierno", 55), ("m2", "regular", 38),
        ]:
            carpeta = base / prueba / f"admision-2027-{estacion}"
            indice = sitio / carpeta / "index.html"
            self.assertIn(indice, principal.destinos)
            self.assertIn(indice, Enlaces(indice.parent.parent / "index.html").destinos)
            enlaces = Enlaces(indice)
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


if __name__ == "__main__":
    unittest.main()
