# Matemática para Gañanes y Patanes

**Preguntas de la PAES resueltas y analizadas, con el contenido a mano para recordarlo**

[Leer el sitio publicado](https://diegoigmorales.github.io/MGP/) · [Sobre MGP](acerca.qmd) · [Licencia](#licencia-y-derechos)

MGP es una página gratuita, principalmente personal y abierta a todo profesor de matemática. Parte de las preguntas de las evaluaciones y las conecta con el contenido, el objetivo de aprendizaje y la habilidad que hay detrás. No es un preuniversitario ni una plataforma de estudio para escolares.

Este archivo describe el contenido del repositorio. El sitio publicado puede ir más atrás.

## Qué contiene

| Parte | Estado |
|---|---|
| **Evaluaciones** | 203 preguntas de la PAES, Admisión 2027. SIMCE y otras evaluaciones, en preparación |
| **Contenidos** | 14 capítulos agrupados por tema, con 269 conceptos. Falta geometría |
| **Currículo** | Texto de los objetivos de aprendizaje, de habilidad y transversales, y de las actitudes, según los documentos del Ministerio de Educación. Los ejes llevan un resumen por curso, escrito por MGP |
| **Enseñanza** | En preparación: solo tiene una estructura preliminar de tres capítulos |
| **Sobre MGP** | Propósito, uso, fuentes y derechos |

### Preguntas de la PAES

| Prueba | Preguntas | Claves |
|---|---:|---|
| M1 Invierno | 65 | Oficiales del DEMRE |
| M1 Regular | 45 | Calculadas por MGP |
| M2 Invierno | 55 | Oficiales del DEMRE, salvo la 40, que fue eliminada |
| M2 Regular | 38 | Calculadas por MGP |

Las claves calculadas no son oficiales: falta contrastarlas con el clavijero del DEMRE. Las pruebas regulares conservan la numeración original, con saltos, porque solo se publicó una selección. La dificultad de cada pregunta es un juicio de MGP, no un dato estadístico.

## Carpetas

~~~text
MGP/
├── index.qmd, acerca.qmd     Portada del sitio y Sobre MGP
├── contenidos/
│   ├── evaluaciones.qmd        Portada de Evaluaciones
│   ├── paes/                   Tablero, temarios y preguntas
│   ├── index.qmd               Portada de Contenidos
│   ├── libro/                  Los 14 capítulos
│   ├── universitario/          Un problema de media ponderada
│   ├── curriculum/             Currículo
│   └── ensenanza/              Enseñanza
├── assets/                   Estilos, funciones y datos del buscador
├── docs/                     Normas editoriales y referencias
├── filters/, includes/       Piezas que Quarto aplica a las páginas
├── scripts/                  Numeración, validación y pruebas
├── _quarto.yml               Configuración del sitio y menú
├── _capitulos.yml            Orden de los capítulos
├── referencias.json          Direcciones de los documentos oficiales
└── _generated/, _freeze/     Resultados generados: no se editan a mano
~~~

## Generar y revisar el sitio

Se necesita Python, [Quarto](https://quarto.org/docs/get-started/) y R con los paquetes `knitr` y `rmarkdown`. Todos los comandos se ejecutan desde la raíz.

~~~powershell
python -m pip install -r scripts/requirements.txt
quarto preview
~~~

Para generar el sitio completo en `_site/` y revisarlo:

~~~powershell
quarto render --to html
python scripts/check_paes_html.py
python scripts/check_links.py
~~~

- Antes de generar, Quarto numera los capítulos y valida la notación y los conceptos. Si algo falla, se detiene y `_site/` puede quedar vacía.
- `check_paes_html.py` revisa las preguntas, y `check_links.py`, los enlaces internos. Ninguno cambia archivos.
- Al subir cambios a `main`, GitHub Actions genera y publica el sitio.

Los demás comandos y las pruebas están en [scripts/README.md](scripts/README.md).

## Editar

| Para | Consulta |
|---|---|
| Escribir definiciones, propiedades y ejemplos | [Organización editorial](docs/organizacion-editorial.md) |
| Escribir números, unidades, porcentajes y moneda | [Convenciones de notación](docs/convenciones-notacion-matematica.md) |
| Conocer las fuentes de los capítulos numéricos | [Referencias](docs/referencias-numeros-medicion.md) |

### Agregar un concepto

~~~markdown
:::: {.knowledge-object #tag-00AF tag="00AF" type="teorema" title="Nombre" requiere="0001,0002"}
::: {#thm-00AF .theorem-style-plain data-environment-tag="00AF"}
## Nombre

Hipótesis y conclusión del teorema.
:::

Explicación fuera del enunciado.

::: {#exm-00AF .theorem-style-remark data-environment-tag="00AG"}
Un ejemplo de aplicación.
:::
::::
~~~

- Los códigos de este ejemplo son ilustrativos. El primero disponible se obtiene con `python scripts/build_registry.py --next-tag`.
- Un código asignado no se cambia ni se reutiliza. Si se elimina un concepto, su código se anota en `scripts/retired_tags.json`.
- Las relaciones admitidas, como `requiere` o `usa`, están en `scripts/build_registry.py`.

### Agregar o mover un capítulo

1. Edita la lista de `_capitulos.yml`, que es la única fuente del orden.
2. Agrega el enlace en `contenidos/index.qmd`.
3. Usa `##` para las secciones y `###` para las subsecciones, sin escribir números: se calculan solos.
4. Con `body-classes: mgp-por-tema` en el encabezado, el capítulo muestra una sección completa a la vez.

Una página que cuelga de un capítulo lleva `mgp-linked-section: true` y toma su número del encabezado que la enlaza.

## Licencia y derechos

Lo propio de MGP, es decir, las resoluciones, los análisis, los capítulos y el código, se publica con la [licencia MIT](LICENSE).

**La licencia no cubre el material de terceros.** Las preguntas y figuras de la PAES pertenecen a la Universidad de Chile y al DEMRE. Los temarios del DEMRE y los documentos del Ministerio de Educación también conservan los derechos de sus titulares.

MGP es un proyecto independiente de Diego Morales, sin afiliación con esas instituciones.
