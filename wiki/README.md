# Nothing Phone (1) × Denial — wiki

Goal: get Denial Mobile (Flutter-native Wayland compositor + Linux Perpetua mainline kernel) running on the Nothing Phone (1).

## Pages
- [device.md](device.md) — Nothing Phone (1) hardware, codename, mainline status
- [denial.md](denial.md) — Denial project: what it is, repos, install/porting docs
- [perpetua.md](perpetua.md) — Linux Perpetua kernel: layout, build, boot chains, add-device rules
- [build.md](build.md) — how the kernel, rescue ramdisk and boot image are built (`tools/build-boot.sh` does it all)
- [install.md](install.md) — how Arch Linux ARM and Denial were installed, and how to undo it
- [touch.md](touch.md): the FT3680 touchscreen, its flashless firmware and our driver
- [audio.md](audio.md): speakers (TFA9873 over Primary MI2S), the volume cap, UCM
- [sleep.md](sleep.md) — suspend/resume tests, power-key wake, why the phone never sleeps on its own
- [cameras.md](cameras.md) — front and ultra-wide cameras, CCI fix, raw capture
- [modem.md](modem.md) — modem boots via dmail, IMEIs valid, no SIM to test calls/data
- [connectivity.md](connectivity.md) — USB-C switch fix, charging, hotspot, DroidLoom
- [fingerprint.md](fingerprint.md) — Goodix optical sensor in QTEE; bring-up in progress
- [haptics-glyph.md](haptics-glyph.md): vibration motor (PM7325B haptics) and Glyph lights (AW21018)
- [boot-log.md](boot-log.md) — what each test boot showed
- [plan.md](plan.md) — draft porting plan
- [links.md](links.md) — all collected links, by category
- [my-phone.md](my-phone.md) — this specific phone: build, lock state, partitions
- [host.md](host.md) — build machine specs and disk layout

## Open questions
- [x] Is there a mainline device tree for spacewar? **Yes**: it's in Perpetua v7.3 and pmOS runs it daily
- [x] Stock boot image header: v3 boot plus v3 vendor_boot
- [ ] Contents of the Nura wiki page (blocked by a bot check)
- [ ] What does the Denial install/porting guide require from a device?
- [ ] Can the Nothing Phone (2) port be used as a reference?
