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
