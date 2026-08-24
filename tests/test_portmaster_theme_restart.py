#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "package/portmaster-v90s/plumos/bin/plumos-portmaster-launch"


class PortMasterThemeRestartTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "plumos"
        self.run_root = Path(temporary.name) / "run"
        self.app_root = self.root / "apps/portmaster"
        self.pm_root = self.app_root / "upstream/PortMaster"
        self.state_root = self.root / "state/portmaster"
        self.bin_root = self.root / "bin"

        (self.app_root / "adapter").mkdir(parents=True)
        self.pm_root.mkdir(parents=True)
        self.state_root.mkdir(parents=True)
        self.bin_root.mkdir(parents=True)
        (self.pm_root / "version").write_text("test-version\n")
        (self.app_root / "adapter/plumos_portmaster_bootstrap.py").write_text("# fake\n")
        (self.root / "VERSION").write_text("test\n")
        self.config = self.state_root / "config/config.json"
        self.config.parent.mkdir(parents=True)
        self.config.write_text('{"theme":"default_theme","theme-scheme":"Dark Mode"}\n')

        self.write_command("plumos-portmaster-runtime", 'exit 0\n')
        self.write_command(
            "plumos-frontend-stop",
            '[ "${1:-}" = status ] && printf "frontend not running\\n"\nexit 0\n',
        )
        self.write_command(
            "plumos-audio-output",
            'printf "mode=test router=test\\n"\n',
        )
        self.write_command("mount", "exit 0\n")
        self.write_command("umount", "exit 0\n")
        self.write_command("sync", "exit 0\n")
        self.write_command(
            "python3",
            """count_file="$PLUMOS_PORTMASTER_RUN_ROOT/test-calls"
count=$(cat "$count_file" 2>/dev/null || printf 0)
count=$((count + 1))
printf '%s\\n' "$count" > "$count_file"
case "${PLUMOS_TEST_RESTART_MODE:-never}:$count" in
  once:1|always:*)
    : > "$PLUMOS_PORTMASTER_APP_ROOT/upstream/PortMaster/.pugwash-reboot"
    ;;
esac
exit 0
""",
        )

        self.env = {
            **os.environ,
            "PLUMOS_ROOT": str(self.root),
            "PLUMOS_PORTMASTER_APP_ROOT": str(self.app_root),
            "PLUMOS_PORTMASTER_RUN_ROOT": str(self.run_root),
            "PATH": f"{self.bin_root}:{os.environ['PATH']}",
        }

    def write_command(self, name: str, body: str):
        path = self.bin_root / name
        path.write_text("#!/bin/sh\nset -eu\n" + body)
        path.chmod(0o755)

    def launch(self, **extra_env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["/bin/sh", str(LAUNCHER)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=10,
            env={**self.env, **extra_env},
        )

    def calls(self) -> int:
        return int((self.run_root / "test-calls").read_text().strip())

    def log(self) -> str:
        return (self.root / "Logs/apps/portmaster.log").read_text()

    def test_stale_marker_is_consumed_without_resetting_theme(self):
        marker = self.pm_root / ".pugwash-reboot"
        marker.touch()
        original_config = self.config.read_bytes()

        result = self.launch()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), 1)
        self.assertFalse(marker.exists())
        self.assertEqual(self.config.read_bytes(), original_config)
        self.assertIn("restart-marker=stale action=consume", self.log())

    def test_new_marker_restarts_the_managed_session(self):
        result = self.launch(PLUMOS_TEST_RESTART_MODE="once")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), 2)
        self.assertFalse((self.pm_root / ".pugwash-reboot").exists())
        self.assertIn("restart-marker=requested count=1 rc=0", self.log())

    def test_restart_loop_is_bounded(self):
        result = self.launch(
            PLUMOS_TEST_RESTART_MODE="always",
            PLUMOS_PORTMASTER_RESTART_LIMIT="2",
        )

        self.assertEqual(result.returncode, 75, result.stderr)
        self.assertEqual(self.calls(), 2)
        self.assertIn("restart limit reached: 2", result.stderr)


if __name__ == "__main__":
    unittest.main()
