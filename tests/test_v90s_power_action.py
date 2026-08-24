import pathlib
import subprocess
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
ROOTFS_POWER_ACTION = REPO_ROOT / "scripts/plumos-power-action-rootfs.sh"
APP_POWER_ACTION = (
    REPO_ROOT / "package/frontend-v90s/plumos/bin/plumos-safe-shutdown"
)


class V90SPowerActionTests(unittest.TestCase):
    def test_power_action_scripts_have_valid_shell_syntax(self):
        for script in (ROOTFS_POWER_ACTION, APP_POWER_ACTION):
            subprocess.run(["sh", "-n", str(script)], check=True)

    def test_rootfs_reboot_prefers_orderly_kernel_restart(self):
        source = ROOTFS_POWER_ACTION.read_text(encoding="utf-8")
        self.assertIn(
            'REBOOT_BIN="${PLUMOS_POWER_ACTION_REBOOT_BIN:-/bin/busybox}"',
            source,
        )
        self.assertIn('"$REBOOT_BIN" reboot -f', source)
        self.assertIn(
            "trigger_orderly_reboot || trigger_sysrq b reboot",
            source,
        )
        reboot_action = source[source.index("reboot_action() {") :]
        self.assertIn(
            "*)\n      trigger_orderly_reboot || trigger_sysrq b reboot",
            reboot_action,
        )

    def test_app_layer_fallback_also_prefers_orderly_restart(self):
        source = APP_POWER_ACTION.read_text(encoding="utf-8")
        self.assertIn(
            'APP_POWER_ACTION="$PLUMOS_ROOT/bin/plumos-power-action-v90s"',
            source,
        )
        reboot_action = source[source.index("reboot_action() {") :]
        self.assertIn("run_final_command busybox reboot -f", reboot_action)
        self.assertLess(
            reboot_action.index("run_final_command busybox reboot -f"),
            reboot_action.index("trigger_sysrq b reboot"),
        )


if __name__ == "__main__":
    unittest.main()
