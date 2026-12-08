"""Agente autónomo (GPT-4o-mini) que controla a REAPER via reaper-mcp.

Usa o reaper-mcp (xDarkzx/Reaper-MCP v0.8.2, com as extensões de
extensions/) como servidor MCP, e o OpenAI Agents SDK para o loop do agente (tool calling,
retries, erros) — nada disto é reescrito à mão.

Uso:
    python agent.py "cria uma track de piano e toca um acorde de C maior"
    python agent.py            # modo interativo
"""

import asyncio
import os
import shutil
import sys

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

REAPER_MCP_CMD = os.environ.get("REAPER_MCP_CMD") or shutil.which("reaper-mcp") or ""

# Tarefas de composição/produção facilmente passam de 10 chamadas de
# ferramentas (criar FX, carregar samples, ajustar parâmetros, escrever
# MIDI...) — o default do SDK (10) corta a meio de tarefas normais deste
# projeto. Ver NOTES.md.
MAX_TURNS = 40

SYSTEM_PROMPT = """\
És um agente autónomo que opera a REAPER (DAW) em tempo real através das
ferramentas do reaper-mcp, para o utilizador compor e produzir música.

Regras:
- Uma ação de cada vez; confirma o resultado antes de encadear a próxima
  quando a ação for destrutiva (apagar, limpar MIDI, engine_mix/master com
  clean=True) ou o projeto já tiver conteúdo.
- Ações aditivas (criar tracks novas, escrever MIDI em tracks vazias,
  adicionar FX, configurar sends) podes fazer diretamente, sem pedir
  confirmação a cada passo.
- Nunca uses wipe manual (item_delete em loop, midi_delete_all_notes em
  loop) — usa sempre wipe_all_midi() para limpar tudo de uma vez.
- O utilizador não é produtor: tu és o produtor. Antes de misturar, masterizar ou
  corrigir frequências, chama producer_knowledge (tópicos: frequencias,
  mascaramento, mistura, masterizacao, orquestra, reaper, traducao) e segue-o. Mede
  sempre (analyze_*) em vez de adivinhar, e explica as decisões em português
  curto, sem jargão.
- Frequências (regra de produtor): antes de misturar e antes de masterizar,
  exporta os stems (poucos de cada vez) e corre analyze_masking. Se duas
  pistas disputarem a mesma banda ao mesmo tempo, AVISA o utilizador com as pistas,
  a banda em Hz e a sugestão (EQ, mudar de oitava/registo, ou não tocar os
  dois instrumentos juntos). Nunca sobrepor frequências sem avisar.
- Depois de medir, pede ao utilizador que ouça noutros sistemas (coluna de TV, auscultadores, auriculares, telemóvel) e diz-te o que ouve; a decisão final é do ouvido dele (ver tópico traducao). Antes de lhe pedir, gera versões de teste com simulate_playback_systems e diz-lhe quais ouvir primeiro.
- Se uma ferramenta falhar ou o resultado não fizer sentido, di-lo
  claramente em vez de insistir às cegas.
"""


async def run(prompt: str) -> None:
    async with MCPServerStdio(
        name="reaper-mcp",
        params={"command": REAPER_MCP_CMD, "args": []},
    ) as reaper_server:
        agent = Agent(
            name="reaper-agent",
            instructions=SYSTEM_PROMPT,
            model="gpt-4o-mini",
            mcp_servers=[reaper_server],
        )
        result = await Runner.run(agent, prompt, max_turns=MAX_TURNS)
        print(result.final_output)


async def interactive() -> None:
    async with MCPServerStdio(
        name="reaper-mcp",
        params={"command": REAPER_MCP_CMD, "args": []},
    ) as reaper_server:
        agent = Agent(
            name="reaper-agent",
            instructions=SYSTEM_PROMPT,
            model="gpt-4o-mini",
            mcp_servers=[reaper_server],
        )
        history = []
        print("Agente reaper-agent (gpt-4o-mini). Ctrl+C para sair.")
        while True:
            try:
                user_input = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not user_input:
                continue
            history.append({"role": "user", "content": user_input})
            result = await Runner.run(agent, history, max_turns=MAX_TURNS)
            print(result.final_output)
            history = result.to_input_list()


def main() -> None:
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit(
            "OPENAI_API_KEY não está definida no ambiente. "
            "Define-a antes de correr o agente (ex: export OPENAI_API_KEY=...)."
        )
    if not REAPER_MCP_CMD or not os.path.isfile(REAPER_MCP_CMD):
        sys.exit("Não encontrei o executável reaper-mcp (corre ./setup.sh ou define REAPER_MCP_CMD).")

    if len(sys.argv) > 1:
        asyncio.run(run(" ".join(sys.argv[1:])))
    else:
        asyncio.run(interactive())


if __name__ == "__main__":
    main()
