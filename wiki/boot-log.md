# Boot log

## Boot 1, 2026-12-17: `fastboot boot` (RAM only), Perpetua 7.3.7+ with the Phonewave rescue ramdisk
**Result: it boots and reaches rescue mode.** dmesg is in `logs/boot1-dmesg.txt` (not committed).

- fdt-handoff works: `/chosen/linux,fdt-handoff` is present, and `androidboot.slot_suffix=_b` is carried over.
- RAM: 11.1 GB visible (a 12 GB model).
- UFS: all 6 LUNs (sda–sdf) and their partitions show up.
- USB gadget: the PC sees `1d6b:0104` "Nothing Phone (1)", with serial = kernel release. Network interface `enp16s0u2` (cdc_ether) and serial port `/dev/ttyACM0`.
- Rescue SSH: `ssh root@10.77.71.2`. The PC needs an address on the link: `nmcli con add type ethernet ifname enp16s0u2 con-name phone-usb ipv4.method manual ipv4.addresses 10.77.71.1/30 ipv6.method disabled`. The interface name may change between ports.
- Display: only the simple framebuffer (`fb0`) from the bootloader. No DRM card.

### Failed or deferred probes
| Device | Reason | Status |
|---|---|---|
| `ae94000.dsi` | `Failed to get supply 'refgen'` | **fixed** in patch 0003 (`REGULATOR_QCOM_REFGEN=y`). Confirmed on boot 2 |
| `pmic-glink` | `failed to initialize pdr` | needs remoteprocs and firmware (adsp), plus qrtr modules. Expected |
| `fsa4480 1-0042` | `-ENODEV` | the chip may only respond with a partner or power. Look into later |
| `*.etm` | CoreSight, unknown reason | harmless |

### Backup
All 87 partitions except `userdata` and `super` were copied with `cat /dev/sdXN` over SSH, along with each LUN's primary and secondary GPT. Stored in `vault/spacewar/backup/` (1.9 GB, git ignores it), with `SHA256SUMS`. This includes **persist, modemst1/2, fsg, fsc, devinfo**.

**Lesson:** `ssh` inside a `while read` loop eats the loop's stdin. Use `ssh -n`.

## Boot 2, 2026-12-17: patches 0001–0003
**Result: the MSM DRM display driver works.** dmesg is in `logs/boot2-dmesg.txt`.
- `card0` is up, and `card0-DSI-1` reports **connected**. fb0 is now `msmdrmfb` (DPU hardware revision 0x70020000).
- The GPU (Adreno 660) is bound, but `qcom/a660_sqe.fw` is missing (-2). It needs linux-firmware's `a660_sqe.fw` / `a660_gmu.bin` and the vendor's `a660_zap.mbn`.
- Only `pmic-glink` is still deferred, which is expected until the ADSP runs.

### Quirks
- The rescue fastboot's `reboot-bootloader` (RESTART2 "bootloader") **booted Android** instead. Mainline is probably missing a reboot-mode (PON) mapping for this ABL. For now, use `adb reboot bootloader` from Android, or hold power + volume down.
- The rescue's dropbear makes a new host key on every boot. Use `ssh -o UserKnownHostsFile=/dev/null -o StrictHostKeyChecking=no root@10.77.71.2`.

## Boots 3–5, 2026-12-17: fixing the display stripes
**Symptom:** the image was striped. The right ~35% of each 540-pixel DSC slice (two slices per line) showed horizontal streaks, on black and on white alike. Frames *were* reaching the panel: writing white to fb0 updated it.

- Forcing 60 Hz (`video=DSI-1:1080x2400@60`) made no difference, so it wasn't the refresh rate or the clock.
- Cause: Perpetua commit `05ba9e9d21` (later reworked in `83300af516`) sets `range_max_qp[0] = 8` at 10 bpc / 8 bpp for every panel. That's the DSC model's pre-SCR value, which suits CSOT panels. The Nothing Phone (1)'s RM692E5 decoder follows **VESA DSC 1.1 Table E-5** (value 4). Perpetua has a per-panel opt-out: `MIPI_DSI_MODE_DSC_TABLE_E5`, which visionox-nt37705 also uses.
- **Fix:** patch 0004 sets `MIPI_DSI_MODE_DSC_TABLE_E5` in `panel-visionox-rm692e5.c`. The picture is clean at **120 Hz**.
- How to report the right DSC fault: the stripes are at the same x position in every slice, so the problem is in the rate control or the decoder, not the link.
