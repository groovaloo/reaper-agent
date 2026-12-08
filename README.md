# reaper-agent

An AI agent that operates the **REAPER** digital audio workstation live, through MCP: it creates tracks, loads samples, writes MIDI, mixes, and checks the result with measurements before asking a person to listen.

[![Tests](https://github.com/groovaloo/reaper-agent/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/groovaloo/reaper-agent/actions/workflows/tests.yml)

## How it works

```
agent.py (OpenAI Agents SDK) ──MCP stdio──> reaper-mcp (Python) ──> reaper_mcp_server.lua (inside REAPER) ──> live REAPER API
```

- The MCP server is [xDarkzx/Reaper-MCP](https://github.com/xDarkzx/Reaper-MCP) (Apache-2.0), version **v0.8.2**, used as a base and not rewritten.
- `agent.py` runs the agent loop (tool calls, retries, errors) with the OpenAI Agents SDK and a system prompt with working rules: one destructive action at a time, measure before deciding, warn the person about problems, and leave the final judgement to their ears.

## What I added

My changes to the server are kept as one patch, [`extensions/reaper-mcp-v0.8.2-extensions.patch`](extensions/reaper-mcp-v0.8.2-extensions.patch) (about 500 lines), written between September and November 2026 while producing real songs with the agent:

- **`fx_set_named_config`:** exposes `TrackFX_SetNamedConfigParm`, so the agent can load samples into ReaSamplOmatic5000 by code (`FILE0`). Without it, building a drum kit or a sampled instrument needed clicks in the plugin window.
- **`track_arm_midi_keyboard`:** arms a track for a MIDI keyboard with the right input code (the value `-1` the server used means "no input", not "all MIDI").
- **Silent, invisible MIDI:** notes written away from the start of the project stayed silent and did not show. The patch forces REAPER to redraw after every MIDI write, and testing live found the rule that always works: write the notes at the start, then move the item into place (see `NOTES.md`).
- **`analyze_masking`:** finds where two tracks fight for the same frequencies at the same time (1/3-octave bands, time windows, plain numpy), with advice such as "change the register of one instrument".
- **`simulate_playback_systems`:** renders a mix as it would roughly sound on a phone speaker, a cheap TV speaker, cheap earbuds, a car and in mono, at the same loudness, so the person knows what to listen for.
- **`producer_knowledge`:** a short production knowledge base the agent reads before mixing or mastering (frequency map, masking, mixing flow, mastering targets, lessons from real sessions).

The patch passes the upstream test suite, including its safety checks (no master-track access for destructive tools, every change recorded as an undo step). Two of my handlers failed those checks when I prepared this repository; they are fixed here.

## Also in this repository

- `earlier-bridge/`: my first approach, before adopting Reaper-MCP: a file-based bridge in Lua (with a small JSON codec written from scratch) and a Python client. Kept for reference.
- `tools/`: command-line helpers used in the sessions: simple mastering (`masterizar.py`), loudness measurement (`medir_master.py`), sample extraction from SoundFont files (`extrair_sf2.py`).
- [`NOTES.md`](NOTES.md): the problems found and how they were solved.

## Run

Linux, REAPER 7, Python 3.12:

```bash
./setup.sh                       # clones Reaper-MCP v0.8.2, applies the patch, creates .venv
export OPENAI_API_KEY=...
.venv/bin/python agent.py "create a piano track and play a C major chord"
```

In REAPER, run `vendor/Reaper-MCP/reaper_scripts/reaper_mcp_server.lua` (Actions ▸ Load ReaScript) first.

## Tests

GitHub Actions applies the patch to Reaper-MCP v0.8.2 and runs, on every push: the upstream linter and test suite (686 tests), and the tests in `tests/` for the new handlers (masking analysis, playback simulator, Lua handlers). None of them need REAPER.

## Limits

- Pinned to Reaper-MCP v0.8.2; the patch does not apply cleanly to later versions yet.
- Tested by one person on one Linux machine. Plugins that cannot be scripted (sfizz, for example) still need one manual click.
- Most comments and the knowledge base are in Portuguese.

Apache-2.0 licence, the same as Reaper-MCP. See `NOTICE`.
