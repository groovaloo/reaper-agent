"""Tests for the extensions added to Reaper-MCP v0.8.2.

Run them against the patched server (./setup.sh, or the CI job), without REAPER:
the analysis code is plain numpy, and the Lua side is checked as source.
"""
import pathlib
import unittest

import numpy as np

import reaper_mcp
from reaper_mcp.masking import analyze_masking
from reaper_mcp.playback_sim import SISTEMAS, simular

SR = 44100
ROOT = pathlib.Path(reaper_mcp.__file__).resolve().parents[1]


def tone(hz, seconds=8.0, level=0.3):
    t = np.arange(int(seconds * SR)) / SR
    return level * np.sin(2 * np.pi * hz * t)


class Masking(unittest.TestCase):
    def test_two_tracks_in_the_same_band_are_reported(self):
        res = analyze_masking({"bass": tone(100), "kick": tone(105)}, SR)
        self.assertTrue(res["conflitos"])
        lo, hi = res["conflitos"][0]["banda_hz"]
        self.assertLessEqual(lo, 105)
        self.assertGreaterEqual(hi, 100)

    def test_tracks_far_apart_do_not_fight(self):
        res = analyze_masking({"bass": tone(80), "flute": tone(2000)}, SR)
        self.assertEqual(res["conflitos"], [])

    def test_silent_tracks_are_ignored(self):
        res = analyze_masking({"bass": tone(100), "muted": np.zeros(8 * SR)}, SR)
        self.assertEqual(res["pistas_mudas"], ["muted"])
        self.assertEqual(res["conflitos"], [])


class PlaybackSimulator(unittest.TestCase):
    def test_every_system_keeps_the_same_loudness(self):
        x = tone(100) + tone(1000) + tone(5000, level=0.1)
        ref = np.sqrt((x ** 2).mean())
        for name in SISTEMAS:
            out = simular(x, SR, name)
            self.assertEqual(out.shape, (len(x), 2), name)
            self.assertLessEqual(np.abs(out).max(), 0.95 + 1e-9, name)
            rms = np.sqrt((out ** 2).mean())
            self.assertAlmostEqual(rms / ref, 1.0, delta=0.35, msg=name)

    def test_phone_speaker_loses_the_bass(self):
        x = tone(60) + tone(1500)
        out = simular(x, SR, "telemovel")[:, 0]
        spec = np.abs(np.fft.rfft(out))
        f = np.fft.rfftfreq(len(out), 1 / SR)
        bass = spec[(f > 55) & (f < 65)].max()
        mid = spec[(f > 1450) & (f < 1550)].max()
        self.assertGreater(mid / bass, 100)  # more than 40 dB apart


class LuaHandlers(unittest.TestCase):
    def setUp(self):
        self.lua = (ROOT / "reaper_scripts" / "reaper_mcp_server.lua").read_text(encoding="utf-8")

    def test_named_config_handler_exists_and_records_undo(self):
        self.assertIn("function fx.fx_set_named_config(p)", self.lua)
        self.assertIn("TrackFX_SetNamedConfigParm", self.lua)
        self.assertIn("  fx_set_named_config = true,", self.lua)

    def test_midi_keyboard_arm_refuses_the_master_track(self):
        start = self.lua.index("function track.track_arm_midi_keyboard(p)")
        self.assertIn("get_numbered_track(p)", self.lua[start:start + 120])

    def test_python_tools_are_registered(self):
        fx = (ROOT / "reaper_mcp" / "tools" / "fx_tools.py").read_text(encoding="utf-8")
        tr = (ROOT / "reaper_mcp" / "tools" / "track_tools.py").read_text(encoding="utf-8")
        an = (ROOT / "reaper_mcp" / "tools" / "analysis_tools.py").read_text(encoding="utf-8")
        self.assertIn("fx_set_named_config", fx)
        self.assertIn("track_arm_midi_keyboard", tr)
        for name in ("analyze_masking", "simulate_playback_systems", "producer_knowledge"):
            self.assertIn(name, an)


if __name__ == "__main__":
    unittest.main()
