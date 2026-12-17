# Fingerprint

Started 2026-12-17.

## What the phone has

- Goodix under-display **optical** sensor. Stock: `goodix_fp.ko` + `libgf_hal.so` (HIDL 2.3), and the signed
  trusted app `goodixfp64` (vendor/firmware, split `.mdt/.b00-.b07`), Goodix "shenzhen" algorithms, G3S chip
  support in the app. The HAL talks to it through **QSEECom** (`QSEECom_start_app/send_cmd`), files under
  `/data/vendor/goodix`.
- SPI bus QUP SE14 belongs to the secure world. Stock node `goodix,fingerprint`: `fp-gpio-power` GPIO 2,
  `fp-gpio-irq` 34, `fp-gpio-reset` 61, `panel = rm692e5`.

## Phonewave pieces that fit

- `services/fingerprint/goodix` (nx809j, GUM5228 ultrasonic): loads `goodixfp64` through qcomtee's
  **IQSEECom compat app loader** (`registerLegacy`, object 122), the legacy path our app needs.
  `goodix-probe --version|--identify|--load goodixfp64.elf`.
- `services/fingerprint/g3s` (ivan, G3S optical but on Trustonic): packet set for the same chip family.
- fprintd + `fingerprint-phonewave` + `libfprint-phonewave` are already installed on the image.
- Optical sensors need `/dev/fp_illumination` in the panel driver (bright spot while a finger is down); our
  `panel-raydium-rm692e5.c` has none yet.

## Steps

1. Kernel (patch 0013): `vreg_fp_3p3` (fixed regulator on GPIO 2) and a `goodix,g3s` `tee-fp` node (reset 61
   active-low, IRQ 34), `CONFIG_TEE_FP=m`. boot-fp1.img.
2. `goodix-probe` built on the phone (`~/build/gfout`, gcc from pacman; pinned quic-teec/QCBOR/minkipc
   cloned by `build.py`). The assembled `goodixfp64.elf` stays on the phone/host, never in git.
