# This phone (checked 2026-12-17)

| | |
|---|---|
| Model | A063 (Spacewar) |
| adb serial | P3228N000577. An emulator is also attached, so use `export ANDROID_SERIAL=P3228N000577` |
| Build | Nothing OS **V3.2-250926-1631**, Android 15 (`AQ3A.240929.001`) |
| Fingerprint | `Nothing/Spacewar/Spacewar:15/AQ3A.240929.001/2509261631:user/release-keys` |
| Stock kernel | 5.4.274-qgki |
| First API level | 31 (launched with Android 12) |
| Bootloader | **unlocked** (2026-12-17). Bootloader version 00872-LAHAINA-2.487493.1, fastboot serial 370f369 |
| Active slot | `_b` |
| Storage | UFS (`1d84000.ufshc`) |

## Partitions
A/B. There is **no `init_boot`**, so the ramdisk is in `vendor_boot`. This matches the Perpetua `android-gki` "Android 12, v3 boot image" case.

Must never be written, and should be backed up once we have root or a rescue shell: `persist` (sensor/camera calibration), `modemst1`, `modemst2`, `fsg`, `fsc` (IMEI/modem EFS), `devinfo`, `frp`.

Boot chain: `boot_a/b`, `vendor_boot_a/b`, `dtbo_a/b`, `vbmeta_a/b`. `userdata` is the target for the rootfs.

## Notes
- The fastboot USB ID shows as `18d1:d00d`.
- `fastboot getvar` once hung with no timeout. Wrap fastboot calls in `timeout`.

## Stock images
From the Spacewar Archive release `Spacewar_V3.2-250926-1631`. The `image-boot` and `image-firmware` archives are downloaded, and all 22 images pass the archive's SHA-256 checks. They're stored locally in `stock/V3.2-250926-1631/img/` (git ignores them).
- `boot.img`: header **v3**, kernel 43 MB plus a 9 MB generic ramdisk, empty cmdline.
- `vendor_boot.img`: header **v3**, 1.7 MB vendor ramdisk, 9.8 MB of DTBs. Its cmdline starts `androidboot.hardware=qcom ...`.
- The DTBs in vendor_boot are generic QTI trees. For SM7325 (msm-id 0x1db) the bootloader picks "Qualcomm Technologies, Inc. Yupik SoC", compatible `qcom,yupik`, then applies the Nothing overlay from `dtbo`.
- `fastboot fetch` does **not** work: fastbootd reports no max-fetch-size.
