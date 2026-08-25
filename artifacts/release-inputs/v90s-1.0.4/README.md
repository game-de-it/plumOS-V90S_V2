# plumOS V90S local release inputs 1.0.4

This directory contains the validated, non-emulator build baseline consumed by
`scripts/docker-build.sh release-image --version 1.0.4`.

- component source commit: a47e0edacb91a8a2d4f9939a4b5910999c0b52fd
- KNULLI commit: ac2ededdd3999443da4ba514dac22145d628f735
- GE8300 commit: 3213ecb88a9e9c6813a7a6aafe78da1f055aa050

RetroArch, libretro cores, PicoArch, and standalone emulators are intentionally
not included. The release-image target rebuilds those emulator-related
components from their existing pinned upstream recipes.
