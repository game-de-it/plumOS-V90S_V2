#!/usr/bin/env python3
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "scripts/build-retroarch-knulli.sh"
APP_LAYER = ROOT / "scripts/build-app-layer.sh"
LAUNCHER = ROOT / "scripts/v90s-retroarch-launch.sh"
FACTORY_CONFIG = (
    ROOT
    / "package/frontend-v90s/plumos/factory-defaults/ra/config/retroarch/retroarch-v90s.cfg"
)
LICENSE_AUDIT = ROOT / "scripts/audit-v90s-license-bundle.sh"
MANAGED_ASSETS = "/run/plumos/retroarch-assets"


class RetroArchMenuAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build = BUILD.read_text()
        cls.app_layer = APP_LAYER.read_text()
        cls.launcher = LAUNCHER.read_text()
        cls.factory = FACTORY_CONFIG.read_text()

    def test_assets_source_and_required_trees_are_pinned(self) -> None:
        match = re.search(r'^assets_ref="([0-9a-f]{40})"$', self.build, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertIn(
            'assets_url="https://github.com/libretro/retroarch-assets.git"',
            self.build,
        )
        self.assertIn(
            "for asset_tree in fonts glui ozone pkg rgui sounds xmb; do",
            self.build,
        )
        self.assertIn("RetroArch-Assets-COPYING", self.build)
        self.assertIn('> "$out_dir/retroarch-assets.sha256"', self.build)

    def test_graphical_menus_and_languages_are_build_gated(self) -> None:
        for option in (
            "--enable-rgui",
            "--enable-materialui",
            "--enable-ozone",
            "--enable-xmb",
            "--enable-freetype",
        ):
            self.assertIn(option, self.build)
        self.assertIn("HAVE_LANGEXTRA = 1", self.build)

    def test_factory_and_app_layer_use_managed_assets(self) -> None:
        self.assertIn(f'assets_directory = "{MANAGED_ASSETS}"', self.factory)
        self.assertIn('retroarch_assets_src="$retroarch_dir/plumos/retroarch/assets"', self.app_layer)
        self.assertIn('"$out_dir/share/retroarch/retroarch-assets.squashfs"', self.app_layer)
        self.assertIn('"share/retroarch/retroarch-assets.squashfs"', self.app_layer)
        self.assertIn("mksquashfs", self.app_layer)
        self.assertNotIn('record_mapped_tree "$retroarch_assets_src"', self.app_layer)
        self.assertNotIn('    "$out_dir/retroarch" \\\n', self.app_layer)
        self.assertIn('"retroarch-assets"', self.app_layer)
        self.assertIn('sha256sum -c "$retroarch_assets_checksums"', self.app_layer)
        self.assertIn("licenses/retroarch/RetroArch-Assets-COPYING", LICENSE_AUDIT.read_text())

    def test_assets_migration_runs_after_existing_schema_gate(self) -> None:
        migration_call = self.launcher.index(
            'set_assets_path_if_legacy "$cfg" \\\n'
            '    "$RETROARCH_ASSETS_MOUNT"'
        )
        existing_schema_branch = self.launcher.index(
            'log "retroarch-launch: config migration already complete"'
        )
        self.assertGreater(migration_call, existing_schema_branch)

    def run_assets_migration(self, original: str) -> str:
        start = self.launcher.index("set_config_string() {")
        end = self.launcher.index("set_core_option_if_missing() {", start)
        functions = self.launcher[start:end]
        with tempfile.TemporaryDirectory() as temporary:
            test_env = {**os.environ, "PLUMOS_ROOT": "/mnt/plumos"}
            if sys.platform == "darwin":
                bin_dir = Path(temporary) / "bin"
                bin_dir.mkdir()
                sed_wrapper = bin_dir / "sed"
                sed_wrapper.write_text(
                    "#!/bin/sh\n"
                    'if [ "${1:-}" = -i ]; then shift; exec /usr/bin/sed -i "" "$@"; fi\n'
                    'exec /usr/bin/sed "$@"\n'
                )
                sed_wrapper.chmod(0o755)
                test_env["PATH"] = f"{bin_dir}:{test_env['PATH']}"
            config = Path(temporary) / "retroarch.cfg"
            config.write_text(original)
            harness = Path(temporary) / "migrate.sh"
            harness.write_text(
                "#!/bin/sh\nset -eu\n"
                + functions
                + f'\nset_assets_path_if_legacy "$1" "{MANAGED_ASSETS}"\n'
            )
            result = subprocess.run(
                ["/bin/sh", str(harness), str(config)],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                env=test_env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return config.read_text()

    def test_legacy_system_assets_path_is_migrated(self) -> None:
        migrated = self.run_assets_migration(
            'assets_directory = "/usr/share/libretro/assets"\nuser_language = "1"\n'
        )
        self.assertIn(f'assets_directory = "{MANAGED_ASSETS}"', migrated)
        self.assertIn('user_language = "1"', migrated)

    def test_previous_empty_managed_path_is_migrated(self) -> None:
        migrated = self.run_assets_migration(
            'assets_directory = "/mnt/plumos/config/retroarch/assets"\n'
        )
        self.assertEqual(migrated, f'assets_directory = "{MANAGED_ASSETS}"\n')

    def test_previous_unmanaged_app_layer_path_is_migrated(self) -> None:
        migrated = self.run_assets_migration(
            'assets_directory = "/mnt/plumos/retroarch/assets"\n'
        )
        self.assertEqual(migrated, f'assets_directory = "{MANAGED_ASSETS}"\n')

    def test_previous_share_asset_tree_is_migrated(self) -> None:
        migrated = self.run_assets_migration(
            'assets_directory = "/mnt/plumos/share/retroarch/assets"\n'
        )
        self.assertEqual(migrated, f'assets_directory = "{MANAGED_ASSETS}"\n')

    def test_custom_assets_path_is_preserved(self) -> None:
        original = 'assets_directory = "/mnt/plumos-user/my-assets"\n'
        self.assertEqual(self.run_assets_migration(original), original)


if __name__ == "__main__":
    unittest.main()
