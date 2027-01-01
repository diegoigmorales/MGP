-- Genera el armazón común de las preguntas PAES desde metadatos.
local function text(meta, key)
  if meta[key] == nil then return nil end
  return pandoc.utils.stringify(meta[key])
end

-- Enlaces a la pregunta anterior, a la colección y a la siguiente (solo HTML).
local function navigation(number, total, numbers)
  local function link(label, target, class)
    return pandoc.Link(label, target, "", pandoc.Attr("", {class}))
  end
  local function page(n) return string.format("pregunta-%02d.qmd", n) end

  local links = pandoc.List()
  local previous, following
  if numbers then
    local found = false
    for token in numbers:gmatch("%d+") do
      local n = tonumber(token)
      if found then following = n; break end
      if n == number then found = true else previous = n end
    end
    if not found then error("Pregunta ausente en paes-numbers: " .. number) end
  else
    if number > 1 then previous = number - 1 end
    if number < total then following = number + 1 end
  end
  if previous then
    links:insert(link("← Pregunta " .. (previous), page(previous), "question-previous"))
  end
  links:insert(link("Todas las preguntas", "index.qmd", "question-index"))
  if following then
    links:insert(link("Pregunta " .. (following) .. " →", page(following), "question-next"))
  end
  return pandoc.Div({pandoc.Plain(links)}, pandoc.Attr("", {"question-nav"}))
end

function Pandoc(doc)
  local number = text(doc.meta, "paes-question")
  if number == nil or number == "" then return nil end
  local tag, label = text(doc.meta, "knowledge-tag"), text(doc.meta, "paes-label")
  if tag == nil or label == nil then error("Una pregunta PAES requiere knowledge-tag y paes-label") end
  local title = "Pregunta " .. number .. " · " .. label
  local content = {pandoc.Header(2, "Pregunta " .. number)}
  for _, block in ipairs(doc.blocks) do table.insert(content, block) end
  doc.blocks = {pandoc.Div(content, pandoc.Attr("tag-" .. tag, {"knowledge-object"}, {
    tag = tag, type = "pregunta", title = title
  }))}

  local total = tonumber(text(doc.meta, "paes-total") or "")
  local numbers = text(doc.meta, "paes-numbers")
  if (numbers or total) and quarto.doc.is_format("html") then
    table.insert(doc.blocks, navigation(tonumber(number), total, numbers))
  end
  return doc
end
