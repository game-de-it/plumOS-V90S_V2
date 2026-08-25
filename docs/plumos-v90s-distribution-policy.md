# plumOS V90S Distribution Policy

Date: 2026-07-10

This is the living policy document for deciding the overall shape of the
plumOS V90S distribution. Add later decisions here before turning them into
build scripts, image layout changes, or release behavior.

## Current Decision

plumOS V90S is a V90S-specific distribution.

It intentionally uses the proven POWKIDDY StockOS/Batocera low-level runtime as
the hardware baseline, while keeping the user-facing OS behavior under plumOS
control.

The current direction is:

- target only POWKIDDY V90S for now
- use StockOS-derived bootloader, kernel, kernel modules, GPU runtime, audio
  driver/runtime, and hardware-specific input drivers
- manage userspace, init, services, RetroArch, libretro cores, standalone
  emulators, frontend, launchers, settings, logs, and release images from
  plumOS
- treat Armbian and Buildroot as references or component build helpers, not as
  the identity of the final distribution

## Why

The V90S hardware depends on closed or vendor-specific pieces:

- Allwinner A133P boot flow
- StockOS Android boot image and env partitions
- Linux 4.9.191 kernel
- PowerVR GE8300 kernel modules, firmware, and userspace libraries
- fbdev/EGL display route used by RetroArch
- sunxi audio codec driver and mixer behavior
- adc_gamepad and other V90S input devices

Trying to replace all of these before shipping a working distribution would
spend time on low-level bring-up instead of the actual plumOS experience.

The practical path is to freeze the known-good hardware contract first, then
build a clean plumOS-controlled experience above it.

## Proven Baseline

The current known-good Step 2 result is documented in:

```text
docs/validation/2026-07-10-step2-stockos-video-perfect-runtime.md
```

The live-proven runtime used:

```text
kernel: Linux 4.9.191
userspace: Debian GNU/Linux 12 bookworm
GPU: PowerVR Rogue GE8300
RetroArch: 1.22.2
core: QuickNES
video_driver: gl
video_context_driver: mali_fbdev
video_refresh_rate: 58.917103
video_threaded: true
vrr_runloop_enable: true
audio_driver: alsa
audio_device: plumos_output
internal physical PCM: hw:0,0
```

User-visible result:

```text
fps, scrolling, and audio pitch are perfect.
```

This result is the current runtime anchor. Future changes should preserve this
path unless there is a deliberate replacement with equal or better real-device
evidence.

## Ownership Boundary

### Vendor Runtime

The vendor runtime is the hardware-enabling layer. It may be extracted from
StockOS/Batocera and prepared by plumOS tooling, but it is not treated as
plumOS-owned source.

Vendor-runtime responsibilities:

- `boot0`
- `boot_package`
- env partitions
- Android `boot.img`
- kernel image and initramfs behavior from StockOS
- Linux 4.9.191 kernel modules
- PowerVR GE8300 kernel modules
- PowerVR firmware and userspace GL/EGL libraries
- low-level display route required for `mali_fbdev`
- low-level ALSA codec driver behavior
- low-level V90S input devices such as `adc_gamepad`
- USB Wi-Fi kernel module support where needed for development access

The vendor runtime should be versioned as a stable input. The current vendor
runtime ID is:

```text
v90s-stockos-r1
```

Use this ID as the durable hardware-baseline name unless the underlying
StockOS-derived low-level runtime is intentionally replaced.

Recommended paths:

```text
raw artifact path:      artifacts/vendor/v90s-stockos-r1/
prepared output path:   output/vendor/v90s-stockos-r1/
manifest:               output/vendor/v90s-stockos-r1/vendor-runtime.manifest
display name:           V90S StockOS Vendor Runtime r1
```

The existing compatibility path may remain as a transitional alias:

```text
output/vendor/stockos-runtime
```

When this layer changes, record:

- source image or device source
- extraction command or script
- captured partition/runtime inventory
- hashes
- real-device validation result

The vendor manifest should include at least:

```text
id=v90s-stockos-r1
source=POWKIDDY V90S StockOS/Batocera-derived runtime
captured_at=2026-07-10
kernel=Linux 4.9.191
boot_model=a133-b6
gpu=PowerVR GE8300
display_route=mali_fbdev
known_good_step2=yes
known_good_doc=docs/validation/2026-07-10-step2-stockos-video-perfect-runtime.md
```

plumOS release versions and vendor runtime versions are separate. Normal
development should advance plumOS versions while keeping the vendor runtime
fixed:

```text
plumOS 0.1.0 + v90s-stockos-r1
plumOS 0.2.0 + v90s-stockos-r1
```

Image names may include the vendor ID when useful:

```text
plumos-v90s-dev-20260710-vendor-r1.img
plumos-v90s-ra-20260710-vendor-r1.img
plumos-v90s-release-0.1.0-vendor-r1.img
```

Create `v90s-stockos-r2` only if one of these is true:

- a different StockOS image or device source is used
- `boot.img`, kernel, modules, PowerVR runtime, audio runtime, or input runtime
  changes
- a low-level display/audio/input replacement is required
- the new runtime has equal or better real-device validation than
  `v90s-stockos-r1`

### plumOS Runtime

The plumOS runtime is the distribution behavior and user experience layer.

plumOS-owned responsibilities:

- rootfs contents
- init scripts and services
- overlay and writable storage policy
- `/tmp`, `/run`, `/dev`, `/proc`, `/sys`, `/boot`, `/mnt/share` setup
- SSH and development access policy
- RetroArch build and launch policy
- libretro cores
- standalone emulators
- frontend
- hotkeys
- safe process stop/restart behavior
- audio policy and volume UI
- brightness UI
- controller mapping and user-facing input policy
- save/state/screenshot/log directories
- user settings persistence
- release image assembly
- license and notice files

This layer should be reproducible from the repository and ignored local inputs.

## Naming Rules

Use hardware-accurate names in plumOS-facing paths.

Preferred plumOS names:

```text
sdl2-powervr
plumos-sdl2-powervr
PowerVR GE8300
vendor-runtime
```

Compatibility names may remain where upstream or vendor code requires them:

```text
SDL_VIDEODRIVER=mali
video_context_driver=mali_fbdev
```

Do not rename compatibility settings casually; document them as compatibility
names instead.

## Distribution Shape

The current four-partition update behavior is defined by:

```text
docs/plumos-v90s-update-contract.md
```

It preserves the live flat `/mnt/plumos` runtime ABI, accepts versioned update
archives through p4 `/mnt/plumos-user/updates`, keeps exactly one previous
Runtime Update backup, and uses the fixed p1 A/B slots for System Updates.
Kernel, DTB, boot0, boot package, and p2 initramfs updates remain full-image
operations.

The storage rationale and migration history are recorded in:

```text
docs/v90s-ext4-runtime-fat32-userdata-update-design.md
```

The adopted storage direction reserves ext4 for the device-managed runtime,
Linux-specific state, configuration, and emulator state that is not explicitly
content-local. FAT32 is the user-managed interchange area for ROMs, BIOS,
scraped images, user themes, screenshots, media, custom content, update
packages, and explicit import/export directories. The authoritative RetroArch
factory configuration deliberately keeps saves and states below the active ROM
directory, sorted by content directory and core. RA saves therefore live on SD2
when SD2 supplies the ROMs, and on p4 when SD1 supplies them. PicoArch and
standalone save ownership remains runtime-specific on p3.

The adopted partition layout is deliberately smaller than the historical
StockOS-compatible layout:

```text
raw boot area                  vendor-compatible boot0 and boot_package offsets
p1 PLUMBOOT    FAT16  1024 MiB       boot assets and A/B system SquashFS
p2 BOOT        raw      64 MiB       fixed kernel, DTB, and plumOS initramfs
p3 PLUMOS_SYS  ext4   1664 MiB seed  expand to 8192 MiB on first boot
p4 PLUMOS      FAT32  not in seed    create through the final usable SD sector
```

The V90S boot logo is a repository-owned release asset at
`package/boot-assets-v90s/bootlogo.bmp`. It must remain a 640x480, 24-bit,
uncompressed Windows 3.x BMP. The image assembler overwrites the vendor
runtime copy with this asset and verifies the exact bytes in p1, so rebuilding
the vendor runtime cannot restore an older logo.

This layout removes external `env`/`env-redund`, raw p5 SquashFS, and p6
BATOCERA partitions. The boot package supplies an immutable default environment
that loads p2, while the p2 initramfs verifies and loop-mounts a system image
from p1. Capacity units are exact: `1 GiB` means `1024 MiB` and the final p3 is
`8192 MiB`. The compact release seed is about 2.64 GiB and contains only p1-p3.
On the first V90S boot, the p2 initramfs relocates the backup GPT, expands p3,
creates p4, formats it as FAT32, and installs the portable user-data tree. The
minimum supported physical SD card is a marketed 16 GB card. Manufacturer and
controller reserve differences are allowed down to 14 GiB (14,336 MiB) of
reported capacity; this still leaves about 4.9 GiB for p4 after p3 reaches
8,192 MiB. This process must be idempotent,
resume safely after power loss, and never blindly format an existing p4 with
unknown or user data. Before provisioning, a host sees only `PLUMBOOT`; after a
successful V90S boot, Windows and macOS should mount only `PLUMBOOT` and
`PLUMOS`. p1 FAT16 is fixed by the validated vendor boot-resource contract.

### System, Runtime, and User Data

The basic Linux system belongs in the read-only SquashFS selected from p1. It
contains init and mount policy, diagnostic tools, vendor runtime integration,
PowerVR/audio/input startup, Wi-Fi/SSH support, the update engine and public
key, default templates, and base-system notices.

The plumOS-managed application runtime belongs on p3 ext4 at `/mnt/plumos`.
It contains the frontend, RetroArch, cores, PicoArch, standalone emulators,
PortMaster integration, plumOS libraries, factory defaults, and device-owned
configuration/state. This flat path is a compatibility ABI and is updated only
by the transactional Runtime updater.

The portable user-data area belongs on p4 FAT32 at `/mnt/plumos-user`. It holds
ROMs, BIOS, scraped images, user themes, screenshots, media, explicit
import/export trees, and unopened update archives. It is the only volume users
normally edit from Windows or macOS. Active device state and executables must
not be run directly from p4.

FAT32 limitations on p4 must be treated as part of the ABI:

