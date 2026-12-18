<!--
Draft. Fill in every TODO before opening the pull request (see NOTES.md).
Title:
devices: spacewar: Add the Nothing Phone (1) (SM7325)
-->

This series adds the Nothing Phone (1) (`spacewar`, Qualcomm SM7325 / Snapdragon 778G+, 12 GB model A063) to `perpetua/v7.3`. Mainline already has `sm7325-nothing-spacewar.dts`; the series adds its handoff description, the drivers this tree was missing for it (FocalTech FT3680 touchscreen), the features I brought up on the phone one at a time, an SM7325 configuration fragment and `devices/spacewar/`. It holds no firmware, userspace or boot images.

## Device and boot chain

- Device: Nothing Phone (1), model A063, codename `spacewar`, SoC SM7325 (upstream dtsi `sm7325.dtsi`, SC7280 family).
- Stock firmware: Nothing OS V3.2-250926-1631, Android 15 (`AQ3A.240929.001`), stock kernel 5.4.274-qgki.
- Boot chain: launched with Android 12, header v3 `boot` and v3 `vendor_boot`, no `init_boot`. `devices/boot/android-gki boot STOCK-boot.img Image OUT --ramdisk RAMDISK` writes the kernel and the ramdisk into `boot`; `vendor_boot`, `dtbo` and `vbmeta` stay stock.
- The bootloader picks a `qcom,yupik` tree from `vendor_boot` and applies a `dtbo` overlay. TODO: the `stock-model` / `stock-bootargs` words that name this phone (see "Handoff").

## Handoff

TODO, after capturing the stock tree:

- Stock tree: TODO (captured or reconstructed, from which boot), SHA-256 `TODO`, attached as TODO (serial number and other per-unit values zeroed at equal length).
- `devices/handoff/test sm7325-nothing-spacewar.dtb spacewar-stock.dtb TODO-KERNEL-START TODO-KERNEL-END` → TODO (expected 0).
- This dtb against the other stock trees I have: TODO (expected 2 each).
- Other devices' dtbs against this stock tree: TODO (expected 2 each).

On the phone, every boot of this kernel shows the empty `/sys/firmware/devicetree/base/chosen/linux,fdt-handoff`, and `androidboot.slot_suffix=_b` is carried over.

## Build and checks

Base `3f760a0959937f11f4a8e52587633eee51fa2f71`, topic `TODO-final-hash`, LLVM TODO-version.

```text
$ ARCH=arm64 LLVM=1 devices/config spacewar "$OUT"
(no output, exit 0)
$ make ARCH=arm64 LLVM=1 O="$OUT" Image modules dtbs
TODO: paste the result of a clean build on the final topic
$ devices/check spacewar "$OUT" 3f760a0959937f11f4a8e52587633eee51fa2f71
TODO: paste the final output; it must pass the fdt-handoff identity check
```

- `scripts/checkpatch.pl --no-signoff` on each commit: no errors. Remaining warnings: two `msleep() < 20 ms` in the FT3680 driver (the boot-ROM entry timing was found on the phone with `msleep`, and I did not want to change it untested); the 123-column `bootargs` line, as on `pong`; and "does MAINTAINERS need updating?" for `panel-visionox-rm692e5-fp.h` and the `goodix,g3s` binding, which match the other `-fp.h` headers and fingerprint bindings, none of which have MAINTAINERS entries.
- The added drivers and the changed shared files compile with `W=1` with no warnings.
- `make dt_binding_check` for the three new bindings and the sm8250 sound card binding: no findings except the maintainer address (TODO).
- dt-schema: the only finding is the `chosen: 'fdt-handoff'` entry in `devices/spacewar/dt-schema.known`, the same one ai2202, hawao and lemonade list. Generic `chosen.yaml` does not allow the child that `arm/fdt-handoff.yaml` describes, and removing it would break bootloader tree identification.

## Features

Tested on the phone, on the same patches based on `perpetua/v7.3` at `03e189ba5` (7.3.7). TODO: boot the final topic once and confirm display, touch, audio, Wi-Fi, cameras and fingerprint; give the hash.

