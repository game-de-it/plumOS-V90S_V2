#!/usr/bin/env python3
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "package/frontend-v90s/plumos/bin/plumos-volume-control"
LEGACY_MAP = [0, 1, 3, 5, 7, 9, 12, 14, 15, 17, 18, 19, 20]


class VolumeControlTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.base = Path(self.tempdir.name)
        self.settings = self.base / "settings.json"
        self.runtime = self.base / "run" / "current"
        self.log = self.base / "run" / "last-apply.log"
        self.amixer = self.base / "amixer"
        self.amixer.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.amixer.chmod(0o755)
        self.env = os.environ.copy()
        self.env.update(
            {
                "PLUMOS_SYSTEM_SETTINGS_JSON": str(self.settings),
                "PLUMOS_VOLUME_RUNTIME_STATE": str(self.runtime),
                "PLUMOS_VOLUME_LOG": str(self.log),
                "PLUMOS_AMIXER": str(self.amixer),
            }
        )

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def run_helper(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(HELPER), *args],
            env=self.env,
            check=False,
            text=True,
            capture_output=True,
        )

    def write_settings(self, volume: int, volume_steps: int | None = None) -> None:
        data = {"version": 1, "wifi_enabled": True, "volume": volume}
        if volume_steps is not None:
            data["volume_steps"] = volume_steps
        self.settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def read_settings(self) -> dict[str, object]:
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_all_legacy_twelve_step_values_migrate_once(self) -> None:
        for old, new in enumerate(LEGACY_MAP):
            with self.subTest(old=old):
                self.write_settings(old)
                result = self.run_helper("get")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), str(new))
                settings = self.read_settings()
                self.assertEqual(settings["volume"], new)
                self.assertEqual(settings["volume_steps"], 20)
                self.assertIs(settings["wifi_enabled"], True)

                second = self.run_helper("get")
                self.assertEqual(second.returncode, 0, second.stderr)
                self.assertEqual(second.stdout.strip(), str(new))
                self.assertEqual(self.read_settings()["volume"], new)

    def test_runtime_value_migrates_and_persists(self) -> None:
        self.write_settings(6)
        self.runtime.parent.mkdir(parents=True)
        self.runtime.write_text("7\n", encoding="utf-8")

        result = self.run_helper("apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_settings()["volume"], 12)
        self.assertEqual(self.runtime.read_text(encoding="utf-8").strip(), "14")

        result = self.run_helper("persist-runtime")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_settings()["volume"], 14)

    def test_twenty_step_limits_and_existing_scale_are_idempotent(self) -> None:
        self.write_settings(20, volume_steps=20)
        self.runtime.parent.mkdir(parents=True)
        self.runtime.write_text("20\n", encoding="utf-8")
        for _ in range(3):
            result = self.run_helper("runtime-up")
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runtime.read_text(encoding="utf-8").strip(), "20")

        for _ in range(25):
            result = self.run_helper("runtime-down")
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.runtime.read_text(encoding="utf-8").strip(), "0")


if __name__ == "__main__":
    unittest.main()