- no per-file Unix ownership or executable bits
- no native symlink or hardlink support
- weaker case-sensitivity behavior than Linux filesystems
- no safe assumption that upstream Linux library trees can be copied unchanged

For that reason, executables, low-level vendor libraries, and symlink-dependent
runtime trees stay in the System SquashFS or p3 ext4. p4 is an interchange and
content boundary, not the active Linux runtime.

### FAT32 Write-Safety Contract

The normal release-update path remains an offline copy from Windows or macOS
while V90S is powered off. Live ADB deployment and network-based application
updates are development/runtime exceptions and must use a stricter write
contract:

- verify the complete source artifact before touching p3 or p4
- calculate the changed-file set before stopping the frontend
- keep ADB and SSH alive as recovery paths
- quiesce known persistent-storage writers, including the frontend, hardware-key daemon,
  emulator sessions, FTP, and Samba
- stage transfer archives and metadata under `/run`, not on FAT32
- write payloads in bounded chunks, then `sync` and SHA-256 verify every chunk
- commit `manifest.json` and `checksums.sha256` only after all payload chunks
  have verified
- restore only services that were running before the deployment
- abort immediately if `/mnt/plumos` or `/mnt/plumos-user` is absent or has
  become read-only

Frequent frontend state replacements, such as favorites, recent games, resume
state, core overrides, and the ROM library index, must use a temporary sibling
file followed by this durability sequence:

```text
write -> fflush -> fsync(file) -> close -> rename -> fsync(parent directory)
```

If the vendor FAT implementation rejects directory `fsync` with `EINVAL`, the
implementation may use a full `sync` as the compatibility fallback. Failure at
any other stage must be reported rather than silently accepting the new state.

Large in-device installers such as PortMaster must fully stage and sync the new
tree before switching `upstream`, preserve the previous tree until the switch is
complete, sync the parent directory after each rename/removal, and durably write
their installed-version metadata. The PortMaster GUI launch boundary must also
`sync` completed game installations before control returns to the frontend.

Filesystem repair is not part of a live deployment. Never run `fsck.fat`
against mounted p4; repair belongs to the bounded pre-mount boot path or an
offline host workflow.

Launch wrappers in the squashfs should define the app-layer environment
explicitly, including:

```text
PLUMOS_HOME=/mnt/plumos
PATH=/mnt/plumos/bin:...
LD_LIBRARY_PATH=/mnt/plumos/lib:...
RETROARCH_CONFIG_DIR=/mnt/plumos/config/retroarch
```

RetroArch directory settings must not silently resolve to
`/root/.config/retroarch`. V90S launch-time migration owns only unset,
`default`, `nul`, and legacy `/root`/tilde defaults; an explicit custom path
chosen by the user must be preserved. The canonical layout is:

```text
/mnt/plumos/config/retroarch   RA configuration, playlists, overlays, filters
/mnt/plumos/config/shaders     GLSL shader presets and source files
/mnt/plumos/bios               system/BIOS files
/mnt/plumos/Saves              RA fallback and PicoArch save root
/mnt/plumos/States             RA fallback state root
/mnt/plumos/Screenshots        screenshots
/mnt/plumos/Recordings         recordings
/mnt/plumos/Images/retroarch   RetroArch thumbnails
/mnt/plumos/Logs/retroarch     logs and runtime logs
/run/plumos/cache/retroarch    disposable cache; never persistent FAT data
```

Read-only system assets and databases may remain under `/usr/share/libretro`.
The launcher must create writable targets before starting RetroArch and keep
`config_save_on_exit` compatible with this layout.

The factory default enables content-directory and both content/core sorting for
RA saves and states. A GB ROM launched with Gambatte therefore writes below
`roms/GB/GB/Gambatte/`. The append-config paths under `/mnt/plumos/Saves` and
`/mnt/plumos/States` remain valid fallbacks when a user disables content-local
storage; the launcher must not override that user choice.

Normal RetroArch launch must not run the early bring-up diagnostic sweep or
force repeated full-filesystem synchronization. Mount/input/ALSA/PowerVR,
RetroArch feature, dmesg, and ROM-hash collection belongs behind the explicit
`PLUMOS_V90S_RETROARCH_DIAGNOSTICS=1` switch. Per-log `sync` is separately
diagnostic-only through `PLUMOS_V90S_RETROARCH_SYNC_LOGS=1`; safe shutdown and
bulk-deploy boundaries remain responsible for normal filesystem durability.
Persistent RetroArch config migrations must be versioned and idempotent, not
rescanned on every game launch. Per-game save/state destinations belong in the
volatile append-config so normal launch does not rewrite the user's main config.
Generated app-runtime SONAME links must be signature-cached per boot; individual
emulator launches must not rebuild the complete compatibility map when its
signature is unchanged. Background prewarming must not leave an unreaped child
under the vendor PID 1 or move noticeable latency into frontend startup.

The physical Power key is a system-wide UI input, not an FE-only shortcut.
The always-running hardware-key service owns the `axp2202-pek` input device.
When the normal frontend owns `/dev/fb0`, the event is delegated to the FE's
native power menu. While RetroArch, PicoArch, a standalone emulator, or an App
owns the display, the service launches a single global power-menu overlay. The
overlay must snapshot the visible framebuffer, pause only processes that hold
V90S display device descriptors, restore every framebuffer page on cancel, and
resume exactly the PIDs it paused. It must not stop SSH, ADB, or unrelated
diagnostic processes. Overlay instances must never replace the normal FE ready
marker.

Pausing a display owner can leave its physical ALSA PCM in XRUN while the
application's logical `plumos_output` PCM remains running. The plumOS ALSA
ioplug must recover XRUN/SUSPENDED physical streams, restore the internal DAC
gain, discard the matching lost logical queue once, and let the application
submit fresh audio. Recovery must not treat unrelated device errors as XRUNs.
This shared rule applies to callback-driven SDL clients such as PPSSPP and to
direct ALSA clients such as standalone YabaSanshiro; per-emulator audio restart
fallbacks are not the release design.

Power actions are a special case. The frontend may expose a compatibility
entry point in the p3 runtime, but the final Reboot/Shutdown implementation
must live in the system squashfs and run without depending on `/mnt/plumos`.
After the user confirms Reboot or Shutdown, the frontend must immediately
switch to a non-interactive power-action screen. Normal navigation, volume,
power, and quit input must not change that screen while filesystems are being
quiesced. If the power-action command fails synchronously before it is
scheduled, the frontend may restore the previous menu and report the failure.
For the same reason, the system squashfs/rootfs owns the first writable mount of
p4 `PLUMOS`: before mounting p4 read-write, init should run a bounded
`fsck.fat -a`/`dosfsck -a` pass when the target is FAT32/vfat and the tool is
available. If the check reports an unrecoverable error or times out, the init
path should avoid a normal writable app-layer mount instead of continuing to
write into a suspicious FAT filesystem.

Before the final sysrq reboot or poweroff, that rootfs-owned helper should:

- stop SD2 bind mounts under `/mnt/plumos/roms` and `/mnt/plumos/bios`
- stop app-layer writers such as the frontend, FTP, Samba, RetroArch, and
  app-layer launch wrappers
- stop remaining processes only when their executable, working directory, or
  open file actually holds p3 or p4; an unrelated SSH diagnostic session must
  not be selected merely by process name
- write final transient logs under `/run`, not into the FAT32 app layer
- sync filesystems
- unmount p4 aliases such as `/boot`, `/mnt/plumos/Images`, and user themes
  before `/mnt/plumos-user`, then unmount p3 `/mnt/plumos`
- ask SysRq to sync and remount remaining filesystems read-only after explicit
  unmount attempts
- only then trigger sysrq reboot or poweroff

The p3 runtime helper should therefore be a thin compatibility wrapper
around a rootfs command such as:

```text
/usr/sbin/plumos-power-action
```

This keeps the Windows/macOS-friendly update partition from being the final
executor during power loss-sensitive operations. If the rootfs helper is absent
on an old development image, that should be treated as a compatibility gap, not
as the release design.

The active p1 FAT slot must never be replaced while its SquashFS is the backing
file for the root loop device. System Update writes only the inactive slot,
verifies its image and metadata, and records pending/active state on p3. Direct
live replacement of active p1 files remains unsupported.

The p3 runtime should include release metadata:

```text
VERSION
manifest.json
checksums.sha256
COMPAT_VENDOR=v90s-stockos-r1
```

At boot or frontend startup, plumOS should verify the runtime metadata well
enough to detect obvious partial copies or vendor-runtime mismatches. If the
metadata is invalid, the system should report the problem clearly in logs and on
the development console instead of silently rewriting user configuration.

## Build System Direction

The build entry point is:

```sh
./scripts/docker-build.sh
```

The build system should be shaped like the MMF workflow:

- Docker-based cross-build and packaging environment
- explicit targets for vendor runtime preparation
- explicit targets for command-line userland tools
- explicit targets for Wi-Fi/FTP/SFTP/Samba/ADB network service payloads
- explicit targets for RetroArch
- explicit targets for libretro cores
- explicit targets for standalone emulators
- explicit targets for frontend
- explicit targets for rootfs and SD image assembly
- explicit targets for p3 runtime packaging
- signed Runtime/System update package generation
- full SD-root style packages for first installs
- update packages copied through p4 and applied transactionally
- manifests and hashes for generated artifacts

Armbian and Buildroot can remain useful references, but they should not force the
final distribution structure.

### Build System Completion Plan

The current build scripts started as Step 1/Step 2 bring-up tooling. They should
now be reshaped into a distribution build system with a clear build graph and
clear artifact ownership.

`scripts/docker-build.sh` is the only official user-facing build entry point.
Helper scripts may still exist under `scripts/` or
`docker/plumos-v90s-toolchain/scripts/`, but normal documentation and release
instructions should call them through `scripts/docker-build.sh`.

The official target set should become:

```text
image              build the Docker toolchain image
shell              open an interactive toolchain shell
vendor-runtime     prepare v90s-stockos-r1 from artifacts/
userland           build BusyBox and command-line tools for the app layer
network-services   build Wi-Fi/FTP/SFTP/Samba/ADB payloads for the app layer
sdl2-powervr       build the patched SDL2 PowerVR compatibility payload
retroarch          build RetroArch for the V90S PowerVR fbdev route
cores              build supported libretro cores
quicknes           compatibility alias for cores or one-core development
picoarch           build V90S PicoArch/PICO payloads
standalone         build supported standalone emulators
frontend           build the plumOS frontend
system-rootfs      build the read-only Linux system squashfs
app-layer          assemble the p3 ext4 plumOS runtime tree
update-package     assemble a signed Runtime or System update archive
sd-image           assemble the complete V90S SD-card image
release            assemble full and update-only release packages
all                build the normal release chain
```

