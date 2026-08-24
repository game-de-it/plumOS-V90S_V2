# V90S PortMaster color-scheme restart recovery

Date: 2026-08-24

## Problem

Changing PortMaster's color scheme persisted a valid upstream configuration,
but later PortMaster launches returned immediately to the frontend. The live
device at `192.168.10.110` retained:

```text
theme=default_theme
theme-scheme=Dark Mode
marker=/mnt/plumos/apps/portmaster/upstream/PortMaster/.pugwash-reboot
```

The configuration was not corrupt. PortMaster had created its normal
`.pugwash-reboot` control marker, but the V90S launcher invoked the plumOS
Python bootstrap only once and omitted the outer restart contract implemented
by the official `PortMaster.sh` launcher. A stale marker therefore made the GUI
return without drawing on every later launch.

The equivalent Pixel2 correction in commit `7e6b734` was used as the reference
for the V90S-specific implementation.

## Change

PortMaster adapter version 12 now:

- consumes a stale `.pugwash-reboot` before the first GUI invocation;
- reruns the same managed bootstrap session when PortMaster creates a new
  marker after a color-scheme or release-channel change;
- bounds consecutive restart requests to eight by default;
- records stale and requested restart handling in
  `/mnt/plumos/Logs/apps/portmaster.log`.

The restart loop remains inside the existing launcher cleanup boundary, so the
frontend, state mounts, audio preparation, PID ownership, and final `sync`
behavior are unchanged.

## Host verification

- launcher shell syntax: PASS
- Python bytecode compilation: PASS
- new fake-runtime test: 3 PASS
  - stale marker consumption preserves the theme configuration;
  - a newly created marker restarts the same launcher session;
  - repeated restart requests stop at the configured limit;
- existing PortMaster update cleanup test: 1 PASS
- existing PortMaster frontend handoff test: 3 PASS
- full test discovery: 44 PASS
- PortMaster target build: PASS
- app-layer 1.0.1 strict assembly and license audit: PASS

The rebuilt PortMaster component differed from the previously installed live
component in exactly four managed paths:

- `plumos/bin/plumos-portmaster-launch`
- `plumos/apps/portmaster/adapter/plumos_portmaster_update.py`
- `plumos/apps/portmaster/installed.json`
- `portmaster.manifest`

## Live-device verification

The fix was deployed as a bounded app-layer update. Only the launcher, adapter
metadata, PortMaster component metadata, and their root app-layer checksum
entries were replaced. The user's PortMaster configuration and upstream data
were not overwritten.

On the live V90S:

- the existing `default_theme` / `Dark Mode` configuration SHA-256 remained
  `47f1662da2309f00a94dfe7b17e97952c835ac03483d2167e4bc689a801f3862`;
- the stale marker was consumed and the GUI bootstrap remained running;
- creating the restart marker and terminating the owned bootstrap changed its
  PID from `14252` to `14345` inside the same launcher session;
- the new marker was consumed and the upstream log loaded the selected theme
  again;
- the managed launcher log recorded
  `restart-marker=stale action=consume` and
  `restart-marker=requested count=1 rc=0`;
- the official stop helper ended PortMaster, removed its PID file and mounts,
  and restored `plumos-controller-ui-fbdev`;
- the marker remained absent and the theme configuration hash remained
  unchanged after returning to the frontend;
- all six modified root app-layer entries passed device-side SHA-256
  verification.

The process-level restart path is verified. Final physical acceptance should
change the scheme once more through the PortMaster UI, confirm that the GUI
redraws with the new colors, then exit normally to the frontend.