| Feature | Status | Notes |
| --- | --- | --- |
| Display and backlight | Works | RM692E5, 1080×2400 at 120 Hz with DSC. Needs the DSC Table E-5 change: without it the right part of every slice shows horizontal streaks. The panel does not switch to 90 or 60 Hz without a modeset |
| GPU | Works | Adreno 660; Denial Mobile runs on Turnip (Vulkan) |
| Touch | Works | FocalTech FT3680, new driver. The chip is flashless; the firmware (`ft3680.bin`, extracted from stock `fts_tp.ko`) is loaded from `firmware-name` |
| Storage | Works | UFS, all six LUNs; root filesystem on `userdata` |
| USB | Works | Gadget (NCM/ECM and ACM). USB-C with UCSI and altmode after the FSA4480 retry. Host mode and DisplayPort not tested |
| Wi-Fi | Works | WCN6750 (ath11k), client and access point (hotspot) |
| Bluetooth | Not tested | |
| Audio | Partly works | Both TFA9873 speakers (no speaker protection: userspace caps the volume at −6 dB, as on `pong`); three microphones on the WCD9385 (bottom, top, second top). Earpiece-only routing for calls, headset detection, USB-C and DisplayPort audio not done |
| Charging | Works | Yes, the phone charges on this kernel (ADSP charger through `qcom_battmgr`): 1.2–1.4 A into the battery at about 83 % from a wall charger. USB-PD fast charging not verified |
| Battery | Works | Fuel gauge through PMIC GLINK |
| Sensors | Works | ADSP sensors (accelerometer, gyroscope, compass, light, proximity) through `hexagonrpcd` in userspace |
| Thermal | Not tested | |
| Suspend | Works | `mem` (deep): sleeps the full `rtcwake` time, wakes by RTC alarm and power key; Wi-Fi, display, touch and speakers work after resume. Power use while asleep not measured. Userspace does not suspend by itself yet |
| Modem | Partly works | Boots from the stock modem partition; both IMEIs valid, network seen. No SIM was available: registration, calls, SMS and data not tested |
| Cameras | Partly works | Front IMX471 and ultra-wide S5KJN1: raw capture and a camera app. Main IMX766 (C-PHY) has no driver |
| Fingerprint | Works | Goodix optical sensor under the panel, through `tee-fp` and qcomtee (enroll and unlock in Denial Mobile). Needs the qcomtee below-4 GiB option and the panel's `/dev/fp_illumination` |
| Video codec | Does not work | Starting an encode with `qcom_iris` resets the phone from below Linux (no kernel message). Not changed by this series; userspace keeps `qcom_iris`/`venus` unloaded for now |
| Vibration, Glyph lights | Not in this series | Driver work done but not yet tested on the phone; a separate pull request once it is |

Known gaps not addressed here: the RTC cannot be set (userspace keeps an offset), `reboot bootloader` boots Android instead of fastboot (no reboot-mode mapping), and ramoops keeps no panic record.

## Commits

Bindings and drivers first, then the board, then the configuration, as CONTRIBUTING.md asks:

- `dt-bindings: input: touchscreen: document the FocalTech FT3680`, `Input: add FocalTech FT3680 SPI touchscreen driver`
- `ASoC: dt-bindings: qcom,sm8250: ...`, `ASoC: qcom: sm8250: add the Nothing Phone (1) sound card`
- `ASoC: codecs: lpass-tx-macro: keep macro and dcodec votes while bound`, by D.R.racer, from the unmerged [sc7280-mainline/linux#50](https://github.com/sc7280-mainline/linux/pull/50). Since the PM clock conversion, runtime suspend drops the votes, the DSP powers down the codec core and capture returns only zeros
- `drm/panel: visionox-rm692e5: ...` DSC Table E-5, and `/dev/fp_illumination` for `nothing,rm692e5-spacewar` only, in the `-fp.h` form of ams643ag01
- `usb: typec: fsa4480: retry the ID read after the supply comes up`
- `tee: qcomtee: optionally allocate shared memory below 4 GiB` (`CONFIG_QCOMTEE_SHM_BELOW_4G`, default off)
- `dt-bindings: misc: document the Goodix G3S fingerprint platform control`: tee-fp already matches `goodix,g3s` (ivan uses it too) but no binding described it
- the board: fdt-handoff, USB default role, DSP firmware from the stock modem partition (as `pong`), touchscreen, speakers, microphones, cameras, fingerprint
- `arm64: configs: sm7325: add the SM7325 fragment`, `devices: spacewar: add the Nothing Phone (1)`

## Shared changes

These touch code other devices build: `lpass-tx-macro` (every SC7280/SM8250-family audio user), `fsa4480` (only the failure path of the ID read changes), `qcomtee` (only with the new option on), the sm8250 machine driver (a new compatible) and the `visionox-rm692e5` panel (only the Nothing Phone (1) uses it). TODO: build and `devices/check` the other qcom devices with the series. I could test none of them on hardware.

## AI use and testing limits

I used Claude Opus 5.5 (Anthropic) in Claude Code for porting, debugging, the bindings and drafting; each commit carries `Assisted-by: Claude:claude-opus-5-5`. I answer for the result. Not tested on the phone: the series as rebased onto `3f760a095` (TODO until the confirmation boot above), the three new bindings beyond `dt_binding_check`, and every shared change on other boards.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