Legacy or transitional targets may remain for bring-up work, but they must be
named as such:

```text
rootfs             transitional alias for system-rootfs
stockos-image      transitional alias for sd-image while the partition contract
                  is still StockOS/Batocera-compatible
knulli-image       legacy investigation target only
```

Implementation naming rule:

- plumOS-facing RetroArch artifacts use `retroarch-powervr` and
  `output/retroarch-powervr`
- `retroarch-knulli` remains only as a compatibility alias or legacy
  investigation name
- KNULLI source paths may still appear where the file is genuinely a reference
  patch/source input
- live device transfer should use `live-transfer-retroarch-powervr.sh` unless a
  historical validation note explicitly requires the old KNULLI-named helper

The build graph should be:

```text
artifacts/vendor/v90s-stockos-r1/
  -> vendor-runtime
  -> system-rootfs
  -> app-layer
  -> update-package
  -> sd-image
  -> release

source pins and local patches
  -> userland
  -> network-services
  -> sdl2-powervr
  -> retroarch
  -> cores
  -> picoarch
  -> standalone
  -> frontend
  -> app-layer
```

`vendor-runtime` must prepare the stable hardware baseline:

- default input: `artifacts/vendor/v90s-stockos-r1/`
- default output: `output/vendor/v90s-stockos-r1/`
- compatibility alias: `output/vendor/stockos-runtime`
- manifest: `output/vendor/v90s-stockos-r1/vendor-runtime.manifest`
- hashes: `output/vendor/v90s-stockos-r1/SHA256SUMS`

The prepared vendor runtime should include the StockOS-derived boot and
hardware-enabling pieces only. It should not become a generic place for
plumOS-built applications.

`system-rootfs` must build the read-only squashfs. It should contain:

- init
- mount and app-layer discovery logic
- `/tmp`, `/run`, `/dev`, `/proc`, `/sys`, `/boot`, and `/mnt/plumos` setup
- vendor runtime startup glue
- PowerVR, audio, and input initialization
- development-mode Wi-Fi and SSH support
- safe process stop/restart helpers
- minimal diagnostics and recovery console
- base Python 3 runtime, `venv`, and `pip` tooling for user-managed Python apps
- launch wrappers that execute applications from the app layer
- default configuration templates
- base notices and licenses

Release `system-rootfs` builds must not contain user ROMs, user Wi-Fi
credentials, or normal app-layer payloads such as RetroArch, libretro cores,
frontend, PicoArch, and standalone emulators. Development profiles may bundle a
test ROM or temporary payload only when the profile name makes that explicit.

`app-layer` must assemble the FAT32-visible plumOS tree. It should collect:

- BusyBox and command-line userland tools
- Wi-Fi/FTP/SFTP/Samba network service payloads
- RetroArch
- libretro cores
- PicoArch/PICO payloads
- standalone emulators
- frontend
- user-created Python virtual environments, wheel caches, and Python app modules
- plumOS-owned private libraries
- default and user-editable config directories
- themes and assets
- ROM, BIOS, saves, states, screenshots, and logs directories
- license notices for bundled app-layer components
- update metadata

plumOS-authored code, scripts, configuration, and packaging logic are released
under the repository MIT License. Every app-layer build must include that
license and the repository notice under `/mnt/plumos/licenses`.

The plumOS MIT License does not relicense vendor or third-party payloads.
POWKIDDY StockOS/Batocera-derived runtime files, RetroArch, libretro cores,
standalone emulators, firmware, fonts, and libraries retain their respective
source licenses and notices. Release packaging must preserve those notices
alongside the MIT license rather than replacing them with one project-wide
license declaration.

The app-layer network service controller owns the user-facing Wi-Fi and SSH
service state alongside FTP, SFTP, Samba, and ADB so the frontend, logs, and
troubleshooting view all agree. On V90S the Wi-Fi path must assume an external
USB dongle rather than internal Wi-Fi, and scan/connect actions must return a
bounded failure when no dongle or no supported interface is present.

`Network Settings -> Wi-Fi` controls the running USB Wi-Fi connection through
`plumos-network-control --wifi on|off` and persists the user's requested state
as `wifi_enabled` in `/mnt/plumos/config/system/settings.json`. Boot-time Wi-Fi
bring-up must eventually honor the same key; while the legacy rootfs
`v90s-network-ssh-init` hook remains, this is a known migration boundary rather
than a separate source of truth.

`Network Settings -> INFORMATION` must refresh and read the V90S runtime status
from `/run/plumos/network-control/wpa_status.txt`. The frontend passes that same
path to `plumos-network-control` as `PLUMOS_WPA_STATUS`, so producer and consumer
cannot silently diverge. `/mnt/plumos/config/network/wpa_status.txt` is a
persistent troubleshooting mirror, not the live frontend source. The older
`/tmp/wpa_status.txt` path is A30/MMF compatibility history and is not the V90S
release default.

`Network Settings -> NW Service` checkboxes are persistent service toggles, not
momentary status lamps. Turning a checkbox ON must start the service now and
write `*_enabled=1` so boot-time `plumos-network-services start-enabled` starts
it on the next boot. Turning it OFF must stop the service now and write
`*_enabled=0` so the next boot leaves it disabled. The frontend should display
the saved `enabled=` value from `plumos-network-services status`, while the
status text must still report the real runtime state using exact PID-file and
`/proc/<pid>/comm` or `/proc/<pid>/cmdline` checks.

The app-layer controller may start or adopt the OpenSSH daemon supplied by the
system rootfs, but the visible SSH control command is still:

```text
/mnt/plumos/bin/plumos-network-services start|stop|status ssh
```

SSH login environments must prefer plumOS command tools:

```text
PATH=/mnt/plumos/bin:/mnt/plumos/gnu/bin:...
```

SFTP may provide an app-layer `sftp-server` payload, but it depends on the same
SSH service state. FTP, SSH, Samba, and ADB stop/restart logic should use PID
files plus `/proc/<pid>/cmdline` or `/proc/<pid>/comm` checks before
terminating processes.

The `network-services` artifact must be independently deployable for its stated
service set. In particular, it must include the BusyBox binary and `tcpsvd` /
`ftpd` wrappers required by FTP rather than assuming a separate userland copy
already exists on the FAT32 partition. Rebuilding or copying network services
must not leave an enabled FTP checkbox with a `not_installed` runtime.

An associated USB Wi-Fi link without an IPv4 address is not a connected runtime
state. `plumos-network-control --wifi on` should renew DHCP in that state and
rerun idempotent startup for enabled network services after IPv4 becomes
available. Samba may persist as enabled while no IPv4 exists, but its runtime
state should report `waiting_network` and start after address acquisition.

USB hub or dongle disconnects may remove the Wi-Fi interface and its IPv4
address while a surviving `wpa_supplicant` later reassociates without rerunning
the one-shot DHCP client. While `wifi_enabled=true`, plumOS must therefore keep
a blocking kernel-uevent monitor for wireless-interface `add` events. Each
event is coalesced and invokes one bounded `plumos-network-control --wifi on`
recovery after a short settle delay. Turning Wi-Fi OFF must stop the monitor,
and an absent dongle must not cause periodic polling or an unbounded reconnect
loop. Starting the monitor after boot enumeration must also schedule one
background recovery when the saved Wi-Fi state is ON. This initial recovery
closes the cold-plug event gap without delaying frontend startup.

Some Realtek USB Wi-Fi adapters expose a read-only driver disk before exposing
their wireless interface. The verified UGREEN AC650 / RTL8811CU path starts as
USB ID `0bda:1a2b`, product `Realtek DISK`, then changes to `0bda:c811` after a
SCSI eject. The app-layer network controller may perform this bounded mode
switch before module-alias detection, but only for this exact USB ID and only
for the `sr*` device below the matching USB sysfs node. Generic USB storage
must never be ejected. A matching USB `add` event may trigger the existing
coalesced recovery path while Wi-Fi is enabled; no new periodic polling loop is
introduced.

The system-rootfs OpenSSH configuration must route the SFTP subsystem through
`/mnt/plumos/ssh/libexec/sftp-server`. This lets the SFTP checkbox enable or
disable the app-layer server path without stopping the shared SSH listener.
SSH process adoption and status checks must recognize an actual `[listener]`
process, not an authenticated child or a stale PID file.

USB cable diagnostics are a separate path from Wi-Fi/SSH. With the current
StockOS-derived kernel, USB Ethernet and USB ACM serial are not available, so
the supported file-transfer cable path is USB Disk Mode plus a command mailbox
on p4 `PLUMOS`. USB Disk Mode directly exports the p4 FAT32 block device, never
p3 `/mnt/plumos`. Before gadget binding, it must stop FTP/SFTP/Samba and ADB
without changing their persistent enabled state, release SD2 and p4 content
bind mounts, sync, and cleanly unmount `/mnt/plumos-user`. If p4 remains busy,
the operation must fail rather than force-unmount it or stop SSH.

After host eject and cable disconnect, unbind the gadget, run a bounded FAT
check, remount p4 at `/mnt/plumos-user`, validate `.plumos-ready`, restore p4
content bindings and any SD2 overlay, then restart only services that were
enabled before entry. This gives the host full p4 capacity for ROMs, BIOS,
media, and `updates/` while ensuring the PC and V90S never mount p4
concurrently. The mailbox may execute an explicitly armed `commands/run.sh`
after remount and write output under `results/`.

The supported interactive USB command path is standard ADB over the kernel's
FunctionFS/configfs gadget support. The app layer should ship the `adbd`
userspace daemon and expose it through:

```text
/mnt/plumos/bin/plumos-network-services start|stop|status adb
/mnt/plumos/bin/plumos-adbd start|stop|status
```

ADB is a development-access service and should default to OFF unless a
development profile explicitly enables it. The initial V90S daemon is no-auth
because the StockOS-derived userspace has no Android framework key-management
stack; the frontend and docs must describe it as a trusted-host-only local USB
debugging path.

