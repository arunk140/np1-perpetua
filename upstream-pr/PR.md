This series adds the Nothing Phone (1) (`spacewar`, Qualcomm SM7325 / Snapdragon 778G+, model A063) to `perpetua/v7.3`. Mainline already has `sm7325-nothing-spacewar.dts`. The series adds:
- its handoff description
- the drivers this tree was missing for it: the FocalTech FT3680 touchscreen and the Awinic AW21018 Glyph LED driver (the latter written by notrealOS)
- the features I brought up on the phone one at a time
- an SM7325 configuration fragment and `devices/spacewar/`

It holds no firmware, userspace or boot images.

The bring-up notes, with every boot, measurement and dead end along the way, are public in the project wiki: https://github.com/arunk140/np1-perpetua/tree/main/wiki (start at [README.md](https://github.com/arunk140/np1-perpetua/blob/main/wiki/README.md); the review-1 work is in [audio.md](https://github.com/arunk140/np1-perpetua/blob/main/wiki/audio.md) and [upstream-pr/review-1](https://github.com/arunk140/np1-perpetua/tree/main/upstream-pr/review-1)).

**Updated 2026-12-24 (v4): voice calls.** With a SIM in, the modem registers and data, SMS and calls work. Four commits add call audio: the ADSP's voice services in `kodiak.dtsi`, the call's front end in the sound card, and two TFA987x controls (an output switch, so a handset call can play on the earpiece amplifier alone, and the amplifier's total gain, to make that call quieter). Calls work on the earpiece and on speaker, in both directions, switching between them during the call. The topic is rebased onto `perpetua/v7.3` 3fda974c9675.

**Earlier on 2026-12-24, for review 1** (details in the reply comment): the `qcom-spmi-haptics` commit now only caps the FIFO drive voltage (no native `FF_RUMBLE`); the `lpass-tx-macro` commit is now SuperKali's fix that restores the SWR mic clock controls on runtime resume, instead of holding the macro and dcodec votes; rebased onto `perpetua/v7.3` a3529d72955e, which also drops the console-font lines from `devices/spacewar/kernel.config`.

## At a glance

| | |
| --- | --- |
| **Works, tested on the phone** | display, GPU, touch, storage, USB gadget and USB-C, Wi-Fi (client and hotspot), speakers, microphones, charging, battery, sensors, suspend to RAM, front and ultra-wide cameras, fingerprint, vibration, Glyph lights, modem (mobile data, SMS), voice calls (earpiece and speaker) |
| **Works only in part** | GPS (engine starts and gets orbit data; no fix indoors yet) |
| **Not tested** | Bluetooth, thermal, USB host mode, DisplayPort, USB-PD fast charging, power use while asleep |
| **Does not work** | video encoder (`qcom_iris`) |
| **Not implemented** | main camera (IMX766, C-PHY), headset detection, USB-C and DisplayPort audio, RTC set, `reboot bootloader` |

## Device and boot chain

- Device: Nothing Phone (1), model A063, codename `spacewar`, SoC SM7325 (upstream dtsi `sm7325.dtsi`, SC7280 family).
- Stock firmware: Nothing OS V3.2-250926-1631, stock kernel 5.4.274-qgki.
- Boot chain: launched with Android 12, header v3 `boot` and v3 `vendor_boot`, no `init_boot`. `devices/boot/android-gki boot STOCK-boot.img Image OUT --ramdisk RAMDISK` writes the kernel and the ramdisk into `boot`; `vendor_boot`, `dtbo` and `vbmeta` stay stock.

## Handoff

The stock tree is **reconstructed**: this phone has run only Linux for a while, and the handoff drops the bootloader's tree, so it can't be read back. Following `add-device` step 0.4:

- Socinfo id 475 (0x1db) selects the `Yupik SoC` base tree (`qcom,yupik`, msm-id `0x1db`) from the slot's `vendor_boot`. The `Yupik QRD` overlay from `dtbo` (board-id `0x1000b`) is applied on top with `fdtoverlay`.
- `/memory` and `/chosen/linux,initrd-*` come from the running phone's `/sys/firmware/fdt`.
- `/chosen/bootargs` is the stock `vendor_boot` command line plus `androidboot.slot_suffix=_b`.
- SHA-256 `dc845d59ed5bd94e5ecb3bb9ec7253695c1fd05d94eca8d21146fce50eb92e7b`, attached as `spacewar-stock-reconstructed.dtb`. It holds no per-unit values: the serial number and MAC addresses are passed only in the ABL's boot arguments, which this tree doesn't have.
- `stock-model` lists both `Qualcomm Technologies, Inc. Yupik QRD` and `... Yupik SoC`. Which one ends up at the root depends on whether the ABL applies the overlay's root properties. `fdtoverlay` doesn't, so the fixture keeps `Yupik SoC`.
- No `stock-bootargs`: every word of the stock command line is generic Qualcomm. Nothing in it names the phone.

```text
$ devices/handoff/test sm7325-nothing-spacewar.dtb spacewar-stock-reconstructed.dtb 0xa0080000 0xa32effff
ready: the kernel boots its built-in tree
model: Nothing Phone (1)
bootargs: rdinit=/init panic=10 loglevel=7 log_buf_len=2M clk_ignore_unused pd_ignore_unused bootconfig androidboot.slot_suffix=_b
memory: 8 ranges, 27 reservations
initrd: 0xafb79000-0xafffe56c
(exit 0)
```

The kernel range is the phone's `Kernel code` start to `Kernel data` end in `/proc/iomem`. Each other qcom device's dtb (ai2202, aston, barbet, erhai, gts7xllite, hawao, iceland, infiniti, lavender, lemonade, nx809j, pong, pudding, roadstr, rtwo, vili) with this stock tree exits 2. I have no other device's stock tree to test this dtb against.

On the phone, every boot of this kernel shows the empty `/sys/firmware/devicetree/base/chosen/linux,fdt-handoff`, and `androidboot.slot_suffix=_b` is carried over.

## Build and checks

Base `3fda974c96752f137863b736976f03c7a582da6b`, topic `9b5a7c6a1068228201ceef0ac125ad35a5510271`, clang 22.1.8.

```text
$ ARCH=arm64 LLVM=1 devices/config spacewar "$OUT"
(no output, exit 0)
$ make ARCH=arm64 LLVM=1 O="$OUT" Image modules dtbs
(exit 0, no warnings)
$ devices/check spacewar "$OUT" 3fda974c96752f137863b736976f03c7a582da6b
(every line ok, dt-schema included; skips only the identity comparison with cheetah, ivan, oriole, p3mini, pissarro and tb373fu, whose dtbs this build does not make; exit 0)
```

- `scripts/checkpatch.pl --no-signoff` on each commit: no errors. Eight warnings remain:
  - two `msleep() < 20 ms` in the FT3680 driver: the boot-ROM entry timing was found on the phone with `msleep`, and I didn't want to change it untested
  - the 123-column `bootargs` line, as on `pong`
  - three 106-column `qcom,protection-domain` lines in `kodiak.dtsi`, the same line the file's four existing APR services carry
  - "does MAINTAINERS need updating?" for `panel-visionox-rm692e5-fp.h` and the `goodix,g3s` binding: the other `-fp.h` headers and fingerprint bindings have no MAINTAINERS entries either
- dt-schema: the only finding is the `chosen: 'fdt-handoff'` entry in `devices/spacewar/dt-schema.known`, the same one ai2202, hawao and lemonade list.

## Features in detail

The device tree, drivers and configuration were tested on the phone on the same patches over `perpetua/v7.3` at `03e189ba5` (7.3.7). The rebases onto `a3529d72955e` (7.3.10) and then `3fda974c9675` applied without conflicts. I then booted this exact topic (v4) on the phone, as a boot image built from it (SHA-256 `48732cb3…`), and checked:
- the empty `linux,fdt-handoff`, and model "Nothing Phone (1)"
- no failed systemd units, except `systemd-backlight` at boot on this base (see below)
- the panel connected and on, and touch
- Wi-Fi associated and online
- the sound card, with recording from the bottom microphone (real samples, not zeros)
- the cameras' video nodes
- fingerprint (`fprintd`, `/dev/tee_fp`, `/dev/fp_illumination`)
- USB-C port and partner, and charging
- the ADSP sensors
- a vibration through `hapticd`, rumbles (equal, strong-only, weak-only, and 10 in a row), and the Glyph zones
- the microphones after idle and after s2idle, with the macro and dcodec votes released while idle
- UFS with the inline crypto engine after the new ICE scaling commits (this tree has no ICE OPP table, so nothing scales), and a 40 s s2idle
- a voice call: heard both ways on the earpiece, then on speaker, then on the earpiece again

On this base, `systemd-backlight@backlight:ae94000.dsi.0` fails at boot with `EINVAL`. With no framebuffer console (e8292b4cbc24), the panel is still off when it restores the brightness about 8 s into boot, and rm692e5 sends the brightness DCS anyway. This is not from this series: rm692e5's backlight path is mainline's. The brightness works once Denial has the screen on. A fix will follow separately.

### Works, tested on the phone

| Feature | Notes |
| --- | --- |
| Display and backlight | RM692E5, 1080×2400 at 120 Hz with DSC. Needs the DSC Table E-5 change: without it the right part of every slice shows horizontal streaks |
| GPU | Adreno 660; Denial Mobile runs on Turnip (Vulkan) |
| Touch | FocalTech FT3680, new driver. The chip is flashless: the firmware (`ft3680.bin`, extracted from stock `fts_tp.ko`) is loaded through `firmware-name` |
| Storage | UFS, all six LUNs |
| USB | Gadget (NCM/ECM and ACM). USB-C with UCSI and altmode after the FSA4480 retry |
| Wi-Fi | WCN6750 (ath11k), client and access point |
| Speakers | Both TFA9873 amplifiers. No speaker protection, so userspace caps the volume at −6 dB, as on `pong` |
| Voice calls | The call's audio runs between the modem and the ADSP's voice services (q6voice: MVM, CVS, CVP) and never reaches the CPU. The board links the `VoiceMMode1` front end, and userspace holds it open during a call. The upper amplifier is the earpiece: the new TFA987x output switch turns the lower one off for a handset call, and the total gain control makes the earpiece 8.8 dB quieter (TDMSPKG 6 → 15, measured with the phone's microphone). The speaker button switches back to both. Tested on real calls: heard both ways, from the start and across the switches |
| Microphones | Bottom, top and second top on the WCD9385. Needs the `lpass-tx-macro` SWR mic clock fix, without which capture returns only zeros once the LPASS codec core has lost power (after runtime suspend or s2idle). Tested after idle and after a 62 s s2idle |
| Charging and battery | The phone charges on this kernel (ADSP charger and fuel gauge through PMIC GLINK): 1.2–1.4 A into the battery at about 83 % from a wall charger |
| Sensors | ADSP sensors (accelerometer, gyroscope, compass, light, proximity) through `hexagonrpcd` in userspace; auto-rotate works |
| Suspend | `mem` (deep): sleeps the full `rtcwake` time, wakes on the RTC alarm and the power key; Wi-Fi, display, touch and speakers work after resume |
| Cameras | Front IMX471 and ultra-wide S5KJN1: raw capture and a camera app |
| Fingerprint | Goodix optical sensor under the panel, through `tee-fp` and qcomtee: enroll and unlock in Denial Mobile. Needs the qcomtee below-4 GiB option and the panel's `/dev/fp_illumination` |
| Vibration | PM7325B haptics with the stock LRA's values (5880 µs period, 1.27 V RMS, so a 1.8 V peak). Felt at three strengths through `hapticd`; Android apps in DroidLoom find it too. Rumbles go through ff-core's `FF_PERIODIC` emulation |
| Glyph lights | AW21018 on I2C1, powered through GPIO 18. All 16 zones light by name, in the order the bindings give |
| Modem | Boots from the stock modem partition; with a SIM it registers, and mobile data, SMS and calls work |

### Works only in part

| Feature | What works | What's missing |
| --- | --- | --- |
| GPS | The modem's GNSS engine starts, takes the time and has orbit data for 26 satellites | Tested indoors only: no satellite tracked, no fix yet |

### Not tested

Bluetooth, thermal, USB host mode, DisplayPort, USB-PD fast charging, and power use while asleep. Userspace doesn't suspend the phone by itself yet.

### Does not work

- Video encoder (`qcom_iris`): starting an encode resets the phone from below Linux, with no kernel message. This series doesn't change it; userspace keeps `qcom_iris` and `venus` unloaded for now.

### Not implemented

- Main camera (IMX766 on C-PHY): no driver.
- Headset detection, USB-C and DisplayPort audio.
- Setting the RTC (userspace keeps an offset).
- `reboot bootloader` boots Android instead of fastboot (no reboot-mode mapping).
- ramoops keeps no panic record.

## Commits

Bindings and drivers first, then the board, then the configuration, as CONTRIBUTING.md asks. Each commit names the references it was built from in `Link:` trailers: the Nothing stock kernel (NothingOSS/android_kernel_msm-5.4_nothing_sm7325), the stock images (spike0en/Spacewar_Archive), and notrealOS for the Glyph driver, the Glyph channel map and the haptics values.

- `dt-bindings: input: touchscreen: document the FocalTech FT3680`, `Input: add FocalTech FT3680 SPI touchscreen driver`.
- `ASoC: dt-bindings: qcom,sm8250: ...` and `ASoC: qcom: sm8250: add the Nothing Phone (1) sound card`.
- `ASoC: codecs: lpass-tx-macro: restore SWR mic clocks on runtime resume`, **by SuperKali**, from Armbian's QCS6490 7.3 patches ([0707](https://github.com/armbian/build/blob/main/patch/kernel/archive/qcs6490-7.3/0707-ASoC-codecs-lpass-tx-macro-restore-SWR-mic-clocks-on.patch)), with a paragraph on what we measured on SM7325. The SWR AMIC0/1 clock controls are volatile and reset to 0x0e when the core loses power; the patch writes them in runtime resume.
- `drm/panel: visionox-rm692e5: ...`: DSC Table E-5, and `/dev/fp_illumination` for `nothing,rm692e5-spacewar` only, in the `-fp.h` form of ams643ag01.
- `usb: typec: fsa4480: retry the ID read after the supply comes up`.
- `tee: qcomtee: optionally allocate shared memory below 4 GiB` (`CONFIG_QCOMTEE_SHM_BELOW_4G`, default off).
- `dt-bindings: misc: document the Goodix G3S fingerprint platform control`. tee-fp already matches `goodix,g3s` (ivan uses it too), but no binding described it.
- `Input: qcom-spmi-haptics - cap the FIFO drive voltage`: a `FF_CUSTOM` buffer chose its own peak voltage, up to 10 V. It is now capped at twice `qcom,vmax-microvolt`, which is what the stock effects use.
- `dt-bindings: leds: document the Awinic AW21018` and `leds: add Awinic AW21018 driver`. The driver was **written by notrealOS** (authored as them), after Nothing's downstream `leds_aw210xx.c`, and is GPL-2.0-only.
- The board: fdt-handoff, USB default role, DSP firmware from the stock modem partition (as `pong`), touchscreen, speakers, microphones, cameras, fingerprint, haptics and Glyph lights.
- `arm64: configs: sm7325: add the SM7325 fragment` and the `devices: spacewar:` commits.
- Calls (v4): `arm64: dts: qcom: kodiak: add the ADSP's voice services`, `arm64: dts: qcom: sm7325-nothing-spacewar: add the voice call link` (also builds q6voice), `ASoC: codecs: tfa987x: add an output switch` and `ASoC: codecs: tfa987x: add a total gain control`. woodyst's postmarketOS series for the phone ([spacewar-pmos](https://github.com/woodyst/spacewar-pmos)) has the same switch and a TDMSPKG control (not inverted there); the TFA987x commits link to it.

## Shared changes

These touch code other devices build:
- `lpass-tx-macro`: every SoC using the driver now writes `SWR_AMIC0/1_CTL` (to `CDC_TX_SWR_MIC_CLK_DEFAULT`, the value component probe already wrote) on each runtime resume instead of once at component probe. No clock votes are held.
- `fsa4480`: only the failure path of the ID read changes.
- `qcomtee`: only with the new option on.
- The sm8250 machine driver: a new compatible.
- `visionox-rm692e5`: only the Nothing Phone (1) uses this panel.
- `kodiak.dtsi`: the MVM, CVS and CVP services under the ADSP's APR. They bind only with `CONFIG_SND_SOC_QDSP6_Q6VOICE`, which only spacewar's configuration enables. The other kodiak boards in the tree (fp5, the QCM6490 IDP, RB3 Gen 2, Radxa Dragon Q6A, taoyao) get the nodes but build no driver for them.
- `tfa987x`: two new controls per amplifier, `Output Switch` (on by default, so the DAPM path is the same as before until userspace switches it off) and `Total Gain Volume` (reads the reset value; nothing writes it unless userspace does). aston, instantnoodle, lemonade and pong have two amplifiers, each with a `sound-name-prefix`, so the names stay unique; ivan has one. For v4, `tfa987x.c` compiles with `W=1` and no warnings in each of those five devices' configurations (run through `devices/config`); none of them is tested on hardware.
- `qcom-spmi-haptics`: the FIFO voltage cap also applies on aston, infiniti, pudding, rtwo and vili; a buffer above twice their `qcom,vmax-microvolt` now plays at the cap.

Before review 1, at base `3f760a095`, I checked all 21 other devices on the build machine, not on hardware. Since then both changed shared commits have only got smaller (the haptics commit lost `FF_RUMBLE`; the TX macro commit is now a 6-line write in runtime resume), and they were compiled with `W=1` only in the spacewar configuration. For each device I:
1. ran `devices/config`
2. built its dtb
3. compiled the changed C files its configuration enables, with `W=1`
4. ran `devices/check <device> OBJDIR 3f760a095`

Results:
- Every dtb builds, and the changed files compile with no warnings for every device.
- The code checks (board checks, included code, module parameters, `.inc` files) pass for every device.
- ai2202 and hawao pass completely.
- The other devices fail dt-schema only on nodes of their own trees. Examples: barbet's pinctrl, erhai's aw88261 supplies, infiniti's `oneplus,project-info`, the MediaTek devices' clocks, and the tree-wide `chosen: fdt-handoff` finding on devices without a `dt-schema.known`.
- These findings can't come from this series. It changes only `sm7325-nothing-spacewar.dts`, adds three new bindings, and adds one compatible to `qcom,sm8250.yaml`, so every other device's dtb is the same as on the base.

I could test none of the other boards on hardware.

## AI use and testing limits

I used Claude Opus 5.5 (Anthropic) in Claude Code for porting, debugging, the bindings and drafting; each commit of mine carries `Assisted-by: Claude:claude-opus-5-5`. I answer for the result. Not tested on hardware: the three new bindings beyond `dt_binding_check`, and every shared change on other boards.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
