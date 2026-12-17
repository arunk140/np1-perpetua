# Touchscreen: FocalTech FT3680 on SPI 13

## Hardware (from the stock dtbo, overlay "YUPIK-IOT QRD" and others; node `focaltech@0` on `qupv3_se13_spi`)
- SPI 13 (`spi@a94000`), CS 0, 6 MHz, mode 0.
- IRQ: GPIO 81, falling edge. Reset: GPIO 105, active low.
- vdd: PM8350C L3C. iovdd: L8C at 1.8 V. The vendor driver sets **3.3 V**, and Yupik's stock DT allows 2.8–3.54 V. (I first read "fixed at 3.008 V" from the wrong base DTB, `base8`, which is Lahaina. Yupik is `base17`.) We run 3.008 V, and touch works at that.
- Display coordinates 1080×2400, 10 fingers. Stock `ic-type` 0x3658d488. The driver is built for `_FT3680` (0x3680008A); ROM ID 56 62.
- Nothing's pinctrl states for touch point at GPIO 22/23 (QRD leftovers). The vendor driver drives 81/105 directly.

## The chip is flashless
Its boot ROM waits for the host to load firmware into RAM after every reset. That's why postmarketOS says "requires vendor firmware".
- Firmware: the `fw_file` array in the stock `vendor/lib/modules/fts_tp.ko` (`.data`+0x550, 119284 bytes, sha256 `04205403…4726`). It's the same in the `5.4-gki/` copy. Nothing's kernel source also has `FT3680_WXN_M146_V27_D01_20220706_app.i`.
- Lives in the tail as `qcom/sm7325/nothing/spacewar/ft3680.bin` (in `vault/`, not committed).

## Protocol (vendor driver: NothingOSS android_kernel_msm-5.4_nothing_sm7325, `drivers/input/touchscreen/focaltech_touch`, branch `sm7325/s`)
- Frame: `cmd, ctrl, lenH, lenL, 3 dummy, data`. ctrl `0x00` writes. ctrl `0xA0` reads, with CRC-16 (init 0xFFFF, poly 0x8408, LE) after the data. A frame that is only a command has no dummy bytes. `rx[3] & 0xA0` is a busy/error status.
- Boot ROM: reset, then `0x55` enters it and `0x90` reads ID `56 62`. `0xAD` addr(3) plus `0xAE` data writes RAM in 32 KB−16 chunks. `0xCC` addr(3) len(3) has the ROM checksum it, then `0xCD` reads the result (CRC-16 over big-endian words). `0x08` starts the app.
- App: reading `0x01` returns 62 bytes. `[1]` = event type << 4 | finger count, then 6 bytes per point. `EF EF EF` means the firmware crashed, so load it again.

## Driver: `drivers/input/touchscreen/focaltech-ft3680.c` (ours, kernel patch 0006)
- `CONFIG_TOUCHSCREEN_FOCALTECH_FT3680=m`, so it loads after the tail (and its firmware) is mounted.
- DRM panel follower: holds the chip in reset while the panel is off, and loads the firmware again when the panel comes on.

## Log
- 2026-12-17, attempt 1 (boot image sha256 `fc49e387…`, with L3C forced to 3.3 V): **froze early in boot** at about 0.47 s, after `994000.serial: ttyMSM0`. No USB. The kernel config matched the previous kernel except for the new driver, so the cause is in the DT changes. Next: L3C fixed at the stock 3.008 V (image `2c482202…`, saved as `vault/spacewar/boot-history/boot-touch-3v0.img`). The previous good image is saved as `boot_b-touch-before.img` (`69306bb5…`).
- 2026-12-17, attempt 2: RAM-booted (`fastboot boot` from the ABL) with L3C at 3.008 V. **Touch works.** `focaltech-ft3680 spi13.0: FT3680 running, firmware loaded (119284 bytes)`; input3 "FocalTech FT3680 Touchscreen". Denial picked it up straight away. Then written to `boot_b` over SSH (dd, readback `2c482202…`).
- **Correction:** the cause of the first freeze isn't proven. Stock likely runs the touch chip at 3.3 V, and that first boot was also a *warm* reboot from Linux. We stay at 3.008 V, which works. If warm reboots freeze again, look there first.
- Kernel patch: `patches/0006-Input-add-FocalTech-FT3680-SPI-touchscreen-enable-it.patch`.

## Recovering from a bad boot image
1. Force it off: power + volume-up for about 15 s. Hold volume-down while powering on to reach the ABL fastboot (product `Spacewar`, no `denial-install` variable).
2. `fastboot boot <image>` RAM-boots it and writes nothing. Once it works, write it to `boot_b` from the running system.