Host-side V90S development should use `scripts/v90s-adb.sh`. The helper must
select one current ADB installation instead of allowing older Android SDK and
package-manager copies to start competing servers. On macOS, it may restart
only the host ADB server when IOKit still enumerates `plumOS V90S ADB` but the
ADB transport list is empty. This is host transport recovery, not a device-side
fallback and must not restart the V90S, its frontend, or unrelated services.
The validated macOS host version is ADB 36.0.2; ADB 35.0.2 failed to rediscover
the still-enumerated gadget after a USB read error.

Device-side ADB status must distinguish an active configured transport from an
enabled gadget waiting for a USB host. `udc_state=configured` or `suspended`
maps to `running`; a bound gadget with another UDC state maps to `waiting_usb`.
The persistent FE checkbox continues to represent `adb_enabled`, independently
of this live status.

When ADB is enabled, device-side recovery may listen for kernel netlink uevents
and rebind the plumOS gadget after an `android_usb` `USB_STATE=DISCONNECTED`
event. It must not use a periodic timer or restart the frontend, SSH, audio, or
an otherwise healthy `adbd` process. Recovery must re-check `adb_enabled` after
a short controller-settle delay, coalesce duplicate events, and refuse to take
the UDC from another gadget. Explicit ADB OFF and USB Disk Mode must stop the
listener before unbinding so user intent is not undone by recovery.

The app-layer output should use a stable tree layout under:

```text
output/app-layer/v90s/
```

The on-device mount path should be:

```text
/mnt/plumos
```

The release package paths are:

```text
output/images/plumos-v90s-four-partition-VERSION.img
dist/updates/plumos-v90s-runtime-VERSION.tar.gz
dist/updates/plumos-v90s-system-VERSION.tar.gz
```

or archive equivalents generated from those directories.

The app-layer metadata must include:

```text
VERSION
manifest.json
checksums.sha256
COMPAT_VENDOR
complete
RUNTIME_ABI
```

`COMPAT_VENDOR` must be `v90s-stockos-r1` until the vendor runtime is
intentionally revised.

`complete` is true only when the supported app-layer inputs are all present and
`missing_optional` is empty. Release packaging must reject partial app-layer
outputs even when those outputs are useful for an incremental development
deployment.

User content directories in p4 FAT32 should follow the
StockOS/Batocera lowercase convention for content roots:

```text
/mnt/plumos-user/roms/
/mnt/plumos-user/bios/
```

The rootfs bootstrap binds these paths onto `/mnt/plumos/roms` and
`/mnt/plumos/bios`; the frontend treats the bound `/mnt/plumos/roms` path as
the single ROM root. System-specific folder compatibility belongs in
`config/frontend/systems.json` through `directory_aliases`; for example NES can
recognize both the Miyoo-style `FC` directory and the EmulationStation-style
`nes` directory under the same lowercase root:

```text
/mnt/plumos/roms/FC/
/mnt/plumos/roms/nes/
```

Do not revive a top-level `/mnt/plumos/Roms` fallback for V90S release behavior.
If a migration helper is needed later, make it explicit and one-shot rather than
adding another permanent scan root.

Scraped or user-supplied frontend artwork physically follows the existing
plumOS A30/MMF convention so artwork can be shared across devices:

```text
/mnt/plumos-user/Images/<system>/<rom-relative-stem>.png
/mnt/plumos-user/Images/nes/Super Mario Bros..png
```

The bootstrap projects this tree at `/mnt/plumos/Images`. The thumbnail scraper
writes through that stable runtime path, and the frontend resolves thumbnails
through each system's `artwork.lookup` entries.

Every build target that emits a reusable artifact must emit checksums and a
manifest. Text manifests are acceptable for intermediate artifacts, but release
artifacts should have machine-readable JSON metadata.

Minimum metadata for reusable artifacts:

```text
artifact_name
artifact_type
target
version_or_git_ref
source_url_or_input_path
patches
builder_image
build_timestamp_utc
compat_vendor
output_path
sha256
```

Minimum metadata for the final SD image:

```text
image
image_sha256
vendor_runtime_id
vendor_runtime_manifest_sha256
system_rootfs
system_rootfs_sha256
app_layer_manifest_sha256
partition_layout
boot_chain_inputs
release_or_dev_profile
```

The image assembler emits the adopted p1-p3 seed and leaves p4 creation to the
first-boot initramfs. It must preserve the validated raw vendor boot offsets,
produce exact p1/p2/p3 capacities, place identical initial A/B System images in
p1, and verify p3 ext4 plus app-runtime metadata before release.

The build system must keep path ownership strict:

- `artifacts/`: ignored input-only files supplied by the user or extracted from
  devices
- `.cache/`: ignored downloaded or cloned source/reference material
- `output/`: ignored intermediate build output
- `dist/`: ignored release packages and release staging directories
- tracked repository files: build scripts, patches, configs, docs, manifests
  templates, and source owned by plumOS

Secrets and private content must not be baked into normal release artifacts:

- Wi-Fi SSID and password are development-profile inputs only
- private SSH keys, authorized keys, and non-default root passwords are
  development-profile or device-local inputs only
- commercial ROMs are development/test inputs only and stay under `artifacts/`

The public initial SSH account is `root` with password `plumos`. When no
device-local shadow exists, `plumos-ssh-password ensure-default` generates a
uniquely salted SHA-512 shadow entry under `/mnt/plumos/config/ssh/` on the p3
ext4 system partition. It must never replace a valid existing shadow. A password
explicitly changed on a running device remains device-local state. The app-layer
bootstrap and SSH launcher bind that file over the read-only SquashFS
`/etc/shadow` before password authentication is used. The generated file must
not be copied into app-layer releases, seed images, or git. User documentation
must disclose the public initial credential and recommend trusted-LAN use.

Interactive root state follows the same device-local rule. The writable root
home lives at `/mnt/plumos/config/ssh/root` on p3 ext4 and is bind mounted over
the SquashFS `/root` before SSH login. Shell history, user profile changes, and
authorized keys may persist there. This directory is runtime state and must not
be copied into release artifacts or git.

Current implementation gap:

- complete physical V90S validation of signed Runtime updates and System A/B
  promotion/rollback before declaring the updater release-ready

## Configuration Policy

plumOS should ship known-good defaults but not lock users into them.

Current known-good NES/QuickNES RetroArch defaults:

```text
video_driver = "gl"
video_context_driver = "mali_fbdev"
video_refresh_rate = "58.917103"
video_threaded = "true"
threaded_data_runloop_enable = "true"
vrr_runloop_enable = "true"
video_vsync = "true"
video_swap_interval = "1"
audio_driver = "alsa"
audio_device = "plumos_output"
audio_latency = "64"
audio_sync = "true"
input_driver = "sdl2"
input_joypad_driver = "sdl2"
```

Policy:

- users must be able to save RetroArch settings
- frontend/config tools must not silently overwrite user settings on every launch
- generated defaults should be resettable, not constantly regenerated
- diagnostics and fallback experiments must be explicit, not hidden inside normal
  launch paths

### Time and RTC Policy

The StockOS-derived kernel exposes the V90S hardware clock as `sunxi-rtc` on
`/dev/rtc0`. plumOS treats that RTC as UTC and uses it to provide a useful
offline boot time, but network time is authoritative whenever it is available.

- `automatic_time` defaults to enabled in
  `/mnt/plumos/config/system/settings.json`.
- After Wi-Fi obtains IPv4, `plumos-time-sync sync` performs one bounded RFC
  868 synchronization. It does not leave an NTP daemon or periodic writer
  running.
- The read-only system SquashFS must not retain the Docker build host's
  `/etc/resolv.conf`. plumOS owns a writable resolver at
  `/run/plumos/network/resolv.conf` and bind-mounts it over
  `/etc/resolv.conf` before rootfs Wi-Fi/DHCP starts. The app-layer DHCP hook
  replaces it with lease-provided DNS servers; an existing connection without
  DHCP state uses the current default gateway plus a bounded public fallback.
- Wi-Fi connection paths prepare this writable resolver before starting time
  synchronization. DNS failure must be reported separately from clock or RTC
  failure.
- A successful network synchronization writes the corrected system time back
  to `/dev/rtc0` in UTC.
- `TIME SETTINGS -> Sync Now` performs the same bounded synchronization once,
  even when automatic time is disabled.
- Applying manual time disables automatic time and writes the selected system
  time to RTC. Re-enabling automatic time immediately attempts a network
  synchronization.
- `RTC Status` reports the observed difference between system time and RTC. It
  must not imply that the vendor RTC is precision timekeeping hardware.
- The selected timezone is a plumOS process environment setting. The RTC and
  underlying system clock remain UTC; the frontend renders local time using the
  selected timezone.
- Failure to reach the time server must not block frontend startup, Wi-Fi
  control, or boot. The existing RTC/system time is retained and the failure is
  reported in the time-sync log.

Real-device validation found that the RTC survives a safe reboot and is used
by the kernel at boot, but can lose seconds relative to the system clock over a
short interval. Automatic synchronization after Wi-Fi connection is therefore
the normal correction path rather than an optional cosmetic feature.

### Audio Output Policy

Normal plumOS applications must open the logical ALSA PCM `plumos_output`, not
bind directly to a numbered hardware card. A timing-sensitive application may
open the underlying logical `plumos_hotplug` ioplug when it already supplies an
exact supported format and its exception is documented and validated. This is
still a plumOS-managed route, not direct `hw:*` access.

- With only the V90S `audiocodec` present, `plumos_output` routes
  `0.5 * left + 0.5 * right` to both hardware channels of `hw:<card>,0`. The
  built-in speaker therefore receives all stereo content as mono without
  clipping the sum.
- Internal card 0 uses fixed codec `DAC volume` `170,170`, the highest value
  validated without distortion at maximum software volume. The vendor PCM
  prepare path resets this control to 160, so the plumOS ioplug must restore
  170 after each successful physical `snd_pcm_prepare()`. User volume remains
  the shared 0..20 software gain and USB-DAC output does not use this card-0
  control. Physical-key changes update tmpfs immediately; persistent settings
  are written only after the input becomes idle.
- Software volume zero must emit silence through the shared software gain while
  leaving `HpSpeaker`, `Headphone`, and the physical PCM route enabled. Muting
  or disabling the hardware output stage during a synchronized stream stops
  codec DMA consumption and can stall an emulator behind `audio_sync`.
