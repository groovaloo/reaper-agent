-- Corre automaticamente quando a REAPER abre (suporte nativo da REAPER 6+
-- para "Scripts/__startup.lua", sem precisar da extensão SWS).
-- Carrega e arranca a ponte groovaloo_bridge do projeto reaper-bridge.

local bridge = reaper.GetResourcePath() .. "/Scripts/groovaloo_bridge.lua"
if reaper.file_exists(bridge) then
  dofile(bridge)
end
