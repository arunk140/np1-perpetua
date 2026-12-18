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

## Boot 6, 2026-12-17: firmware and modules (patches 0001–0005)
Still a RAM boot. The tail (`out/tail.erofs`, 17 MiB) was copied over SSH and loaded by hand, because the early userspace only finds a tail on the boot **partition**:
```sh
cat out/tail.erofs | ssh root@10.77.71.2 'cat > /run/tail.erofs'
# on the phone:
r=$(uname -r); mkdir -p /lib/modules; mount -t erofs -o ro,loop /run/tail.erofs /lib/modules
echo -n /lib/modules/$r/firmware > /sys/module/firmware_class/parameters/path
/lib/modules/$r/libexec/stock-firmware /lib/modules/$r _b      # mounts modem_b (vfat) under dsp/
find /sys/devices -name modalias -exec cat {} + | sort -u | xargs -n 50 modprobe -a -q
modprobe -a qrtr qrtr-smd qcom_pd_mapper qcom_battmgr; modprobe -r qcom_q6v5_pas; modprobe qcom_q6v5_pas
```
| Part | Result |
|---|---|
| ADSP, CDSP, WPSS | **running**, booted from the stock modem partition's `.mdt` files |
| Modem | offline. Needs the `rmtfs` daemon (userspace) |
| IPA | driver setup completed |
| Wi-Fi (ath11k WCN6750) | **`wlan0` exists**, firmware WLAN.MSL.1.0.1-00816. `regulatory.db` missing |
| Battery (qcom_battmgr) | **works**: 99%, charging, 4.35 V, 30.0 °C. USB and wireless supplies are reported too |
| Audio (APR on ADSP) | services register |
| GPU | **`a660_sqe.fw` and the GMU load** on first open, GMU firmware v3.1.10. devfreq 315 MHz |
| `pmic_glink_altmode` | deferred: no mode-switch (the FSA4480 reports -ENODEV) |

Notes:
- `qcom_q6v5_pas` probes before `qrtr` loads ("failed to initialize qmi handle"). QRTR is a protocol, not a device, so modalias never loads it. The installed system needs qrtr/qrtr-smd/qcom_pd_mapper loaded at boot.
- Firmware sources: `a660_sqe.fw` and `a660_gmu.bin` from linux-firmware (the vendor's copies differ); `a660_zap`, `ipa_fws` (= `yupik_ipa_fws.elf`) and `vpu20_1v.mbn` from stock `vendor.img`; `ath11k/WCN6750/hw1.0/board-2.bin` from linux-firmware. These are assembled in `vault/spacewar/firmware/tail` with SHA256SUMS. Nothing is committed.
- `tools/build-boot.sh` builds the kernel, release folder, ramdisk, tail and `out/boot.img` in one step.

## boot-pr1.img (2026-12-18): the upstream PR branch
- Built from `spacewar-pr` (rebased onto `perpetua/v7.3` 3f760a095, with haptics and Glyph) in the
  pr-prep worktree: `KERNEL_SRC=… KERNEL_OBJ=… tools/build-boot.sh`. SHA-256 3e402c56…, on boot_b
  (way back: `boot-fp6.img`, e6190ae7…).
- Checked after boot: handoff, model, no failed units, panel, touch, Wi-Fi online (associates ~15 s
  after boot), sound card and bottom-mic samples, cameras, fingerprint (fprintd, tee_fp,
  fp_illumination), USB-C partner, charging, sensors, vibration, 16 Glyph zones.
