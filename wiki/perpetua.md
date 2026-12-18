# Linux Perpetua (Denial's kernel)

Mainline Linux plus device trees, drivers and fixes for a small set of phones. Each release has its own branch: current is **`perpetua/v7.3`**.

## Layout
- `devices/<codename>/device`: shell variables `name`, `vendor`, `soc`, `boot`
- `devices/<codename>/kernel.config`: sets `CONFIG_BUILTIN_DTB_NAME` and the device's own drivers
- Config merge order: `defconfig` → `mobile.config` → `<vendor>.config` → `<soc>.config` → device `kernel.config`
- **The device tree is built into the kernel.** `ARM64_FDT_HANDOFF` swaps in the built-in tree and carries over the memory map and other details from the bootloader's tree. The DTS needs a `/chosen/fdt-handoff` node.

## Build
```sh
git clone -b perpetua/v7.3 https://github.com/denialwm/linux-perpetua.git
cd linux-perpetua
ARCH=arm64 LLVM=1 devices/config <codename> ../build-<codename>
make ARCH=arm64 LLVM=1 O=../build-<codename> Image modules
```

## Boot chains (`devices/boot/`)
- `android-gki`: covers Android 12 launch devices with a **v3 boot image and ramdisks in vendor_boot**, which get only the kernel in `boot`. That is probably the Phone (1)'s case. Check against its stock boot.img.
- Perpetua provides no ramdisk and no rootfs. `devices/arch-linux-arm.md` describes Arch Linux ARM on an existing partition (usually `userdata`).

## Flash safety rules
- Keep the stock `boot.img`. Flash one partition at a time.
- Never change the active slot. Never write vbmeta, dtbo, vendor_boot or firmware partitions.

## Adding a device (`.claude/skills/add-device/SKILL.md`)
1. **Import** only what the tree is missing. 2. **Boot it as is.** 3. **Fix** only what that boot proves broken, one fix at a time.
- Upstream first (cherry-pick, then posted patches, then the vendor kernel rewritten).
- **No out-of-tree modules** and no board checks in drivers. `devices/check` enforces this.
- Keep the device record (serials, backups) outside the tree.

## Reference: Nothing Phone (2), `devices/pong`
```
name='Nothing Phone (2)'  vendor=qcom  soc=sm8475  boot=android-gki
```
Its kernel.config: built-in DTB name, overlayfs, SPI touch, speaker amps (m), haptics (m), panel built in (`=y`), big console font for bring-up.

## Our spacewar work
Branch `spacewar` in `linux-perpetua/`, exported as patches to [`patches/`](../patches):
- `devices/spacewar/{device,kernel.config}`: vendor=qcom, soc=sm7325, boot=android-gki. The panel driver is visionox rm692e5, built in.
- `arch/arm64/configs/sm7325.config`: SC7280-family clocks, pinctrl, UFS, USB PHY and watchdog, built in.
- DTS: `/chosen` gets bootargs plus `fdt-handoff { stock-compatible = "qcom,yupik"; keep-initrd; keep-bootargs = "androidboot.slot_suffix="; }`.
- **Touchscreen is missing from mainline DTS.** It's a FocalTech FT3680 on spi13, and the DTS has only a comment. Not needed for the first boot.
- The firmware paths the DTS expects are `qcom/sm7325/nothing/spacewar/{a660_zap,ipa_fws,adsp,cdsp,modem,wpss,vpu20_1v}.mbn`.

## Upstream pull request (2026-12-18)
- https://github.com/denialwm/linux-perpetua/pull/186, base `perpetua/v7.3` 3f760a095, head 671632352
  (fork `arunk140/linux-perpetua`, branch `spacewar`). 26 commits, haptics and Glyph included.
- Branch built by `upstream-pr/scripts/finalize.py` from the subagent's restack (`restack.sh`).
- Confirmation boot of exactly this code: `boot-pr1.img` (on boot_b now).
- Still to do by hand: attach `vault/spacewar/spacewar-stock-reconstructed.dtb` (SHA-256 dc845d59…)
  in a PR comment, as the guide asks.
