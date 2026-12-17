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
| `ae94000.dsi` | `Failed to get supply 'refgen'` | fixed in patch 0003 (`REGULATOR_QCOM_REFGEN=y`), not yet tested |
| `pmic-glink` | `failed to initialize pdr` | needs remoteprocs and firmware (adsp), plus qrtr modules. Expected |
| `fsa4480 1-0042` | `-ENODEV` | the chip may only respond with a partner or power. Look into later |
| `*.etm` | CoreSight, unknown reason | harmless |

### Backup
All 87 partitions except `userdata` and `super` were copied with `cat /dev/sdXN` over SSH, along with each LUN's primary and secondary GPT. Stored in `vault/spacewar/backup/` (1.9 GB, git ignores it), with `SHA256SUMS`. This includes **persist, modemst1/2, fsg, fsc, devinfo**.

**Lesson:** `ssh` inside a `while read` loop eats the loop's stdin. Use `ssh -n`.
