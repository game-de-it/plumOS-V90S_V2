# V90S low-volume perceptual curve (2026-08-25)

## Problem

The logical system-volume range was already limited to 12 steps, but the ALSA
router mapped each step linearly as `step / 12`. Step 1 therefore emitted 8.3%
amplitude (about -21.6 dB), and moving from step 1 to step 2 doubled the sample
amplitude. A user report identified the minimum internal-speaker setting as
still too loud.

## Change

The logical and persistent `0..12` contract is unchanged. The audio router now
uses the following shared perceptual amplitude curve before internal-mono or
USB-stereo routing:

| Step | Gain per thousand | Amplitude | Approx. dB |
|---:|---:|---:|---:|
| 0 | 0 | mute | -inf |
| 1 | 16 | 1.6% | -35.9 |
| 2 | 25 | 2.5% | -32.0 |
| 3 | 40 | 4.0% | -28.0 |
| 4 | 63 | 6.3% | -24.0 |
| 5 | 100 | 10.0% | -20.0 |
| 6 | 158 | 15.8% | -16.0 |
| 7 | 251 | 25.1% | -12.0 |
| 8 | 355 | 35.5% | -9.0 |
| 9 | 501 | 50.1% | -6.0 |
| 10 | 631 | 63.1% | -4.0 |
| 11 | 794 | 79.4% | -2.0 |
| 12 | 1000 | 100% | 0.0 |

Step 1 is 14.3 dB lower than before. Step 12 retains the bit-exact unity-gain
fast path, so maximum volume and its validated fixed internal DAC value remain
unchanged. Volume zero still emits software silence without disabling the
physical PCM path.

## Host validation

- complete unit suite: 70 PASS
- AArch64 audio-router build: PASS
- compile-time gain-table size assertion: PASS
- logical limits, monotonicity, exact table, step-10 target, and unity bypass
  tests: PASS
- built plugin SHA-256:
  `3ea2bf52cc549a17cf9d60aed2534b3275e4fa2189f485afe650b5dd68aea469`

## Bounded live deployment

The test device was at Runtime v1.0.3 with both runtime and saved volume set to
1. Only the audio-router plugin was replaced. The device's existing
`manifest.json` had exactly the plugin entry updated, and
`checksums.sha256` had exactly the plugin and manifest entries updated.
Component metadata and license files were unchanged.

- staged plugin, manifest, and checksum SHA-256 verification: PASS
- user `config/system/settings.json` SHA preserved: PASS
- runtime and saved volume 1 preserved: PASS
- installed plugin SHA-256 matches host: PASS
- frontend framebuffer process and draw-ready marker after restart: PASS
- complete 5,773-entry app-layer checksum scan: only the intentionally mutable
  `config/system/settings.json` differs

Physical listening acceptance for speaker steps 1 through 10 is pending user
confirmation. USB-DAC low-volume behavior should also be sampled because the
logical gain curve is intentionally shared across both routes.
