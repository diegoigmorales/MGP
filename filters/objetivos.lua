-- Arma contenidos/curriculum/objetivos.qmd (solo páginas con mgp-objetivos: true).
--
--   1. Cada curso (### Título {#oa-...}) queda en un desplegable.
--   2. Cada objetivo recibe un ancla fija: #oa-septimo-basico-4.
--   3. Los ejes toman su color y los objetivos enlazan a los capítulos.
--   4. Las unidades de _unidades.qmd pasan al final de su curso.
--
-- El texto oficial de los objetivos no se modifica.

local EJES = {
  ["Números"] = 0, ["Número"] = 0, ["Números y operaciones"] = 0,
  ["Patrones y álgebra"] = 1, ["Álgebra y funciones"] = 1,
  ["Geometría"] = 2,
  ["Datos y probabilidades"] = 3, ["Probabilidad y estadística"] = 3
}

local CAPITULOS = {
  magnitudes = {"Magnitudes, medición y unidades", "numeros/magnitudes-medicion-unidades"},
  naturales = {"Números naturales", "numeros/numeros-naturales"},
  enteros = {"Números enteros", "numeros/numeros-enteros"},
  racionales = {"Números racionales", "numeros/numeros-racionales"},
  reales = {"Números reales", "numeros/numeros-reales"},
  razones = {"Razones y proporcionalidad", "numeros/razones-proporcionalidad"},
  porcentajes = {"Porcentajes", "numeros/porcentajes"},
  potencias = {"Potencias, raíces y logaritmos", "algebra/potencias-raices-logaritmos"},
  algebra = {"Álgebra elemental", "algebra/algebra-elemental"},
  ecuaciones = {"Ecuaciones e inecuaciones", "algebra/ecuaciones-inecuaciones"},
  sucesiones = {"Sucesiones y series elementales", "algebra/sucesiones-series"},
  funciones = {"Funciones", "algebra/funciones"},
  probabilidad = {"Combinatoria y probabilidad", "probabilidad/combinatoria-probabilidad"},
  estadistica = {"Estadística escolar", "estadistica/index"}
}

-- Objetivo -> capítulos. Con "?" la relación es una propuesta de MGP;
-- sin él, el texto oficial del objetivo nombra el tema del capítulo.
local ENLACES = {
  ["oa-cuarto-basico"] = {
    [1] = "naturales", [2] = "naturales", [3] = "naturales", [4] = "naturales",
    [5] = "naturales", [6] = "naturales", [8] = "racionales", [9] = "racionales",
    [10] = "racionales", [11] = "racionales", [12] = "racionales",
    [13] = "sucesiones?", [14] = "ecuaciones", [21] = "magnitudes",
    [22] = "magnitudes", [25] = "estadistica", [26] = "probabilidad?",
    [27] = "estadistica"
  },
  ["oa-quinto-basico"] = {
    [1] = "naturales", [2] = "naturales", [3] = "naturales", [4] = "naturales",
    [7] = "racionales", [8] = "racionales", [9] = "racionales", [10] = "racionales",
    [11] = "racionales", [12] = "racionales", [13] = "racionales",
    [14] = "sucesiones", [15] = "ecuaciones", [19] = "magnitudes",
    [20] = "magnitudes", [23] = "estadistica", [24] = "probabilidad",
    [25] = "probabilidad", [26] = "estadistica", [27] = "estadistica"
  },
  ["oa-sexto-basico"] = {
    [1] = "naturales", [3] = "razones", [4] = "porcentajes", [5] = "racionales",
    [6] = "racionales", [7] = "racionales", [8] = "racionales",
    [9] = "funciones?", [10] = "algebra", [11] = "ecuaciones",
    [22] = "estadistica", [23] = "probabilidad", [24] = "estadistica"
  },
  ["oa-septimo-basico"] = {
    [1] = "enteros", [2] = "racionales", [3] = "racionales", [4] = "porcentajes",
    [5] = "potencias", [6] = "algebra", [7] = "algebra", [8] = "razones",
    [9] = "ecuaciones", [15] = "estadistica", [16] = "estadistica",
    [17] = "estadistica", [18] = "probabilidad", [19] = "probabilidad"
  },
  ["oa-octavo-basico"] = {
    [1] = "enteros", [2] = "racionales", [3] = "potencias", [4] = "potencias",
    [5] = "porcentajes", [6] = "algebra", [7] = "funciones", [8] = "ecuaciones",
    [9] = "ecuaciones", [10] = "funciones", [15] = "estadistica",
    [16] = "estadistica", [17] = "probabilidad"
  },
  ["oa-primero-medio"] = {
    [1] = "racionales", [2] = "potencias", [3] = "algebra", [4] = "ecuaciones",
    [5] = "ecuaciones? funciones?", [12] = "estadistica", [13] = "estadistica",
    [14] = "probabilidad", [15] = "probabilidad"
  },
  ["oa-segundo-medio"] = {
    [1] = "reales potencias", [2] = "potencias", [3] = "funciones",
    [4] = "ecuaciones", [5] = "funciones", [6] = "porcentajes? sucesiones?",
    [10] = "probabilidad", [11] = "probabilidad", [12] = "probabilidad?"
  },
  ["oa-tercero-medio"] = {
    [2] = "estadistica probabilidad", [3] = "funciones potencias?"
  },
  ["oa-cuarto-medio"] = {
    [1] = "porcentajes?", [2] = "probabilidad", [3] = "funciones?"
  },
  ["oa-limites-derivadas-integrales"] = { [1] = "funciones" },
  ["oa-probabilidades-estadistica"] = {
    [1] = "estadistica", [2] = "estadistica", [3] = "probabilidad"
  }
}

-- "Contenidos: Números reales · Potencias, raíces y logaritmos"
local function contenidos(curso, numero)
  local claves = (ENLACES[curso] or {})[numero]
  if not claves then return nil end
  local texto = pandoc.List({pandoc.Str("Contenidos:"), pandoc.Space()})
  local primero = true
  for clave in claves:gmatch("%S+") do
    local nombre = clave:gsub("%?$", "")
    local capitulo = CAPITULOS[nombre]
    if not capitulo then error("Capítulo desconocido en objetivos.lua: " .. nombre) end
    if not primero then
      texto:extend({pandoc.Space(), pandoc.Str("·"), pandoc.Space()})
    end
    primero = false
    texto:insert(pandoc.Link({pandoc.Str(capitulo[1])}, "../libro/" .. capitulo[2] .. ".qmd"))
    if nombre ~= clave then
      texto:extend({pandoc.Space(), pandoc.Str("(propuesta)")})
    end
  end
  return pandoc.Div({pandoc.Para(texto)}, pandoc.Attr("", {"mgp-repasar"}))
end

local function numerar(lista, curso)
  local items = pandoc.List()
  for i, item in ipairs(lista.content) do
    local numero = lista.start + i - 1
    local bloques = pandoc.List()
    for _, bloque in ipairs(item) do bloques:insert(bloque) end
    local ancla = pandoc.Span({}, pandoc.Attr(curso .. "-" .. numero, {"mgp-oa"}))
    local inicio = bloques[1]
    if inicio and (inicio.t == "Para" or inicio.t == "Plain") then
      local texto = pandoc.List({ancla})
      for _, parte in ipairs(inicio.content) do texto:insert(parte) end
      bloques[1] = pandoc.Para(texto)
    else
      bloques:insert(1, pandoc.Para({ancla}))
    end
    local enlaces = contenidos(curso, numero)
    if enlaces then bloques:insert(enlaces) end
    items:insert(bloques)
  end
  return pandoc.OrderedList(items, lista.listAttributes)
end

local function preparar(bloque, curso)
  if bloque.t == "OrderedList" then return numerar(bloque, curso) end
  if bloque.t == "Header" then
    local eje = EJES[pandoc.utils.stringify(bloque.content)]
    if eje then bloque.classes:insert("mgp-eje-" .. eje) end
  end
  return bloque
end

function Pandoc(doc)
  if not doc.meta["mgp-objetivos"] or not quarto.doc.is_format("html") then return nil end

  local unidades, bloques = {}, pandoc.List()
  for _, bloque in ipairs(doc.blocks) do
    if bloque.t == "Div" and bloque.classes:includes("mgp-unidades") then
      unidades[bloque.attributes["curso"]] = bloque
    else
      bloques:insert(bloque)
    end
  end

  local salida = pandoc.List()
  local curso, titulo, contenido

  local function cerrar()
    if not curso then return end
    if unidades[curso] then contenido:insert(unidades[curso]) end
    salida:insert(pandoc.Div({
      pandoc.RawBlock("html", '<details class="mgp-curso"><summary><h3>' .. titulo .. "</h3></summary>"),
      pandoc.Div(contenido),
      pandoc.RawBlock("html", "</details>")
    }, pandoc.Attr(curso, {"mgp-curso-caja"})))
    curso = nil
  end

  for _, bloque in ipairs(bloques) do
    if bloque.t == "Header" and bloque.level <= 3 then
      cerrar()
      if bloque.level == 3 and bloque.identifier:match("^oa%-") then
        curso = bloque.identifier
        titulo = pandoc.utils.stringify(bloque.content)
        contenido = pandoc.List()
      else
        salida:insert(bloque)
      end
    elseif curso then
      contenido:insert(preparar(bloque, curso))
    else
      salida:insert(bloque)
    end
  end
  cerrar()

  doc.blocks = salida
  return doc
end
