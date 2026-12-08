-- json.lua — codec JSON minimalista em Lua puro, escrito de raiz para a
-- groovaloo_bridge (sem dependências externas, só a biblioteca padrão do
-- Lua embutido na REAPER).
--
-- Suporta: objetos, arrays, strings, números, booleanos, null, aninhamento.
-- Não suporta: comentários, trailing commas (não são JSON válido de qualquer forma).

local json = {}

-- ---------- encode ----------

local escape_map = {
  ['"'] = '\\"', ['\\'] = '\\\\', ['\n'] = '\\n', ['\r'] = '\\r', ['\t'] = '\\t',
  ['\b'] = '\\b', ['\f'] = '\\f',
}

local function encode_string(s)
  local out = s:gsub('[%c"\\]', function(c)
    return escape_map[c] or string.format('\\u%04x', c:byte())
  end)
  return '"' .. out .. '"'
end

local function is_array(t)
  local n = 0
  for k, _ in pairs(t) do
    if type(k) ~= "number" then return false end
    n = n + 1
  end
  -- array = chaves inteiras 1..n sem buracos (tabela vazia conta como array)
  for i = 1, n do
    if t[i] == nil then return false end
  end
  return true
end

local encode_value

local function encode_array(t)
  local parts = {}
  for i = 1, #t do
    parts[i] = encode_value(t[i])
  end
  return "[" .. table.concat(parts, ",") .. "]"
end

local function encode_object(t)
  local parts = {}
  for k, v in pairs(t) do
    table.insert(parts, encode_string(tostring(k)) .. ":" .. encode_value(v))
  end
  return "{" .. table.concat(parts, ",") .. "}"
end

encode_value = function(v)
  local tv = type(v)
  if v == nil then
    return "null"
  elseif tv == "boolean" then
    return tostring(v)
  elseif tv == "number" then
    if v ~= v then return "null" end -- NaN nao e' JSON valido
    return tostring(v)
  elseif tv == "string" then
    return encode_string(v)
  elseif tv == "table" then
    if v._json_null then return "null" end
    if next(v) == nil then return "{}" end -- tabela vazia -> objeto vazio
    if is_array(v) then return encode_array(v) end
    return encode_object(v)
  else
    error("json.encode: tipo nao suportado: " .. tv)
  end
end

function json.encode(v)
  return encode_value(v)
end

-- ---------- decode ----------

local function decode_error(str, pos, msg)
  error(string.format("json.decode: %s na posicao %d (perto de '%s')", msg, pos,
    str:sub(math.max(1, pos - 10), pos + 10)))
end

local function skip_ws(str, pos)
  local _, e = str:find("^[ \t\n\r]*", pos)
  return e + 1
end

local parse_value

local function parse_string(str, pos)
  -- pos aponta para o '"' de abertura
  local i = pos + 1
  local out = {}
  while true do
    local c = str:sub(i, i)
    if c == "" then decode_error(str, i, "string nao terminada") end
    if c == '"' then
      return table.concat(out), i + 1
    elseif c == "\\" then
      local nc = str:sub(i + 1, i + 1)
      local map = { n = "\n", r = "\r", t = "\t", b = "\b", f = "\f", ['"'] = '"', ["\\"] = "\\", ["/"] = "/" }
      if map[nc] then
        table.insert(out, map[nc])
        i = i + 2
      elseif nc == "u" then
        local hex = str:sub(i + 2, i + 5)
        local code = tonumber(hex, 16) or 0
        -- so' cobrimos o plano basico (sem pares substitutos UTF-16)
        if code < 0x80 then
          table.insert(out, string.char(code))
        elseif code < 0x800 then
          table.insert(out, string.char(0xC0 + math.floor(code / 0x40), 0x80 + code % 0x40))
        else
          table.insert(out, string.char(
            0xE0 + math.floor(code / 0x1000),
            0x80 + math.floor(code / 0x40) % 0x40,
            0x80 + code % 0x40))
        end
        i = i + 6
      else
        decode_error(str, i, "escape invalido")
      end
    else
      table.insert(out, c)
      i = i + 1
    end
  end
end

local function parse_number(str, pos)
  local s, e = str:find("^%-?%d+%.?%d*[eE]?[%+%-]?%d*", pos)
  if not s then decode_error(str, pos, "numero invalido") end
  return tonumber(str:sub(s, e)), e + 1
end

local function parse_array(str, pos)
  local arr = {}
  local i = skip_ws(str, pos + 1)
  if str:sub(i, i) == "]" then return arr, i + 1 end
  local n = 0
  while true do
    local v
    v, i = parse_value(str, i)
    n = n + 1
    arr[n] = v
    i = skip_ws(str, i)
    local c = str:sub(i, i)
    if c == "," then
      i = skip_ws(str, i + 1)
    elseif c == "]" then
      return arr, i + 1
    else
      decode_error(str, i, "esperava ',' ou ']'")
    end
  end
end

local function parse_object(str, pos)
  local obj = {}
  local i = skip_ws(str, pos + 1)
  if str:sub(i, i) == "}" then return obj, i + 1 end
  while true do
    if str:sub(i, i) ~= '"' then decode_error(str, i, "esperava chave string") end
    local key
    key, i = parse_string(str, i)
    i = skip_ws(str, i)
    if str:sub(i, i) ~= ":" then decode_error(str, i, "esperava ':'") end
    i = skip_ws(str, i + 1)
    local v
    v, i = parse_value(str, i)
    obj[key] = v
    i = skip_ws(str, i)
    local c = str:sub(i, i)
    if c == "," then
      i = skip_ws(str, i + 1)
    elseif c == "}" then
      return obj, i + 1
    else
      decode_error(str, i, "esperava ',' ou '}'")
    end
  end
end

parse_value = function(str, pos)
  local i = skip_ws(str, pos)
  local c = str:sub(i, i)
  if c == '"' then
    return parse_string(str, i)
  elseif c == "{" then
    return parse_object(str, i)
  elseif c == "[" then
    return parse_array(str, i)
  elseif c == "t" and str:sub(i, i + 3) == "true" then
    return true, i + 4
  elseif c == "f" and str:sub(i, i + 4) == "false" then
    return false, i + 5
  elseif c == "n" and str:sub(i, i + 3) == "null" then
    return json.null, i + 4
  elseif c:match("[%-%d]") then
    return parse_number(str, i)
  else
    decode_error(str, i, "valor inesperado")
  end
end

function json.decode(str)
  if not str or str == "" then return nil end
  local v = parse_value(str, 1)
  return v
end

json.null = { _json_null = true }

return json