- The logical software-volume range is `0..20`, with the perceptual amplitude
  mapping `0,16,20,25,30,38,47,59,73,91,113,140,175,217,270,336,418,520,646,804,1000`
  per thousand. Step 1 is about -36 dB, non-zero steps are approximately
  1.9 dB apart, and step 20 remains exact unity gain. A persisted 12-step value
  without a current scale marker is migrated once to the closest perceptual
  level. The same curve is applied before internal-mono and USB-stereo routing.
- When a USB playback card is present, `plumos_output` selects it and preserves
  two-channel stereo.
- `plumos-audio-output prepare` owns runtime detection and atomically writes
  `/run/plumos/audio/asound.conf` and `/run/plumos/audio/output.status`.
- `plumos_output` is backed by the plumOS-owned ALSA ioplug
  `libasound_module_pcm_plumos_hotplug.so`. The plugin runs inside the
  application process, monitors playback-card availability without a daemon,
  and migrates an already-open stream between the built-in codec and a USB DAC.
- The generated ALSA `default` PCM must point directly to
  `plumos_hotplug`. OpenAL Soft and some third-party PortMaster runtimes ignore
  `AUDIODEV` and always open `default`; an outer ALSA `plug` PCM can prevent
  their playback loop from observing ioplug hardware-pointer progress. Named
  interfaces such as `plumos_output` and `plumos_pyxel` may retain their
  explicit format-conversion layer.
- The direct default route must accept the common SDL/OpenAL application
  contracts without per-game configuration: `S8`, `U8`, little-endian
  `S16`, `U16`, `S24`, packed `S24_3`, `S32`, and `F32`; one or two channels;
  and 8-192 kHz. The router converts these inputs to the physical
  `S16_LE` stereo stream, then applies the shared software volume and the
  internal-mono or USB-stereo output policy. Applications that bypass ALSA
  `default` and explicitly open `hw:*` remain detectable compatibility
  exceptions rather than a reason to add title-specific normal paths.
- The ioplug must expose the currently selected physical PCM poll descriptors
  and calculate its playback pointer from submitted frames minus the bounded
  physical-ring occupancy, `buffer_size - snd_pcm_avail_update()`. Raw USB
  `snd_pcm_delay()` may include URB/FIFO frames beyond the ALSA ring; using it
  as logical occupancy makes RetroArch repeatedly overfill and block, causing
  FPS to fall over time. An always-writable synthetic descriptor or a
  submitted-only pointer lets an application fill one buffer and then leaves
  the codec in XRUN.
- RetroArch, PicoArch, standalone emulators, and plumOS Music Player must run
  the helper before opening audio and must export the generated file through
  `ALSA_CONFIG_PATH` and the plugin directory through `ALSA_PLUGIN_DIR`.
- Standalone PCSX-ReARMed is a documented exact-format exception. Its SPU
  produces 44.1 kHz stereo, while the V90S vendor codec is stable when opened
  at 48 kHz. PCSX must convert 44.1 kHz to 48 kHz in-process, open
  `plumos_hotplug` at 48 kHz, and require the ALSA driver. It must not silently
  fall back to the SDL audio backend. Resampling arithmetic must remain signed
  through interpolation and division so negative PCM samples cannot be
  converted into large unsigned values. PCSX is also a documented
  fast-forward exception: while its explicit Fast Forward action is active,
  it discards its own SPU output before the blocking ALSA write. When Fast
  Forward is disabled, PCSX prepares ALSA again and resumes the normal 48 kHz
  path. This exception must remain local to PCSX and must not change the common
  router's normal write policy.
- RetroArch enables the bounded nonblocking producer policy needed for its
  fast-forward route. PicoArch, Music Player, and standalone emulators other
  than the documented PCSX exception use blocking physical writes so ordinary
  playback cannot discard samples.
- Failure to detect or configure a valid output is fatal to that application
  launch. The normal path must not silently fall back to `hw:0,0`.
- Direct `hw:0,0` playback remains available only in explicit audio diagnostics.
- USB DAC insertion and removal during gameplay must not require restarting the
  emulator. Physical USB disconnect errors are recorded by the vendor kernel;
  the normal application route follows the resulting ALSA card state.

This route does not require PulseAudio or PipeWire. The StockOS-era
`auto_mono_output` script is retained as design evidence, but its PulseAudio
daemon and sink-monitoring model is not part of the plumOS runtime. A
PulseAudio migration prototype reduced even Game Boy content to about 36 FPS
on the physical V90S and is explicitly rejected as the normal route.

### PicoArch Timing Policy

PicoArch must keep emulation and audio on the core's native clock. The fixed
V90S LCD refresh must not be used as the audio clock.

- `PLUMOS_PICOARCH_AUDIO_TARGET_FPS=0` is the normal setting. It preserves the
  core sample rate and normal pitch.
- A fixed `58.955` audio target remains a diagnostic option only. It removes
  underfeed when video and audio share the LCD clock, but lowers pitch and is
  not an acceptable default.
- V90S framebuffer conversion and presentation run on a dedicated thread. The
  emulation thread queues the newest RGB565 frame without waiting for LCD
  VBlank, matching the proven RetroArch `video_threaded=true` ownership split.
- The LCD is approximately 58.955 Hz while NTSC NES content is approximately
  60.10 FPS. Small cadence differences shared with RetroArch are a hardware
  display boundary, not a reason to slow the core or alter audio pitch.
- Cores that register the libretro asynchronous-audio callback continue to use
  PicoArch's dedicated callback thread and must stop it before core unload.

## Validation Policy

Do not treat a code change or image build as complete until the relevant
real-device behavior is validated.

For hardware-facing changes, record:

- image name
- rootfs/vendor-runtime inputs
- hashes
- boot result
- display result
- input result
- audio result
- logs or runtime snapshot location
- user-observed behavior

Validation notes live under:

```text
docs/validation/
```

Runtime snapshots live under:

```text
output/device-logs/runtime-snapshots/
```

## Open Decisions

Add future decisions here before implementation.

- Physical V90S validation of Runtime success/rollback and System A/B
  promotion/rollback.
- How release images should differ from development images.
- Which emulators/cores become first-class supported targets.
- How license notices should be bundled in release artifacts.

## Decision Log

### 2026-07-22: Four-Partition Transactional Updates

Decision:

Adopt the validated four-partition layout. p1 holds fixed A/B System
SquashFS slots, p2 holds the fixed vendor kernel/DTB plus plumOS initramfs, p3
ext4 holds the active plumOS runtime at `/mnt/plumos`, and p4 FAT32 is the
portable user/update inbox at `/mnt/plumos-user`. Runtime updates retain one
rollback generation; System updates retain exactly the fixed other slot. The
kernel and p2 remain full-image-only. See
`docs/plumos-v90s-update-contract.md` for the executable contract.

### 2026-07-10: Distribution Foundation

Decision:

Use a V90S-specific distribution model. Keep StockOS/Batocera-derived
boot/kernel/GPU/audio/input hardware support as vendor runtime, and build the
plumOS userspace, emulators, frontend, settings, and release tooling above it.

Rationale:

The real device now has a known-good RetroArch path with correct video pacing,
scrolling, audio pitch, audio output, and controls. Replacing the low-level
vendor runtime before finishing the user-facing distribution would increase risk
without improving the immediate product.

Follow-up:

Define persistent storage and the app/update/data partition without assuming
that p7 ext4 `rootfs_data` / `SHARE` remains the final design.

### 2026-07-10: Vendor Runtime Identity

Decision:

Use `v90s-stockos-r1` as the stable vendor runtime ID.

Rationale:

The vendor runtime is expected to be effectively fixed. A short revision-style
ID is clearer than a date-based ID because routine plumOS development should not
imply new vendor runtime captures. Capture dates, source details, hashes, and
known-good validation links belong in the vendor runtime manifest.

Follow-up:

Rename or alias prepared vendor output paths so future tooling can target
`output/vendor/v90s-stockos-r1/` while preserving the current
`output/vendor/stockos-runtime` compatibility path during migration.

### 2026-07-10: System SquashFS plus FAT32 App Layer

Decision:

Use a two-layer distribution model. Keep the Linux base, init, mount policy,
vendor-runtime integration, and hardware startup glue in a read-only system
squashfs. Put the user-visible plumOS app layer on FAT32 so Windows and macOS
users can update by copying files onto the SD card.

The FAT32 app layer owns frontend, RetroArch, libretro cores, PICO/PicoArch,
standalone emulators, plumOS private libraries, themes, user configuration,
saves, states, screenshots, logs, ROM directories, BIOS directories, update
metadata, and update packages.

Rationale:

This matches the proven plumOS MMF-style update workflow while preserving the
V90S-specific StockOS boot and hardware runtime contract. Users should be able
to apply normal plumOS updates without rebuilding or rewriting the whole SD
image, and without depending on Linux filesystem tools on the host PC.

Constraints:

FAT32 is not a full Linux runtime filesystem. Do not place symlink-dependent
vendor runtime trees there. Keep boot, kernel, PowerVR, audio, input, and other
hardware-critical runtime pieces in the protected system/vendor layer unless a
specific replacement is validated.

Python virtual environments on FAT32 must be created without symbolic links.
In particular, CPython's optional `lib64 -> lib` alias must be omitted while
the environment's interpreter files are copied. Normal Python app modules must
remain outside the squashfs so a user can replace `requirements.txt` and
recreate the environment without rewriting the SD image.

Follow-up:

Choose and validate the actual FAT32 app-layer partition, then define the
release package layout and update-only package format.

### 2026-07-10: Build System Completion Plan

Decision:

Keep `scripts/docker-build.sh` as the official build entry point and complete
the build system around a distribution-oriented graph:

```text
vendor-runtime -> system-rootfs -> app-layer -> sd-image -> release
```

Application targets such as RetroArch, libretro cores, PicoArch, standalone
emulators, PortMaster, and frontend should build into reusable outputs, then be
collected into the FAT32 app layer rather than being baked into the release
squashfs.

Rationale:

The current scripts already prove the important device bring-up path, but they
still mix experimental Step 1/Step 2 payloads with the future release layout.
The completed build system needs to preserve the working hardware baseline
while making ordinary plumOS updates copy-over friendly on Windows and macOS.

Constraints:

Release rootfs builds must stay small and hardware-focused. Private ROMs,
development Wi-Fi credentials, SSH credentials, and normal app-layer binaries
must not be hidden inside the release squashfs. Each reusable output needs
manifest and hash metadata so SD images and update packages can be audited.

Follow-up:

