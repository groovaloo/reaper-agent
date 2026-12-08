#!/usr/bin/env bash
# Builds the patched MCP server: upstream xDarkzx/Reaper-MCP v0.8.2 + extensions/.
set -euo pipefail
cd "$(dirname "$0")"
UPSTREAM=https://github.com/xDarkzx/Reaper-MCP.git
TAG=v0.8.2
if [ ! -d vendor/Reaper-MCP ]; then
  git clone --quiet --depth 1 --branch "$TAG" "$UPSTREAM" vendor/Reaper-MCP
  git -C vendor/Reaper-MCP apply ../../extensions/reaper-mcp-v0.8.2-extensions.patch
fi
python3 -m venv .venv
.venv/bin/pip install --quiet -e "vendor/Reaper-MCP[analysis]" openai-agents python-dotenv
echo "Done. Copy vendor/Reaper-MCP/reaper_scripts/reaper_mcp_server.lua into REAPER's Scripts folder and run it."
