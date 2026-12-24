# Links

## Denial
- Mobile page / device list: https://denialwm.org/mobile/#devices
- Desktop install: https://denialwm.org/#install
- Phone install guide: https://manual.denialwm.org/docs/install-on-a-phone/
- Compositor source: https://github.com/denialwm/denial
- Kernel (Linux Perpetua): https://github.com/denialwm/linux-perpetua (branch `perpetua/v7.3`). See [perpetua.md](perpetua.md)
- **Our pull request**: https://github.com/denialwm/linux-perpetua/pull/186 (opened 2026-12-18, from https://github.com/arunk140/linux-perpetua branch `spacewar`, head 671632352). Text and notes: `upstream-pr/` Head since 2026-12-24: a4cb25240e8d (review 1 addressed).
- Backlight fix PR: https://github.com/denialwm/linux-perpetua/pull/293 (branch `rm692e5-backlight-off`) (linked from #186 in a comment, 2026-12-24)
- Droidloom: https://github.com/denialwm/droidloom
- Phonewave (per-device install READMEs): https://github.com/denialwm/phonewave
- Device requests: https://github.com/denialwm/linux-perpetua/discussions/categories/device-requests
- Discord: https://discord.gg/4Fjjg3Q55r

## Nothing Phone (1)
- Stock kernel source (msm-5.4, branch `sm7325/s`): https://github.com/NothingOSS/android_kernel_msm-5.4_nothing_sm7325. A reference only; Perpetua never uses it as a base.
- **Spacewar Archive** (stock OTA images per build, split per partition): https://github.com/spike0en/Spacewar_Archive. Index: https://nothingarchive.tech/docs/firmware (mirror: https://spike0en.github.io/nothing_archive/docs/firmware)
- Stock fastboot ROM 3.0 (for backups and restore): https://sourceforge.net/projects/nothingphone-1-rom/files/FastbootROM/
- Unlock guide (XDA): https://xdaforums.com/t/nothing-phone-1-unlock-root-guide-howto.4470155
- Ubuntu Touch device page (Halium 11, 5.4 kernel): https://devices.ubuntu-touch.io/device/spacewar/ (Halium: Android kernel + libhybris. Almost everything works there, so it is a reference for which hardware needs what, not code we can reuse on mainline)
  - UT device tree (Nonta72, Halium 11, based on the Fairphone 5 port): https://github.com/Nonta72/nothing-spacewar
  - UBports GitLab device and kernel: https://gitlab.com/ubports/porting/community-ports/android11/nothing-phone-1/

## Mainline / SM7325
- Spacewar DTS in Perpetua: `arch/arm64/boot/dts/qcom/sm7325-nothing-spacewar.dts` (also `sm7325.dtsi`)
- **notrealOS** (pmOS + Phosh daily driver, kernel 7.2.9): https://github.com/notrealOS/NotrealOS. `spacewar-fixes/` has DT patches, IMX766 and AW21018 drivers, libcamera patches, ALSA UCM and call routing.
- Nura wiki: https://wiki.nura.eco/wiki/Nothing_Phone_1_(nothing-spacewar). ⚠ Blocked by a bot check, not read yet. Needs a manual copy.
- postmarketOS device list: https://wiki.postmarketos.org/wiki/Devices

## Tools
- kupferbootstrap (builds images for the Kupfer mobile distro, Arch-based; spacewar not supported): https://kupfer.gitlab.io/kupferbootstrap/main/ / https://gitlab.com/kupfer/kupferbootstrap
- Arch Linux ARM generic aarch64: https://archlinuxarm.org/platforms/armv8/generic