Implement the missing `app-layer`, `frontend`, `picoarch`, `standalone`, and
`release` targets; migrate vendor-runtime defaults to `v90s-stockos-r1`; and
validate which p6/p7 partition can safely become the FAT32 app layer.

### 2026-07-11: 1GB FAT32 p7 Development Image

Decision:

Use p7 `rootfs_data` / `PLUMOS` as a 1024MB FAT32 partition in the
StockOS-compatible development image assembler.

Rationale:

The earlier 55MB live p7 was useful for narrow SSH-deployed FE/RA/Wi-Fi tests,
but it cannot contain the full plumOS app layer once userland and network
service payloads are included. A 1GB FAT32 p7 keeps p1 small, preserves the
StockOS boot-critical partitions, and allows Windows/macOS copy-over update
testing with all plumOS-owned data present.

Constraints:

p7 FAT32 is still a hardware validation point. Keep p1 through p4 unchanged and
keep p6 as the small StockOS-compatible `BATOCERA` ext4 partition until there is
real-device evidence that the boot chain can tolerate a simpler layout.

Follow-up:

Build and boot-test a p7 FAT32 image on real V90S hardware, then record whether
`/mnt/plumos` mounts correctly, the frontend starts from the app layer, and
logs/configs remain visible from macOS or Windows.

### 2026-07-13: 4GB FAT32 p7 Full Core Deployment

Decision:

Supersede the 1GB development default with a 4096MB FAT32 p7 `PLUMOS`
partition. Keep p1 through p6 unchanged.

Rationale:

The regenerated complete app layer with the MMF-matched 117-core set occupies
about 900MB
before user ROM artwork, saves, logs, and later standalone payload growth. A
4GB partition keeps routine update and validation work away from the capacity
limit while remaining quick to assemble and write compared with a full-card
image.

Validation:

The live 128GB V90S SD card was expanded and reformatted in place. The kernel
reported a 4GB p7, `/mnt/plumos` mounted read-write, and all app-layer files
passed `checksums.sha256` after deployment.

### 2026-07-11: V90S SD1 ROM and BIOS Roots

Decision:

Use lowercase StockOS/Batocera-style content roots inside the V90S FAT32
app-layer partition:

```text
/mnt/plumos/roms/
/mnt/plumos/bios/
```

For SD1-only operation, these are the authoritative locations for user ROMs and
BIOS files. The frontend library scanner starts at `/mnt/plumos/roms`; system
folder compatibility is expressed below that root through
`config/frontend/systems.json` `directory_aliases`.

Examples:

```text
/mnt/plumos/roms/FC/   # Miyoo-style Famicom/NES folder
/mnt/plumos/roms/nes/  # EmulationStation-style NES folder
```

Rationale:

V90S is StockOS/Batocera-derived at the boot/runtime boundary, so the user
content root names should not carry the older MMF top-level `Roms/` and
`BIOS/` convention. Keeping only one ROM root avoids duplicate scans and makes
Windows/macOS copy-over updates easier to reason about.

Constraints:

Do not add a permanent top-level `/mnt/plumos/Roms` scan fallback for V90S. If
an existing test card needs migration, handle it as an explicit one-time file
move or copy. Future system additions should reuse the MMF directory alias
model, but only enable launch profiles that are actually supported on V90S.

### 2026-07-11: V90S SD2 Content Layer

Decision:

Support SD2 as an optional external content layer for ROM and BIOS data only.
SD1 remains the authoritative plumOS app/update/data layer mounted at:

```text
/mnt/plumos
```

When an SD2 content card is present, mount the SD2 filesystem at an internal
runtime mount point such as:

```text
/run/plumos/sd2
```

Then bind-mount its content directories onto the existing plumOS content roots:

```text
/run/plumos/sd2/roms -> /mnt/plumos/roms
/run/plumos/sd2/bios -> /mnt/plumos/bios
```

The frontend, library scanner, RetroArch launchers, BIOS lookup, network
services, and user-facing paths should continue to use `/mnt/plumos` as the
single visible root. Do not add a second scanner root for SD2.

Rationale:

V90S has two SD slots, but the app layer and update model should remain simple.
Keeping SD1 as the OS/app layer and mapping only SD2 `roms` and `bios` into the
existing paths allows SD1-only and SD1+SD2 operation to share the same FE and
launcher contracts.

Initial implementation rules:

- Detect SD2 as a non-SD1 `mmcblk` device, normally `/dev/mmcblk1p1`.
- Prefer FAT32/vfat and exFAT for user-managed SD2 media; ext4 may be accepted
  for development cards.
- For FAT32/vfat, run a bounded `fsck.fat -a` or `dosfsck -a` before mounting
  when available. Keep the timeout short enough that a damaged SD2 cannot block
  FE startup forever.
- Accept `roms`/`ROMS`/`Roms` and `bios`/`BIOS`/`Bios` at the SD2 root, but
  expose them through lowercase `/mnt/plumos/roms` and `/mnt/plumos/bios`.
- If SD2 is absent, invalid, or missing either directory, leave SD1 content
  roots in place and continue booting.
- Do not require hot-unplug support for the first release. Treat SD2 as
  insertion-at-boot media unless a later frontend flow explicitly unmounts it.

Operational behavior:

The app layer should provide a small helper:

```text
/mnt/plumos/bin/plumos-sd2-content-mount start|status|stop|restart
```

The normal frontend launch path should call `start` before opening the FE, so
rebooting with SD2 inserted automatically exposes SD2 ROMs and BIOS files. The
`status` and `stop` commands are for troubleshooting and safe manual unmounts.

### 2026-07-14: CPU and GPU Performance Policy

Decision:

Use dynamic CPU governors rather than user-selectable fixed frequencies. The
frontend exposes these V90S-supported choices:

```text
Interactive   optional latency-sensitive policy
Performance   explicit maximum-performance option
Ondemand      frontend and all-system default
Schedutil     scheduler-driven option
Conservative  slower-ramping power-conscious option
```

The frontend and every system profile default to `ondemand`. RetroArch,
PicoArch, and standalone launchers also apply `ondemand` when invoked without
an explicit CPU policy. Saved per-system and per-ROM overrides remain valid and
may select another exposed governor. Before applying a selected game governor,
the launcher restores `scaling_min_freq` and `scaling_max_freq` to the hardware
`cpuinfo_min_freq` and `cpuinfo_max_freq` range. This prevents an old fixed-MHz
override from surviving a governor change.

KM_DUCKSTATION through PicoArch is a documented profile-level performance
exception. On the physical V90S, the Wild Arms opening movie and normal
post-title gameplay audio were clean, but its title screen broke up while the
vendor `ondemand` policy remained at 816-1008 MHz. A live `performance` test at
1.8 GHz removed the breakup without an ALSA XRUN. This result supports a
KM_DUCKSTATION-specific `performance` selection; it does not change the global
`ondemand` default or justify applying `performance` to unrelated profiles.

All four Cortex-A53 CPUs, CPU0 through CPU3, must remain online while the
frontend is idle and while RetroArch, PicoArch, Pyxel, standalone emulators,
and scraper jobs run. V90S has no supported per-system or per-ROM CPU-count
setting. Frontend configuration and launch plans must not accept or persist a
CPU core count, and plumOS launchers must never write `0` to
`/sys/devices/system/cpu/cpu*/online`. Each application launcher should
defensively bring CPU1 through CPU3 online before applying its selected
governor so an old runtime state cannot reduce the available CPUs.

Do not expose `userspace`, fixed MHz, or OC frequency presets. Do not expose
`powersave` as a normal FE choice because on this target it behaves as an
effective minimum-frequency selection rather than a responsive game policy.
`Performance` remains available for demanding emulators and diagnostics.

The StockOS-derived PowerVR GE8300 runtime does not expose a standard devfreq
governor under `/sys/class/devfreq`. Its vendor `sunxi_gpu` debug state reports
DVFS disabled and an active clock around 700 MHz, while runtime PM can still
suspend the GPU when idle. Therefore plumOS must not present a GPU governor
setting. Add one only if a stable vendor-supported runtime interface is found
and validated on the V90S.

### 2026-07-15: Release SquashFS Ownership Boundary

Decision:

The official `system-rootfs` target builds the `release-system` profile by
default and writes:

```text
output/system-rootfs/v90s/plumos-v90s-system-rootfs.squashfs
```

This squashfs owns init, p7 mount-before-fsck, safe reboot/poweroff, PowerVR
and SDL2 PowerVR integration, minimal diagnostics, and the app-layer bootstrap.
It does not contain the frontend, RetroArch, libretro cores, PicoArch,
standalone emulators, or private ROMs. The older Step 1 and Step 2 profiles are
development diagnostics and require an explicit `--profile` argument.
The `release-system` profile refuses Wi-Fi credentials, SSH keys, and root
passwords even when those values are present in the build environment.

The rootfs bootstrap validates `/mnt/plumos/COMPAT_VENDOR`, release metadata,
and checksums for the critical frontend entry points before starting the FE.
Missing, damaged, or vendor-incompatible app layers stop with a visible error.
They must not silently start an application bundled in the squashfs.

Transient runtime ownership is standardized as:

```text
/run/plumos/frontend
/run/plumos/network-services
/run/plumos/network-control
/run/plumos/network-recovery
/run/plumos/ssh
/run/plumos/adb
/run/plumos/usb-disk
/run/plumos/retroarch
/run/plumos/picoarch
/run/plumos/standalone
/run/plumos/cache
/run/plumos/tmp
```

PID files, executable ownership records, locks, temporary command results,
in-progress scraper state, runtime volume state, and disposable emulator caches
belong under this tmpfs tree. Persistent settings, frontend library indexes,
favorites/recent history, emulator configuration, saves, states, screenshots,
downloaded artwork, and user-visible logs remain on the FAT32 app layer.

Rationale:

Moving immutable hardware glue and power/mount policy into squashfs prevents a
partially damaged FAT32 partition from changing the boot contract. Keeping
volatile high-churn files off p7 reduces needless FAT updates and eliminates
stale PID/lock state after a reset, while preserving the Windows/macOS copy-over
update model for user-facing applications and data.

### 2026-07-16: Pyxel Python and Virtual-Environment Boundary

Decision:

The system squashfs owns the Bookworm Python 3 interpreter and the standard
`venv` and `pip` tooling. Pyxel and project-specific Python modules are not
baked into the squashfs. The release build creates a pinned AArch64 factory
environment and includes it in the writable app/system layer:

