# Matemática para Gañanes y Patanes

**Matemática y conocimiento profesional para la enseñanza**

[Leer el sitio publicado](https://diegoigmorales.github.io/MGP/) · [Sobre MGP](acerca.qmd) · [Tabla de contenidos maestra](docs/tabla-contenidos-maestra.md)

MGP es una obra abierta de referencia para profesores de matemática. Su objetivo es organizar, desarrollar y conectar conocimiento matemático, didáctico, curricular, evaluativo y metodológico para facilitar su consulta, recuperación y profundización profesional.

No es un preuniversitario, un repositorio de ejercicios ni un manual exclusivamente didáctico. Las preguntas PAES y otros conjuntos de objetos forman colecciones vinculadas con contenidos y capítulos profesionales.

El proyecto avanza hacia una arquitectura maestra de cinco partes y 102 capítulos, que representa el horizonte editorial. La navegación pública muestra únicamente el contenido publicado, sigue el orden maestro y utiliza una numeración consecutiva provisional.

## Estructura del proyecto

~~~text
MGP/
├── index.qmd, acerca.qmd     Portada y presentación
├── contenidos/               Todo el contenido publicado
│   ├── libro/                  Parte I: matemática escolar
│   │   ├── numeros/              Capítulos 1 a 7
│   │   ├── algebra/              Capítulos 8 a 12
│   │   ├── probabilidad/         Capítulo 13
│   │   └── estadistica/          Capítulo 14
│   ├── curriculum/             Parte II: sistema curricular chileno
│   ├── paes/                   Parte II: temarios y preguntas PAES
│   └── universitario/          Fundamentos universitarios
├── docs/                     Normas editoriales y referencias
├── _quarto.yml               Configuración del sitio (menú generado)
├── _quarto-book.yml          Orden de los capítulos y configuración del PDF
├── styles.css                Apariencia del sitio
├── filters/                  Filtros Lua que aplica Quarto al compilar
├── includes/                 Fragmentos HTML y TeX añadidos a las páginas
├── scripts/                  Numeración, validación y pruebas
└── _generated/, _freeze/     Resultados generados: no se editan a mano
~~~

## Compilar el proyecto

Requisitos: Python 3.11 o superior, [Quarto](https://quarto.org/docs/get-started/) y R con los paquetes `knitr` y `rmarkdown`.

~~~powershell
python -m pip install -r scripts/requirements.txt
quarto preview
~~~

Cada compilación numera los capítulos, valida la notación y actualiza el catálogo de objetos. Los scripts se describen, junto con sus pruebas, en [scripts/README.md](scripts/README.md).

El sitio se publica en GitHub Pages con cada cambio que llega a la rama `main`. Para producir el PDF se necesita una distribución TeX compatible, por ejemplo TinyTeX:

~~~powershell
quarto render --profile book --to pdf
~~~

## Guía para autores

| Para | Consulta |
|---|---|
| Presentar definiciones, propiedades, ejemplos e incisos | [Organización editorial](docs/organizacion-editorial.md) |
| Escribir números, unidades, porcentajes y moneda | [Convenciones de notación matemática](docs/convenciones-notacion-matematica.md) |
| Conocer las fuentes de los capítulos numéricos | [Referencias](docs/referencias-numeros-medicion.md) |

La notación matemática explícita funciona en HTML/MathJax y PDF sin depender de macros locales ni de `siunitx`.

### Crear un objeto

Un archivo QMD puede contener uno o más objetos:

~~~markdown
:::: {.knowledge-object #tag-00AF tag="00AF" type="teorema" title="Nombre" requiere="0001,0002"}
::: {#thm-00AF .theorem-style-plain data-environment-tag="00AF"}
## Nombre

Hipótesis y conclusión del teorema.
:::

Explicación del autor fuera del enunciado.

::: {#exm-00AF .theorem-style-remark data-environment-tag="00AG"}
Un ejemplo de aplicación.
:::
::::
~~~

**Relaciones admitidas:** `usa`, `requiere`, `demuestra`, `generaliza`, `especializa`, `relacionado`, `error_asociado`, `alternativa`, `prerequisito`, `pertenece_a`, `evalua`, `profundiza`, `aplica` y `similar_a`.

**Identificadores.** Los códigos del ejemplo son ilustrativos. Para obtener el primero disponible:

~~~powershell
python scripts/build_registry.py --next-tag
~~~

- Siguen una secuencia global de cuatro caracteres en base 36 (0-9, A-Z), desde `0000` y sin saltos.
- Una vez asignados, no se renombran ni reutilizan.
- Al eliminar un objeto, su código se reserva en `scripts/retired_tags.json`. El registro lo excluye del catálogo y evita que se reutilice.

### Añadir o mover un capítulo

El orden de capítulos tiene una única fuente: `book.chapters` en `_quarto-book.yml`. Para insertar o mover un capítulo, edita esa lista dentro de la parte correspondiente. Al compilar se actualizan el menú del sitio, los títulos y la numeración de todos los capítulos.

- **No escribas números en los títulos:** usa `## Sección`, `### Subsección` y `#### Apartado`. Una sección del capítulo 6 se numera 6.1, y su subsección, 6.1.1. Al insertar un capítulo anterior pasan automáticamente a 7.1 y 7.1.1.
- Las definiciones, propiedades y ejemplos conservan sus contadores propios. Los títulos expositivos `#concept-TAG` usan nivel 3 bajo la sección correspondiente.
- Los identificadores permanentes no cambian con la numeración.
- En el PDF, Quarto calcula la numeración a partir del mismo orden; los desplazamientos generados se aplican solamente a HTML.

### Añadir una página de sección

Las páginas de sección de Currículo y PAES se numeran a partir del encabezado que contiene su enlace en la página madre. Si un encabezado enlaza varias, se ordenan por sus enlaces.

1. Incluye `mgp-linked-section: true` en el YAML de la página nueva.
2. Escribe un título sin números y usa `##` para su primer nivel interior.
3. Enlázala desde su capítulo o desde una sección ya vinculada.

La compilación calcula el prefijo y ajusta el nivel de los encabezados en HTML.
