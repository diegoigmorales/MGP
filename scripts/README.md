# Scripts de MGP

Todos se ejecutan desde la raíz del proyecto. Cada archivo comienza con una
descripción de lo que hace y de cómo se usa.

## Se ejecutan en cada compilación

Quarto los llama en este orden, según `_quarto.yml`:

| Paso | Script | Qué hace | Qué modifica |
|---|---|---|---|
| Antes | `number_chapters.py` | Numera capítulos y secciones según `_capitulos.yml` | Metadatos de los QMD numerados, `contenidos/index.qmd` y el menú de `_quarto.yml` |
| Antes | `math_notation.py --check` | Valida la notación matemática | Nada |
| Antes | `build_registry.py` | Valida los objetos y sus relaciones | `_generated/` |
| Antes | `build_search_data.py` | Reúne preguntas, capítulos y conceptos para el buscador | `assets/datos.js` |
| Después | `clean_chapter_toc.py` | Quita del índice lateral los encabezados auxiliares | HTML de `_site/` |

## Se ejecutan a mano

| Orden | Para qué sirve |
|---|---|
| `python scripts/build_registry.py --next-tag` | Obtener el primer identificador libre |
| `python scripts/math_notation.py` | Enumerar los archivos con notación por normalizar |
| `python scripts/math_notation.py --write` | Normalizarlos |
| `python scripts/render_numerical_figures.py` | Regenerar las figuras de los capítulos numéricos (requiere `matplotlib` y `numpy`) |

El importador histórico de M1 Invierno queda en `archive/2027-01-01-solo-html/scripts/`. Las fichas QMD son la fuente vigente.

## Archivos de apoyo

- `project.py`: rutas y funciones que comparten los demás scripts.
- `retired_tags.json`: identificadores retirados, que no se reutilizan.
- `requirements.txt`: dependencias de Python para compilar el sitio.
- `tests/`: pruebas automáticas.

## Pruebas

~~~powershell
python -m unittest discover -s scripts/tests -t scripts
~~~

La prueba de numeración compila páginas con Quarto y tarda cerca de medio minuto;
se omite si Quarto no está instalado.

## Navegación PAES

Para una prueba completa, usa `paes-total` en el archivo `_metadata.yml` de la
colección. Para una selección, usa `paes-numbers` con los números publicados
en orden y separados por comas entre comillas. Conserva el número original en
el nombre de archivo y en `paes-question`.

Después de ejecutar `quarto render contenidos/paes --to html`, comprueba
los índices, la navegación y las imágenes con `python scripts/check_paes_html.py`.

Después de generar el sitio completo, comprueba los enlaces internos con
`python scripts/check_links.py`. Solo lee `_site/` y no visita los enlaces externos.