```text
project requirements: /mnt/plumos/roms/pyxel/requirements.txt
default requirements: /mnt/plumos/share/pyxel/requirements.txt
venv:                /mnt/plumos/venvs/pyxel
wheel cache:         /mnt/plumos/cache/pip
temporary:           /mnt/plumos/cache/pip-tmp
```

The official factory environment is built by `scripts/docker-build.sh
pyxel-runtime` from `requirements.lock.txt`. A strict app-layer build must fail
when this artifact is missing. Consequently, a newly written SD image can run
the bundled Pyxel titles without network access or a first-boot pip install.
`Apps -> Pyxel Setup` remains the explicit user update path and may replace the
factory environment atomically.

The project requirements file takes precedence when present. If it is absent,
the installer uses the plumOS-owned default requirements so Pyxel setup remains
available when SD2 is mounted over `/mnt/plumos/roms` or a new SD2 does not yet
contain a requirements file. An explicit `PLUMOS_PYXEL_REQUIREMENTS` override
takes precedence over both paths.

`Apps -> Pyxel Setup` is the user-facing installer. It must return a bounded
failure when Python, `requirements.txt`, networking, or a compatible wheel is
unavailable, and it must display the captured result in the frontend. The
normal policy accepts binary wheels only so an SD-card install cannot
unexpectedly begin a native compiler/Rust toolchain build. A failed update
restores the previous working virtual environment.

The V90S launch profile is `pyxel:v90s` and executes through
`/mnt/plumos/bin/plumos-pyxel-v90s-launch`. MMF and A30 launcher names remain
device-specific compatibility profiles and must not be used as the V90S
default.

Pyxel package ownership remains with the user. plumOS must not patch or replace
the `pyxel` wheel selected by `requirements.txt`. V90S display compatibility is
implemented outside the venv by the OS-owned
`/mnt/plumos/lib/plumos-pyxel-fit.so`, loaded only by the V90S launcher. The
layer observes Pyxel's SDL2/OpenGL screen rectangle and, only when it exceeds
the 640x480 LCD, scales it down with the original aspect ratio and centers it.
Games which already fit retain Pyxel's own scaling and positioning. This keeps
`Apps -> Pyxel Setup` free to install a newer official Pyxel release without
replacing the V90S fix. The compatibility boundary is SDL2/OpenGL and Pyxel's
screen-uniform contract; a future Pyxel renderer change must be detected by
real-device validation and adapted in plumOS rather than by pinning users to an
old Python package.

The official pygame wheel is also user-owned inside the venv, while its
Linux host dependencies are part of the OS contract. The `pyxel-runtime`
artifact must provide `libglib-2.0.so.0`, `libgthread-2.0.so.0`, and
`libpcre2-8.so.0` below `/mnt/plumos/lib/pyxel-host`; the V90S launcher must
place that directory ahead of inherited library paths. These files remain
outside the venv so `Apps -> Pyxel Setup` can replace or upgrade pygame without
deleting the V90S host runtime. Runtime validation must import `pygame.mixer`,
not only the top-level `pygame` package, because SDL_mixer's FluidSynth
dependency is where the GLib requirement becomes visible.

Rationale:

Keeping Python itself read-only makes the interpreter and standard library
stable across resets. Keeping pip-installed modules in the writable app/system
layer allows a project's `requirements.txt` to change independently of the OS
image. Shipping a pinned factory venv makes offline first launch deterministic,
while the packaged default requirements prevent the optional SD2 content
partition from becoming a prerequisite for later repair or update. The venv
creator skips only CPython's optional `lib64` symlink and otherwise uses the
standard copied-file layout. Keeping display fitting outside that venv also
separates the user-controlled Pyxel update lifecycle from V90S hardware
adaptation.

### 2026-07-16: PortMaster Ownership and Update Boundary

Decision:

PortMaster is an optional FAT32 app-layer component. Keep its official payload,
V90S integration, and writable state as three separate layers:

```text
official payload: /mnt/plumos/apps/portmaster/upstream/PortMaster
V90S adapter:     /mnt/plumos/apps/portmaster/adapter
writable state:   /mnt/plumos/state/portmaster
installed ports:  /mnt/plumos/roms/ports
runtime files:    /run/plumos/portmaster
logs:             /mnt/plumos/Logs/apps
```

The reproducible build target pins an official stable `PortMaster.zip` by both
the upstream MD5 and a plumOS-recorded SHA-256. It packages the upstream license
files without patching them in place. Hardware identification, PowerVR SDL2,
ALSA routing, V90S controls, FAT32 SONAME aliases, and process ownership remain
in the external plumOS adapter so an upstream update cannot replace them.

Online updates must use `/mnt/plumos/bin/plumos-portmaster-update`. The V90S
adapter disables only the official GUI's in-place payload self-update call;
catalog metadata, thumbnails, runtimes, and port downloads remain enabled and
persist below `/mnt/plumos/state/portmaster/config`. The broad upstream
`--no-check` option must not be used because it also disables those catalog
updates. The plumOS updater:

1. reads the selected official stable/beta/alpha release metadata
2. downloads into a sibling staging directory on p7
3. verifies the official MD5, records SHA-256, rejects unsafe archive paths and
   symlinks, and checks the required PortMaster files and version
4. sets `gptokeyb` and `gptokeyb2` to mode `0755` in the staged payload;
   archive mode bits are not trusted, and content hashes cannot detect a lost
   executable bit
5. refuses to switch while the GUI is running
6. renames the current payload to `upstream.previous` and atomically renames the
   validated stage to `upstream`

PortMaster payload retention is limited to two generations during a normal
update:

```text
upstream           current payload
upstream.previous  immediately previous payload only
```

Before switching, the updater removes an existing `upstream.previous`, then
moves the current `upstream` into that single rollback slot. It must not retain
an unbounded history of old PortMaster payloads. Download and staging paths
such as `portmaster-download-*` and `upstream.next.*` are temporary, not version
history. An interrupted update or power loss can leave those temporary paths
behind. Adapter version 10 therefore removes only direct children named
`portmaster-download-*` or `upstream.next.*` after validating that no
PortMaster process is running and before any new download begins. It does not
remove `upstream`, `upstream.previous`, the exact non-temporary
`upstream.next` path, or unrelated similarly named content. A stale symlink is
unlinked without following its target, and any cleanup failure aborts the
update before the active payload is changed.

Pre-switch failure leaves the current payload untouched. A switch failure is
reported explicitly and leaves the previous payload named
`upstream.previous`; plumOS must not silently launch that copy as a fallback.
Normal Windows/macOS copy-over releases may also replace the official payload,
but must preserve adapter and state paths.

PortMaster GUI and installed-port launchers must use PID files plus validated
process identity. Port games run in an owned session/process group. Legacy port
requests to broadly stop GPTokeYB or restart `oga_events` are intercepted and
limited to the owned GPTokeYB PID; they must never stop SSH, ADB, the frontend,
or unrelated emulators. FE-launched apps borrow the FE display lifecycle,
whereas direct SSH/ADB launches stop and restore exactly one frontend process.
Both launch paths must bind the same persistent `config`, `libs`, and `themes`
directories and export the same HarbourMaster tools, ports, and scripts paths.
An installed port must not see a second empty PortMaster state tree.

Every installed-port launch must also repair and verify executable mode on the
upstream AArch64 `gptokeyb` and `gptokeyb2` helpers before starting the game.
This runtime check protects an existing installation as well as future online
updates. A rendered game without its GPTokeYB process is an input failure, not
successful Port compatibility.

FRT/Godot ports launch GPTokeYB asynchronously immediately before their
runtime. The userspace runtime mount therefore layers a plumOS FRT wrapper over
the extracted executable without changing the checksum-addressed cache. The
wrapper waits a bounded interval for GPTokeYB's `Fake Keyboard` input device,
then starts the original runtime. This guarantees that FRT enumerates the
port-specific keyboard mapping. If the virtual device is not created, the
runtime still starts after the timeout. Non-FRT runtimes are unchanged.

The StockOS kernel SquashFS implementation does not support the zlib-compressed
runtimes currently distributed by PortMaster. The V90S adapter therefore uses
a packaged AArch64 `unsquashfs` and extracts PortMaster runtime images into
`/mnt/plumos/state/portmaster/runtime-cache`. Cache directories include the
source SHA-256, so an upstream runtime replacement creates a new cache instead
of reusing stale files. The extracted directory is bind-mounted only for the
owned port session and must be unmounted after its process group exits. This
userspace extraction mode is the normal V90S contract; do not attempt a kernel
mount first or silently select another runtime.

Port-local libraries absent from the base userspace belong to the external
adapter. In particular, LÖVE-based ports use the adapter-owned AArch64 OpenAL
Soft build configured for ALSA, while the normal plumOS audio router remains
the only PCM route.

The adapter also owns a curated AArch64 common compatibility runtime for
widely reused Linux ABI families that are absent from the Debian Bookworm and
StockOS-derived base. The initial compatibility set is FFmpeg 4.4
(`libavcodec.so.58`, `libavformat.so.58`, `libavutil.so.56`,
`libswresample.so.3`, and `libswscale.so.5`) plus `libevdev.so.2`. These
libraries are built from pinned, SHA-256-verified source archives, stored as
regular files below `adapter/lib/aarch64`, and linked into
`/run/plumos/portmaster/lib` for each launch. The FFmpeg build enables its
built-in decoders and demuxers without external codec libraries, which keeps
the dependency closure limited to the packaged FFmpeg libraries and glibc.
The rootfs provides an empty `/usr/lib/compat`, and an owned PortMaster session
bind-mounts the same runtime there for upstream ports that replace rather than
extend `LD_LIBRARY_PATH`. Existing images without that mountpoint must not
overlay the global `/usr/lib`: doing so changes the dynamic-loader view for
unrelated system processes. For a known port on such an image, the adapter may
apply an idempotent, exact-content-guarded runtime-path correction to the
installed port. The correction must extend the inherited launcher path instead
of replacing it with another fixed list, so the common runtime, PowerVR,
plumOS compatibility libraries, and future path changes remain centralized.
Unknown source content must be left untouched and reported as an error.

This common runtime is not permission to collect every historical SONAME in
one global search path. Old SDL 1.2 stacks, desktop OpenGL, Android/Bionic,
ARMHF, Mono, Java, and other incompatible runtime classes remain separate and
disabled until their complete dependency and hardware contract is packaged
and validated. A new missing library should first be classified as a common
Linux AArch64 ABI, an upstream PortMaster runtime dependency, or a port-local
dependency. Only the first class belongs in the common adapter runtime. The
PowerVR EGL/GLES and patched SDL2 libraries always retain priority over generic
compatibility libraries.

