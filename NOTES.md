# Notes: problems found and how they were solved

A short English summary of the project log (the full log, in Portuguese, stays private because it is mixed with notes about specific songs).

## Architecture

- **September 2026, first attempt:** my own file bridge (`earlier-bridge/`): a Lua script inside REAPER polls a JSON command file and writes the answer. It worked, but every REAPER function had to be wrapped by hand.
- **Switch to Reaper-MCP:** a survey of community projects on GitHub found xDarkzx/Reaper-MCP, with close to 200 tools and a test suite. I adopted it as the base and kept my own work to extensions.
- **Own agent:** `agent.py` uses the OpenAI Agents SDK, which speaks MCP natively, so the server runs unchanged and only the glue is new code. The SDK's default of 10 turns cut normal tasks in half (create FX, load samples, set parameters, write MIDI), so it is set to 40.

## Problems and fixes

- **Plugins that cannot be scripted:** sfizz does not expose its `.sfz` file as a named config parameter (also reported in another REAPER MCP project). ReaSamplOmatic5000 does (`FILE0`), so drum kits and sampled instruments use one RS5K per sample, loaded by `fx_set_named_config`.
- **A failed batch call wrote into the wrong track:** a call that failed half-way ("fx_index out of range") had already loaded bass samples over the drum track. Lesson for the agent prompt: one destructive action at a time, read the state back, and back up the project before changing what a person played.
- **Duplicated chords lost their notes:** `item_duplicate` gave a new identifier to the MIDI pool line of the item, so the copy pointed to a pool that did not exist. Found by reading the raw item chunk with a diagnostic script.
- **Silent, invisible MIDI away from bar 1:** notes created or edited directly at any position other than the start stayed silent and showed no note marks, even though the data was there. Forced redraws helped confirm the cause but were not enough on their own. The rule that always works: create the item at position 0, write the notes there, then move it with `item_move`.
- **MIDI keyboard armed but silent:** the server used input `-1`, which REAPER reads as "no input". All MIDI devices and channels is `4096 + (63 << 5) = 6112`. `track_arm_midi_keyboard` sets the input, arms the track and turns on monitoring.
- **Two tracks fighting for the same frequencies:** `analyze_masking` compares stems in 1/3-octave bands and time windows and reports the pairs that stay within 6 dB of each other, with the band in Hz and a suggestion.
- **Mixes that sound fine on one system and bad on another:** `simulate_playback_systems` makes loudness-matched versions for typical systems, and the agent then asks the person to listen on their real ones. Measurements guide; the ear decides.

## Checks added while preparing this repository

The upstream test suite enforces two safety rules that two of my handlers broke: destructive track tools must refuse the master track, and every handler that changes the project must record an undo step. Both are fixed in the patch, and the suite runs on every push.
