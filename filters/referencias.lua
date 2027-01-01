-- [Texto](fuente:programa-1#page=35) conserva la página del PDF oficial.
local catalogo
function Link(link)
  if not link.target:match("^fuente:") then return end
  if not catalogo then
    local dir = pandoc.path.directory(PANDOC_SCRIPT_FILE)
    local archivo = assert(io.open(pandoc.path.join({dir, "..", "referencias.json"}), "r"))
    catalogo = pandoc.json.decode(archivo:read("*a"))
    archivo:close()
  end
  local id, pagina = link.target:match("^fuente:([%w%-]+)(#page=[1-9]%d*)$")
  local url = assert(catalogo[id], "Referencia desconocida o página inválida: " .. link.target)
  link.target = url .. pagina
  link.attributes.target = "_blank"
  link.attributes.rel = "noopener"
  return link
end
