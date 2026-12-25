# Denial / Denial Mobile

- **Denial**: a Wayland compositor written in Rust (`deniald`), with a Flutter shell UI. GPL-3.0-or-later. Public beta, runs on x86-64 and **ARM64**.
- **Denial Mobile**: the same codebase as a touch-first shell (home, recents, shade, lock screen, on-screen keyboard). Features such as fingerprint, AOD, mobile data and haptics appear automatically when the device provides the service.
- **Droidloom**: runs Android apps as Wayland windows. https://github.com/denialwm/droidloom
- **Phonewave**: per-device install READMEs (partitions, boot image format, firmware, recovery). https://github.com/denialwm/phonewave

## Packages, so no source build may be needed
Signed ARM64 packages exist for Arch / Debian 13 / Ubuntu 24.04 / Fedora 44–45 and Alpine 3.24. After the base system boots:
`curl -fsSL https://install.denialwm.org | sh`, then `pacman -S denial` (or the equivalent for your distro).

## Building from source (cross-compiling, only if needed)
See `CROSS_BUILDING.md`. It needs an aarch64 GCC, Rust, an **ARM64 glibc sysroot** (not the NDK) and a full ARM64 Flutter engine build. The engine build is the heavy, disk-hungry part.

## Device requirements (from the mobile page)
- Published kernel source and an unlockable bootloader.
- Works best on 2022+ phones with a Snapdragon 7 Gen 1 or newer.
- Ports are sponsor-based. Device requests go to GitHub Discussions.

## Supported devices (checked 2026-12-17)
15 in total. Nothing Phone (2) (`pong`) scores 4/9 with no installer. Nothing Phone (1) is not listed.

## Updates available (checked 2026-12-24; installed the same day, see below)
Phone: Denial 0.7.3, DroidLoom 0.1.0-66. Checked with a throwaway sync db (`pacman -Sy --dbpath /tmp/cudb`
with `local` linked to the real one; `pacman-contrib`/`checkupdates` isn't installed). 68 updates in all.
- **Denial 0.7.3 → 0.7.10** (+ engine, apps r178 → r276). New since 0.7.3: five wrong fingers → PIN only;
  GPU minimum frequency no longer stuck at ~2x idle after a touch during the driver's boost (power); Flutter
  3.50.3 / Dart 3.14.3; iio-sensor-proxy fallback when steinerd is absent; `denial-flutter-dart`;
  fix for 0.7.8/0.7.9 not starting on older AArch64 CPUs (SD680).
- **DroidLoom -66 → -71:** -71 the audio delay Android sees no longer grows, and Android asks PipeWire for 512
  frames instead of 256 (may help our Android-app stutter, see audio.md); first launch at the window's size;
  -70 WhatsApp two-pane clicks, Google sign-in WebView; -69 droidloom-gui window; -68 webcam via the Camera
  portal, stylus, host time zone, GL/Vulkan choice, WebView updates from Play; -67 UnifiedPush, background toggle.
- **Phonewave:** phonewave-system/image r53 → r78, alsa-ucm r29 → r37 (adds Nothing Phone (2) UCM only),
  fingerprint/libfprint r49 → r59, steinerd r24 → r28, pushd, mesa-denial pkgrel 7.
- Our local files are safe: the spacewar UCM and wireplumber files belong to no package and no new package
  ships them. The `fingerprint-spacewar` worker is our own package; upstream fingerprint changes since 12-16 are
  for other stacks (SM8550 Goodix, JIIOV, UFF), plus a one-line change to `qseecom-gatekeeper@.service`.
  Test fingerprint unlock and the PIN after updating.
- Rollback: every current version is in `/var/cache/pacman/pkg` (`pacman -U` them). `IgnorePkg = linux-aarch64`.

## Upgrade done (2026-12-24)
- `pacman -Syuw` first (download only; checked new packages: same pacman hooks, no install scripts), then
  `pacman -Su` **detached** (`nohup`, log `/var/tmp/upgrade.log`) because openssh's hook restarts sshd.
  Exit 0, 85 operations; no `.pacnew`. Package list before: `~/pkgs-before-2026-12-24.txt` on the phone.
- Now: Denial 0.7.10 (Flutter ABI 3.50.3.denial1), DroidLoom 0.1.0-71 (+ new `droidloom-gui`), phonewave-system
  r78, fingerprint r59, steinerd r28, alsa-ucm r37.
- New packages pulled in: `bluez-denial`, `networkmanager-denial`, `ffmpeg-denial` (replace the Arch ones),
  `usb-sleep-inhibit` (logind sleep inhibitor while a USB data host is connected), `phonewave-boot`,
  `phonewave-encryption`, `phonewave-keymint`, Denial apps (clock, files, gallery, packages), a new repo
  `[denial-featured]` (synced afterwards).
- **phonewave-boot**: flashes a kernel/init_boot from Denial's signed list only when asked (`check`, `flash`,
  `restore`; `phonewave-boot-accept.service` keeps one after a minute of Denial). No timer. Says: "spacewar,
  slot _b, kernel 7.3.10+ … not in the list this phone holds", so it can't replace our kernel by itself.
  **Don't run `phonewave-boot flash` here.**
