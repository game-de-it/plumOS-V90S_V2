#!/usr/bin/env python3
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SYSTEMS_JSON = (
    ROOT / "package/frontend-v90s/plumos/config/frontend/systems.json"
)


class FrontendSystemsTests(unittest.TestCase):
    def test_psp_accepts_all_ppsspp_disc_formats(self):
        systems = json.loads(SYSTEMS_JSON.read_text())["systems"]
        psp = next(system for system in systems if system["id"] == "psp")

        self.assertEqual(psp["extensions"], ["iso", "cso", "chd", "pbp"])
        self.assertEqual(psp["launch_profiles"], ["standalone:ppsspp"])
        self.assertEqual(psp["default_launch_profile"], "standalone:ppsspp")

    def test_nes_exposes_production_core_selection(self):
        systems = json.loads(SYSTEMS_JSON.read_text())["systems"]
        nes = next(system for system in systems if system["id"] == "nes")

        self.assertEqual(
            nes["launch_profiles"],
            [
                "retroarch:quicknes",
                "retroarch:fceumm",
                "retroarch:nestopia",
                "picoarch:quicknes",
                "picoarch:fceumm",
                "picoarch:nestopia",
            ],
        )
        self.assertEqual(nes["default_launch_profile"], "retroarch:quicknes")


if __name__ == "__main__":
    unittest.main()
