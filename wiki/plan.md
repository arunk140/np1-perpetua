# Rough plan (draft)

1. Add `devices/spacewar/` to Perpetua: `device` (vendor=qcom, soc=sm7325, boot=android-gki?) and `kernel.config` (DTB `qcom/sm7325-nothing-spacewar`, panel driver built in, touch driver, and so on). Add `arch/arm64/configs/sm7325.config`.
2. Add a `/chosen/fdt-handoff` node to the spacewar DTS. Compare with pong's DTS.
3. Pull the stock `boot.img` / `vendor_boot.img` from the phone and check the header version.
4. Build the kernel and **`fastboot boot`** it (RAM only) to get a USB-SSH rescue.
5. Arch Linux ARM on `userdata` (devices/arch-linux-arm.md), then install the `denial` ARM64 package.
6. Port the useful notrealOS fixes properly (in-tree drivers and DT changes upstream-style) for cameras, Glyph and audio. The UCM configs go in userspace.
