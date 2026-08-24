import json
import os
import pathlib
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
HELPER = (
    REPO_ROOT
    / "package/frontend-v90s/plumos/bin/plumos-post-update-reboot"
)
FRONTEND_BUILDER = REPO_ROOT / "scripts/build-frontend.sh"


class V90SPostUpdateRebootTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="plumos-post-update-")
        self.root = pathlib.Path(self.temp.name)
        self.plumos = self.root / "plumos"
        self.state = self.plumos / "update-state"
        self.runtime = self.root / "run"
        self.log = self.root / "post-update.log"
        (self.plumos / "bin").mkdir(parents=True)
        (self.plumos / "share/update").mkdir(parents=True)
        (self.plumos / "Logs").mkdir(parents=True)
        self.state.mkdir(parents=True)
        (self.plumos / "VERSION").write_text("1.0.2\n", encoding="ascii")
        (self.plumos / "share/update/post-update-orderly-reboot.conf").write_text(
            "source_version=1.0.1\ntarget_version=1.0.2\n",
            encoding="ascii",
        )
        self.calls = self.root / "shutdown.calls"
        shutdown = self.plumos / "bin/plumos-safe-shutdown"
        shutdown.write_text(
            "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$PLUMOS_TEST_CALLS\"\n",
            encoding="utf-8",
        )
        shutdown.chmod(0o755)
        self.env = {
            **os.environ,
            "PLUMOS_ROOT": str(self.plumos),
            "PLUMOS_RUNTIME_ROOT": str(self.runtime),
            "PLUMOS_POST_UPDATE_WAIT_SECONDS": "0",
            "PLUMOS_POST_UPDATE_POLL_SECONDS": "0",
            "PLUMOS_POST_UPDATE_LOG": str(self.log),
            "PLUMOS_TEST_CALLS": str(self.calls),
        }

    def tearDown(self):
        self.temp.cleanup()

    def run_helper(self):
        return subprocess.run(
            ["sh", str(HELPER)],
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def write_journal(self, previous="1.0.1", target="1.0.2", status="healthy"):
        (self.state / "runtime-transaction.json").write_text(
            json.dumps(
                {
                    "previous_version": previous,
                    "version": target,
                    "status": status,
                }
            ),
            encoding="utf-8",
        )

    def test_exact_legacy_update_reboots_once(self):
        self.write_journal()
        first = self.run_helper()
        second = self.run_helper()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(
            self.calls.read_text(encoding="utf-8").splitlines(),
            ["--reboot --wait-sec 0 --no-hold-resume"],
        )
        marker = self.state / "post-update-orderly-reboot-1.0.2.done"
        self.assertTrue(marker.is_file())

    def test_pending_health_does_not_reboot(self):
        self.write_journal(status="pending_health")
        (self.state / "runtime-pending.json").write_text("{}\n", encoding="ascii")
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.calls.exists())
        self.assertFalse(
            (self.state / "post-update-orderly-reboot-1.0.2.done").exists()
        )

    def test_other_source_version_does_not_reboot(self):
        self.write_journal(previous="1.0.0")
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.calls.exists())

    def test_full_image_without_journal_does_not_reboot(self):
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.calls.exists())

    def test_helper_and_frontend_builder_have_valid_shell_syntax(self):
        subprocess.run(["sh", "-n", str(HELPER)], check=True)
        subprocess.run(["sh", "-n", str(FRONTEND_BUILDER)], check=True)
        source = FRONTEND_BUILDER.read_text(encoding="utf-8")
        self.assertIn('"$PLUMOS_ROOT/bin/plumos-post-update-reboot"', source)


if __name__ == "__main__":
    unittest.main()
