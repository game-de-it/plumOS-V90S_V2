# V90S USB-DAC RetroArch FPS ring-occupancy fix

Date: 2026-08-25

## Scope

Validate the reported progressive FPS loss while RetroArch plays NES content
through a USB DAC on the released v1.0.2 runtime, identify the matching prior
plumOS fix, port it to V90S, and repeat the same physical-device test.

The test device reported Runtime and System `1.0.2`. The attached DAC was:

```text
3302:3365 TTGK Technology Co.,Ltd CX31993 384Khz HIFI AUDIO
ALSA card 1
route: usb_stereo
physical PCM: hw:1,0
```

The test content was launched through the FE backend with RetroArch 1.22.2 and
QuickNES. The ROM stayed only on the user-data partition and is not a release
or repository artifact.

## Reproduction on the released router

The released app-layer plugin SHA-256 was:

```text
6b1097a48efcbd5181940a0f2c0904702fd9f47c569d4708a0b8f2a2e91bd82c
```

The RetroArch route used threaded PowerVR video, `plumos_output`, synchronous
48 kHz audio, and the USB DAC. Framebuffer readback showed:

```text
start:   59.63 FPS
2 min:   57.97 FPS
5 min:   57.97 FPS
```

The user independently observed the displayed value reach 57 FPS. Throughout
the run the USB PCM stayed `RUNNING`, RetroArch RSS stayed at 33,248 KiB, CPU
ticks advanced linearly, and no USB disconnect, ALSA XRUN, or kernel underrun
was recorded. This excludes process growth, CPU overload, and USB removal as
the immediate cause.

The 3,072-frame physical PCM ring reported raw delay values up to 3,138 frames.
The V90S ioplug used `snd_pcm_delay()` as its logical occupancy source. USB
Audio can include URB/FIFO frames beyond the ALSA ring in that value, causing
RetroArch to alternate between logical overfill and blocking.

The matching prior fix is plumOS-MF commit:

```text
b5bd9a884af3bb486d22f71aa5c473654d883849
fix(mf): bound USB audio occupancy to the PCM ring
```

## Implementation

The V90S router now records the negotiated physical buffer size and calculates
logical queued frames as:

```text
physical_buffer_size - snd_pcm_avail_update(physical_pcm)
```

Availability is clamped to the physical ring. Both the ioplug pointer and
delay callback use this bounded occupancy; raw `snd_pcm_delay()` is no longer
used as a logical clock. Existing internal mono mixing, USB stereo, hotplug,
software volume, XRUN recovery, and RetroArch fast-forward behavior remain in
place.

Host verification:

```text
audio-router contract tests: 3 PASS
complete Python suite: 69 PASS
git diff --check: PASS
AArch64 plugin build: PASS
```

The rebuilt plugin SHA-256 is:

```text
6cdb8db69a1bb801e9cb421b04709be13fc076fd7a00adcff13687bdee848914
```

## Live deployment integrity

The plugin, audio-router component manifest, root manifest, and root checksum
entry were staged and read back before formal replacement. The live root
manifest was merged only for the audio-router entry, preserving device-side
PortMaster content and other managed state.

Targeted checksum verification and
`plumos-app-layer-bootstrap validate` passed with `app_layer=ready`. A complete
checksum scan reported only `config/system/settings.json` different from its
factory entry. That mutable user setting predated this deployment and was
intentionally preserved rather than overwritten.

## Post-fix physical result

The same device, DAC, ROM, core, FE backend, and RetroArch configuration were
used again. The running RetroArch process mapped the new plugin and continued
to own `/dev/snd/pcmC1D0p` for the complete run.

Framebuffer readback showed:

```text
start:   60.00 FPS
2 min:   59.99 FPS
5 min:   60.01 FPS
```

The USB PCM remained `RUNNING`, RSS stayed at 32,776 KiB, CPU ticks advanced
linearly, and no USB/ALSA XRUN or underrun appeared. RetroArch was then stopped
with the PID-validating helper, and the framebuffer frontend resumed as one
process.

Result: PASS for eliminating the reproduced USB-DAC FPS decay. Physical audio
quality and hot-unplug/reinsert behavior were not newly reconfirmed in this
specific run and retain their earlier validation status.
