# V90S 20-step low-volume perceptual curve (2026-08-25)

## Problem

The first 12-step perceptual curve made the minimum speaker volume suitably
quiet, but its upper steps were still large enough to make fine adjustment
difficult. The range therefore changes to 20 logical steps while retaining the
same minimum and maximum gain.

## Change

The logical and persistent range is now `0..20`. The audio router applies this
curve before internal-mono or USB-stereo routing:

| Step | Gain per thousand | Amplitude | Approx. dB |
|---:|---:|---:|---:|
| 0 | 0 | mute | -inf |
| 1 | 16 | 1.6% | -35.9 |
| 2 | 20 | 2.0% | -34.0 |
| 3 | 25 | 2.5% | -32.0 |
| 4 | 30 | 3.0% | -30.5 |
| 5 | 38 | 3.8% | -28.4 |
| 6 | 47 | 4.7% | -26.6 |
| 7 | 59 | 5.9% | -24.6 |
| 8 | 73 | 7.3% | -22.7 |
| 9 | 91 | 9.1% | -20.8 |
| 10 | 113 | 11.3% | -18.9 |
| 11 | 140 | 14.0% | -17.1 |
| 12 | 175 | 17.5% | -15.1 |
| 13 | 217 | 21.7% | -13.3 |
| 14 | 270 | 27.0% | -11.4 |
| 15 | 336 | 33.6% | -9.5 |
| 16 | 418 | 41.8% | -7.6 |
| 17 | 520 | 52.0% | -5.7 |
| 18 | 646 | 64.6% | -3.8 |
| 19 | 804 | 80.4% | -1.9 |
| 20 | 1000 | 100% | 0.0 |

Step 1 remains 1.6%, step 20 retains the bit-exact unity-gain fast path, and
volume zero continues to emit software silence without disabling the physical
PCM path.

## Compatibility migration

The settings schema records `volume_steps: 20`. When that marker is absent,
the volume helper treats the saved value as the former 12-step scale and maps
values `0..12` to `0,1,3,5,7,9,12,14,15,17,18,19,20`. The runtime tmpfs value
is migrated the same way when present. Adding the marker and replacing the
volume are atomic and preserve unrelated system settings. Subsequent helper
calls are idempotent and do not remap a 20-step value again.

## Validation status

- exact 21-entry curve, limits, monotonicity, and unity bypass: host test PASS
- all former 12-step values and their one-time mappings: host test PASS
- runtime-value migration and persistence: host test PASS
- existing 20-step marker idempotency and both limits: host test PASS
- complete host suite: 73 PASS
- AArch64 frontend and audio-router builds: PASS
- v1.0.3 strict app-layer assembly and license audit: PASS

The bounded live deployment changed six managed payload files plus the app-layer
manifest. `config/system/settings.json` was not staged or replaced. On service
restart, the device migrated saved/runtime volume `10/12` to `18/20`; a semantic
comparison showed that only `volume: 10 -> 18` and the new `volume_steps: 20`
marker changed. Wi-Fi, brightness, display correction, language, and timezone
were preserved.

- staged and installed payload hashes: PASS
- app-layer manifest and checksum metadata: PASS
- runtime step test `18 -> 17 -> 18`: PASS
- volume backend: fixed DAC `170,170`, runtime/saved value `18`: PASS
- hardware-key daemon and framebuffer frontend restarted: PASS
- complete 5,773-entry checksum scan: only mutable
  `config/system/settings.json` differs, as expected

The user physically tested the internal speaker after the bounded deployment
and confirmed that the volume changes across the 20-step range felt natural.
This closes the physical listening acceptance for the v1.0.4 release input.
