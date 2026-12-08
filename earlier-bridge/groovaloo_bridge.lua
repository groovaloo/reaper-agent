-- groovaloo_bridge.lua
-- Ponte por ficheiro entre a REAPER e um agente externo (Python).
-- Faz polling de um comando em JSON, executa-o dentro da REAPER (thread
-- principal, via defer), e escreve o resultado noutro ficheiro JSON.
--
-- Diretório partilhado: /tmp/groovaloo_bridge/ (Linux)
--   command.json  -> escrito pelo agente externo, uma pergunta de cada vez
--   response.json -> escrito por este script, a resposta correspondente
--   command.json.lock -> presença = comando ainda por processar
--
-- Protocolo do comando (JSON):
--   {"id": "<string unico>", "action": "<nome>", "args": {...}}
-- Protocolo da resposta (JSON):
--   {"id": "<mesmo id>", "ok": true|false, "result": {...} | "error": "<msg>"}

-- json.lua fica na mesma pasta deste ficheiro (nao usamos get_action_context
-- porque este ficheiro tanto pode correr via Action List como via dofile() a
-- partir do __startup.lua, e nesse caso aponta para o __startup.lua).
local json = dofile(debug.getinfo(1, "S").source:match("@?(.*[/\\])") .. "json.lua")

local bridge_dir = "/tmp/groovaloo_bridge"
local cmd_path = bridge_dir .. "/command.json"
local lock_path = cmd_path .. ".lock"
local resp_path = bridge_dir .. "/response.json"

os.execute('mkdir -p "' .. bridge_dir .. '"')

local function read_file(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local content = f:read("*a")
  f:close()
  return content
end

local function write_file(path, content)
  local f = io.open(path, "w")
  if not f then return false end
  f:write(content)
  f:close()
  return true
end

local actions = {}

actions.ping = function()
  return true, { pong = true, reaper_version = reaper.GetAppVersion() }
end

actions.track_count = function()
  return true, { count = reaper.CountTracks(0) }
end

actions.play_state = function()
  -- 0=parado, 1=a tocar, 2=pausado, 5/6=gravar variantes
  return true, { state = reaper.GetPlayState() }
end

actions.json_selftest = function()
  local cases = {
    { input = { a = 1, b = "olá\nmundo", c = true, d = json.null }, },
    { input = { 1, 2, 3 } },
    { input = {} },
    { input = { nested = { x = { 1, 2, { y = "z" } } } } },
  }
  local failures = {}
  for idx, case in ipairs(cases) do
    local encoded = json.encode(case.input)
    local decoded = json.decode(encoded)
    local reencoded = json.encode(decoded)
    if reencoded ~= encoded then
      table.insert(failures, string.format("caso %d: %s != %s", idx, encoded, reencoded))
    end
  end
  return true, { total = #cases, failures = #failures, details = table.concat(failures, " | ") }
end

local function process_once()
  if reaper.file_exists(lock_path) then
    local raw = read_file(cmd_path)
    local id, ok, result_or_err
    if raw then
      local success, cmd = pcall(json.decode, raw)
      if not success then
        ok, result_or_err = false, "JSON invalido no comando: " .. tostring(cmd)
      else
        id = cmd and cmd.id
        local action = cmd and cmd.action
        local fn = actions[action or ""]
        if fn then
          local call_ok, a, b = pcall(fn, cmd.args or {})
          if not call_ok then
            ok, result_or_err = false, tostring(a)
          else
            ok, result_or_err = a, b
          end
        else
          ok, result_or_err = false, "acao desconhecida: " .. tostring(action)
        end
      end
    end

    local body
    if ok then
      body = json.encode({ id = id, ok = true, result = result_or_err })
    else
      body = json.encode({ id = id, ok = false, error = tostring(result_or_err) })
    end
    write_file(resp_path, body)
    os.remove(lock_path)
  end
end

local function loop()
  process_once()
  reaper.defer(loop)
end

reaper.ShowConsoleMsg("groovaloo_bridge: a correr (com json.lua), a fazer polling de " .. bridge_dir .. "\n")
loop()