- **phonewave-encryption**: moves Wi-Fi passwords (`/etc/NetworkManager/system-connections`,
  `/var/lib/NetworkManager`), Bluetooth pairings, `/var/lib/fprint` and the journal into folders whose key the
  lock PIN releases; NetworkManager, bluetooth and fprintd then wait for the PIN after boot. Status: **"not set up"**.
  On spacewar the PIN goes through our qseecom gatekeeper (`pin-switch`), so whether the key release works is
  untested. Find out what sets it up (maybe a PIN change) before letting it; SSH over USB is not affected.
- After reboot: no failed units; Wi-Fi, sensors, rumble, mic (tone −52.0 dBFS), fprintd device, DroidLoom
  "Android is ready". User checked on the phone: fingerprint unlock, PIN unlock and Android app audio all work.
- Rollback: `pacman -U` the old versions from `/var/cache/pacman/pkg` (list in `~/pkgs-before-2026-12-24.txt`).

## DroidLoom 0.1.0-72 (2026-12-25)
- Checked with a temporary dbpath: only droidloom-gui/-image/-runtime -71 → -72 (Denial still 0.7.10, apps r276).
  -72: "Android never deletes apps or their data over a damaged app list", plus a build fix.
- `pacman -Syu` run detached (log `/var/tmp/upgrade-dl72.log`, list `~/pkgs-before-2026-12-25.txt`); the hook
  stops DroidLoom, then `droidloomctl start` as arun: "Android is ready", no failed units, 8 user apps listed.
- The UCM files under `/usr/share/alsa/ucm2/.../Nothing-Phone-1/` are owned by no package: updates leave them.

## Updates 2026-12-26: DroidLoom 0.1.0-73, systemd 263
- 11 packages: droidloom-gui/-image/-runtime -73 (OSK auto-open, multi-window reporting, frame lanes vs parked
  scenes, ARM64 readlink #64), systemd 263 (+libs, resolvconf, sysvcompat), wpa_supplicant 2.12.2, iproute2 7.4,
  libarchive 3.8.12, fmt 12.2.1. Denial still 0.7.10. DroidLoom release 74 is tagged but not in the repo yet.
- Detached `pacman -Syu` (log `/var/tmp/upgrade-1226.log`, list `~/pkgs-before-2026-12-26.txt`), EXIT=0, reboot.
- After reboot (kernel 7.4.0+): `systemctl is-system-running` = running, no failed units, Wi-Fi + internet,
  glyphd/callaudio/PipeWire/WirePlumber active, dmail active, "Android is ready", speaker → mic tone −48.6 dBFS.
- The two tpm2-tss `.pacnew` files in /etc are older, not from this upgrade.
