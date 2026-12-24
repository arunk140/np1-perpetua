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

## Updates available (checked 2026-12-24, not installed)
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