The boot-persistent hardware-key service provides a one-second `Select+Start`
emergency exit for PortMaster ports by calling the same ownership-validated
stop helper. It must not signal a process name, PID outside the recorded
session, SSH, ADB, the frontend, or another emulator.

Initial capability metadata is deliberately conservative: AArch64, 640x480,
4:3, 1GB RAM, and no analog sticks. Do not advertise ARMHF, desktop OpenGL,
Weston/GL4ES, Box64, Mono, Java, or other runtime classes until each class has a
packaged V90S runtime and real-device video, audio, input, exit, save, and FE
restoration evidence. A working GUI or successful download alone is not a port
compatibility result.

ARMHF-only PortMaster games are explicitly unsupported on V90S. The vendor
runtime has no 32-bit PowerVR userspace driver. A 2026-07-20 Maldita Castilla
probe proved that the kernel can execute ARMHF code and that Mesa llvmpipe can
render the game through an offscreen framebuffer bridge, but physical testing
showed roughly 10 fps even after stable double-buffered scanout and working
input. Do not package that CPU-rendering fallback or advertise ARMHF support.
The installed-port launcher must reject scripts declaring `PORT_32BIT=Y`
before stopping the frontend and record the compatibility failure in the
PortMaster port log.

### 2026-07-20: PortMaster AArch64 Static Dependency Audit

Decision:

PortMaster compatibility work must begin with the reproducible static audit,
not repeated blind launches on the physical V90S. The official build entry is:

```text
./scripts/docker-build.sh portmaster-audit
```

The audit reads the official PortMaster `ports.json`, includes every port that
declares `aarch64` and every legacy port with an undeclared architecture, and
records explicitly non-AArch64 ports outside the candidate set. Catalog-only
mode processes all candidates and any already cached payloads without silently
starting a multi-gigabyte download. A complete payload audit requires both
`--download-payloads` and `--allow-large-download`; archives are cached,
resumable, and accepted only after their catalog size, MD5, and ZIP structure
match.

Each available port ZIP is inspected without persistent extraction. The audit
parses AArch64 ELF program headers and dynamic tags directly, inventories
`DT_NEEDED`, `DT_SONAME`, interpreter and search paths, and scans launch scripts
for ARMHF, Box, FRT/Godot, GL4ES, LÖVE, Mono, Python, Ren'Py, Java, and Weston
contracts. Resolution uses only the declared V90S contract plus libraries
actually present in the built system squashfs, app layer, vendor PowerVR
runtime, official PortMaster runtime tree, and adapter compatibility runtime.
Build-host development libraries must never satisfy a target dependency.
The normal audit must fail when the built vendor, system-rootfs, PortMaster, or
app-layer contract input is absent. An explicit incomplete-contract option is
diagnostic only and cannot produce release compatibility evidence.

The generated `manifest.json`, `summary.tsv`, `missing-libraries.tsv`,
`runtime-families.tsv`, download plan, component manifest, and
`checksums.sha256` belong below `output/portmaster-audit/v90s`. Missing SONAMEs
are separated into protected target-contract failures, common AArch64 ABI
candidates reused by multiple ports, and port-local candidates. This report is
the evidence used to decide whether a new library belongs in the curated
adapter runtime; it does not automatically copy libraries from installed
ports or the Docker host.

A static pass proves only that the inspected AArch64 dependency closure is
available. It does not prove video, audio, input, performance, save behavior,
emergency exit, or frontend restoration. Real-device testing remains required,
but it should cover representative runtime families and ports that passed the
static gate instead of discovering deterministic loader failures one title at
a time.

The first audit-backed common ABI promotion is PortMaster adapter version 8.
It packages source-built, SHA-256-pinned FLAC 1.3.3 as `libFLAC.so.8` and IJG
JPEG 8d as `libjpeg.so.8`. Each SONAME was independently required by at least
two inspected AArch64 ports, and neither is a PowerVR, SDL, runtime-family, or
port-local library. They are regular adapter files with licenses and source
identities in the PortMaster component manifest; the owned runtime creates
their links below `/run/plumos/portmaster/lib`. Do not satisfy either ABI by
renaming a newer incompatible SONAME or by copying a binary from an installed
port. Future common ABI additions must pass the same audit, provenance,
dependency-closure, app-layer metadata, and real-device loader checks.

ELF architecture alone is not a sufficient ABI classification. AArch64 shared
objects below Android `arm64-v8a` payload paths use Bionic contracts such as
unversioned `libc.so`, `libdl.so`, `liblog.so`, and `libOpenSLES.so`. Keep those
dependencies in an explicit `android-bionic` loader/runtime class; never report
them as missing glibc target libraries or copy Android system libraries into
the global adapter path. Compatibility for gmloader, unityloader, or another
Android translation layer requires separate runtime and hardware validation.

The target library contract must model the effective PortMaster launch path,
not merely one top-level app-layer directory. A library outside
`/mnt/plumos/lib` counts as provided only when an owned runtime helper
explicitly projects it into `/run/plumos/portmaster/lib`. The current example
is `libSDL2_ttf-2.0.so.0` from the NextCommander library directory. Conversely,
a library that happens to exist elsewhere in the app layer must not satisfy a
PortMaster dependency when the launcher cannot reach it.

PortMaster adapter version 9 adds the second audit-backed promotion: pinned GNU
Readline 7.0 with source SHA-256
`750d437185286f40a369e1e4f4764eda932b9459b5ec9a731628393dd3d32334`.
The build installs the real `libreadline.so.7` SONAME and records its GPL license
and source identity. Its only non-libc dependency is the existing
`libtinfo.so.6` target ABI. The owned runtime projects the library into
`/run/plumos/portmaster/lib`; no system-wide rootfs replacement or renamed
newer Readline library is used. The complete offline audit then moves Wizznic
and Yatka from `missing-libraries` to `static-pass`.

Repeated missing SONAMEs are not automatically common ABIs. The audit contract
must assign each reviewed candidate an owner and handling class:

- `plumos-common`: provenance-pinned and safe for the owned common adapter path.
- `isolated-compat`: private to the affected port or runtime; OpenSSL 1.1 stays
  here because it is an end-of-life security ABI.
- `runtime-owned`: supplied only by the exact validated Weston/GL4ES, Java, or
  other runtime family that owns it.
- `unsupported-hardware`: rejected on V90S; Rockchip RGA/Mali libraries must
  never be copied into the Allwinner/PowerVR environment.
- `port-local-candidate`: remains with the single owning port or runtime.

Any repeated SONAME without an explicit policy is reported as
`untriaged-common-candidate`, not silently treated as available. This prevents
desktop GL aliases, Java libraries, EOL crypto libraries, or foreign hardware
drivers from contaminating every PortMaster process.

### 2026-07-19: RetroArch Factory Configuration Ownership

Decision:

The tracked V90S RetroArch factory configuration is:

```text
package/frontend-v90s/plumos/factory-defaults/ra/config/retroarch/retroarch-v90s.cfg
```

It is a snapshot of the current configuration validated on the physical V90S,
not a hand-maintained minimal template. `scripts/docker-build.sh retroarch`
must require this file, bundle it into the RetroArch build artifact at:

```text
plumos/factory-defaults/ra/config/retroarch/retroarch-v90s.cfg
```

and record its SHA-256 in the RetroArch manifest. App-layer assembly must reject
a frontend factory copy that differs from the RetroArch build artifact. This
keeps one reviewed configuration contract across the build, factory reset, and
runtime paths.

The writable user configuration remains:

```text
/mnt/plumos/config/retroarch/retroarch-v90s.cfg
```

The launcher copies the factory configuration atomically only when that user
file does not exist. Normal application-layer updates and later launches must
not replace it. RetroArch may persist user changes because
`config_save_on_exit=true`. `plumos-factory-reset retroarch` is the explicit
operation that backs up the current user configuration and restores the factory
copy. If both the user configuration and factory copy are unavailable, startup
must fail with a clear log entry instead of synthesizing another hidden default.

Rationale:

The hardware-validated configuration contains the complete current RetroArch
state, including V90S PowerVR video timing, ALSA routing, controller mappings,
and plumOS storage paths. Treating it as a versioned build input prevents a
minimal generated cfg or stale frontend payload from silently changing device
behavior, while preserving the user's freedom to modify and save settings.

### 2026-07-20: PPSSPP Factory Configuration Ownership

Decision:

The tracked V90S PPSSPP factory configuration is the pair:

```text
package/frontend-v90s/plumos/factory-defaults/sa/state/standalone/ppsspp/config/ppsspp/PSP/SYSTEM/ppsspp.ini
package/frontend-v90s/plumos/factory-defaults/sa/state/standalone/ppsspp/config/ppsspp/PSP/SYSTEM/controls.ini
```

These are sanitized snapshots of the configuration validated on the physical
V90S. They retain hardware-relevant video, audio, input, storage, and UI state,
including `UIScaleFactor=-8`, but exclude recent-ROM history, play time, shader
cache, saves, and temporary backup files.

`scripts/docker-build.sh standalone ppsspp` must require both files, bundle
them under the same `plumos/factory-defaults/sa/` path in its build artifact,
and record their SHA-256 values. App-layer assembly must reject a frontend
factory copy that differs from the standalone build artifact. The frontend,
PPSSPP build, first-run seed, and factory reset must therefore share one
reviewed configuration contract.

The writable PPSSPP configuration remains:

```text
/mnt/plumos/state/standalone/ppsspp/config/ppsspp/PSP/SYSTEM/ppsspp.ini
/mnt/plumos/state/standalone/ppsspp/config/ppsspp/PSP/SYSTEM/controls.ini
```

The launcher stages both factory files through temporary paths and commits
`ppsspp.ini` last, before PPSSPP starts, only when the writable `ppsspp.ini`
does not exist. Normal app-layer updates, builds, deployments, and later
launches must not repair or overwrite either writable file. If both the user
profile and complete factory pair are absent, startup must fail clearly instead
of synthesizing a minimal fallback.

`plumos-factory-reset standalone` is the explicit recovery operation. It backs
up existing writable PPSSPP settings and then restores the factory pair. Save
data, save states, texture data, caches, and per-game runtime files are outside
this reset set.
