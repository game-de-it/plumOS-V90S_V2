# V90S NES production core selection

Date: 2026-08-24

## Problem

The V90S frontend still carried the initial NES validation definition. It
listed only `retroarch:quicknes`, so the released core selector did not expose
the other production NES cores already shipped in the app layer.

## Change

NES now exposes the same six production profiles used by the related handheld
frontend configuration:

- `retroarch:quicknes`
- `retroarch:fceumm`
- `retroarch:nestopia`
- `picoarch:quicknes`
- `picoarch:fceumm`
- `picoarch:nestopia`

`retroarch:quicknes` remains the default. Existing system and per-ROM
overrides are not reset or rewritten.

## Build and host verification

- `tests/test_frontend_systems.py`: PASS
- frontend build: PASS
- frontend `checksums.sha256`: PASS
- app-layer 1.0.1 assembly: PASS
- app-layer license audit: PASS

A full test discovery run executed 41 tests. Forty passed; the unrelated
asynchronous Wi-Fi recovery test observed its expected `--wifi on` call and
`recover_begin`, but read the log before the background process appended
`recover_complete`.

## Live-device verification

The live 1.0.1 device was updated as a bounded app-layer deployment. Only the
following managed payload and metadata entries changed:

- `config/frontend/systems.json`
- `licenses/frontend-manifest.txt`
- `manifest.json`
- `checksums.sha256`

The deployment preserved `state/frontend/core-overrides.json`; its SHA-256 was
unchanged. After the frontend restarted:

- the frontend process was running;
- the NES selector reported exactly six profiles in the order above;
- the existing effective selection remained `retroarch:quicknes`;
- the QuickNES, FCEUmm, and Nestopia core files were all present;
- the three changed managed entries passed device-side checksum verification.
