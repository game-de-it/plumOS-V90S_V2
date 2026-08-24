# V90S RetroArch menu assets and localization

Date: 2026-08-24

## Problem

The released V90S RetroArch configuration pointed to:

```text
assets_directory = "/usr/share/libretro/assets"
```

That directory was absent from both the app-layer build and the live device.
The RetroArch binary contained RGUI, MaterialUI, Ozone, XMB, FreeType, and
translated message support, but the graphical menu icons and the fonts used by
localized menus were not distributed. Selecting XMB or Ozone therefore showed
missing icons, while selecting Japanese could show missing glyphs.

## Change

- Pin `libretro/retroarch-assets` commit
  `73106363e14e34c08a5854b4cfbc29f184e3b783` alongside RetroArch 1.22.2.
- Package the upstream `fonts`, `glui`, `ozone`, `pkg`, `rgui`, `sounds`, and
  `xmb` trees into one immutable
  `/mnt/plumos/share/retroarch/retroarch-assets.squashfs`. The launcher mounts
  it read-only at `/run/plumos/retroarch-assets`. Keeping the 6,999 source
  files in one managed payload avoids thousands of journal operations on SD
  cards while retaining the existing Runtime Update contract for `share/`.
- Keep the assets immutable and app-layer managed; the writable RetroArch
  configuration only points to them.
- Migrate only known legacy asset paths. A user-selected custom asset directory
  is preserved.
- Run that idempotent migration after the original one-time schema gate so
  already configured 1.0.1 devices are repaired on their next launch.
- Require RGUI, MaterialUI, Ozone, XMB, FreeType, and multi-language build
  support.
- Generate and validate a 7,001-entry asset/license checksum manifest so
  incremental release-cache reuse cannot accept a missing or damaged asset
  tree.
- Bundle the upstream asset license and README, and update the English and
  Japanese third-party notices.

## Build and host verification

- RetroArch 1.22.2 PowerVR build: PASS
- menu-driver and multi-language build gates: PASS
- RetroArch component output verification: PASS
- frontend build: PASS
- app-layer 1.0.2 strict assembly: PASS
- app-layer license audit: PASS
- menu-assets tests: 7 PASS

The source asset tree contains 6,999 files and occupies approximately 99 MB.
The deterministic zstd SquashFS is 65,228,800 bytes (about 62.2 MiB). It
includes:

- Ozone icons and `regular.ttf` / `bold.ttf`;
- every packaged XMB icon theme and its font;
- RGUI Japanese `bitmap10x10_jpn.bin`;
- RetroArch `pkg` fallback fonts.

## Live-device verification

The live V90S was updated as a bounded app-layer deployment. Unrelated
generated component differences were excluded. The RetroArch binary, launcher,
factory/diagnostic defaults, official assets, notices, component metadata, and
corresponding root `manifest.json` / `checksums.sha256` entries were updated.

The active user configuration was not replaced. Before launch its SHA-256 was:

```text
8ea6b444d8ada52133602100ecea40e5151fdc7180ad78795dc6ed94fa28cc77
```

After the first repaired launch, its only migration was:

```diff
-assets_directory = "/usr/share/libretro/assets"
+assets_directory = "/run/plumos/retroarch-assets"
```

Changing that one line back in the read-only verification stream reproduced
the original SHA-256 exactly. `menu_driver = "ozone"` and
`user_language = "0"` were preserved.

RetroArch started its Ozone menu as PID `19192` with the new binary and managed
asset path. The Ozone font/icon, XMB font, RGUI Japanese font, and packaged CJK
fallback-font probes were present. The mounted SquashFS exposed all 6,999
assets read-only and the related metadata passed device-side checksum
verification. RetroArch was then stopped
through its PID-validated helper and the frontend returned as
`plumos-controller-ui-fbdev` PID `19304`.

The macOS live-transfer archive initially created 7,043 untracked AppleDouble
`._*` metadata files on ext4. They were not product assets, were removed with a
name-bounded cleanup, and the final count is zero. The 6,999 tracked upstream
files remained checksum-valid.

The user physically confirmed icons in Ozone and XMB, Japanese menu text
without missing glyphs, and return to the frontend.
