# Scripts de MGP

Todos se ejecutan desde la raíz del proyecto. Cada archivo comienza con una
descripción de lo que hace y de cómo se usa.

## Se ejecutan en cada compilación

Quarto los llama en este orden, según `_quarto.yml`:

| Paso | Script | Qué hace | Qué modifica |
|---|---|---|---|
| Antes | `number_chapters.py` | Numera capítulos y secciones según `_quarto-book.yml` | Metadatos de los QMD numerados, `contenidos/index.qmd` y el menú de `_quarto.yml` |
| Antes | `math_notation.py --check` | Valida la notación matemática | Nada |
| Antes | `build_registry.py` | Valida los objetos y sus relaciones | `_generated/` |
| Después | `clean_chapter_toc.py` | Quita del índice lateral los encabezados auxiliares | HTML de `_site/` |

## Se ejecutan a mano

| Orden | Para qué sirve |
|---|---|
| `python scripts/build_registry.py --next-tag` | Obtener el primer identificador libre |
| `python scripts/math_notation.py` | Enumerar los archivos con notación por normalizar |
| `python scripts/math_notation.py --write` | Normalizarlos |
| `python scripts/render_numerical_figures.py` | Regenerar las figuras de los capítulos numéricos (requiere `matplotlib` y `numpy`) |

`convert_paes_invierno_2027.py` importó las 65 preguntas desde LaTeX y ya cumplió
su función. Las páginas QMD se corrigieron después, por lo que el script se
detiene si existen; `--overwrite` las reemplaza y pierde esas correcciones.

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
