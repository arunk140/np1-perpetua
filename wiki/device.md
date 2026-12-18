# Nothing Phone (1)

| | |
|---|---|
| Codename | `spacewar` (postmarketOS name: `nothing-spacewar`) |
| SoC | Qualcomm Snapdragon 778G+ (SM7325, part of the SC7280 / QCM6490 family) |
| Launched with | Android 12 (so: no `init_boot` partition, ramdisk in `vendor_boot`) |
| Bootloader | unlockable |
| Stock kernel | msm-5.4 (5.4.289 on current Nothing OS) |
| Panel | `nothing,rm692e5-spacewar` (DSI) |
| Cameras | Sony IMX766 (main), Samsung S5KJN1 (ultra-wide), Sony IMX471 (front) |
| Glyph LEDs | Awinic AW21018 |

## Mainline status: good
- **`sm7325-nothing-spacewar.dts` is already in mainline and in Linux Perpetua `perpetua/v7.3`**: 1459 lines. It enables the GPU, display (DSI and the panel), PMIC/charging (pmic-glink), USB-C, NFC (PN553), the FSA4480 audio switch, camera I2C/CCI, IPA (modem data), and the RTC/keys.
- postmarketOS runs on it with the `linux-postmarketos-qcom-sc7280` kernel (7.2.9). The notrealOS author uses that setup as a daily phone.
- Perpetua has **no `devices/spacewar/`** yet, and no `sm7325.config` fragment.

### What works on mainline (from notrealOS `spacewar-fixes`, pmOS + kernel 7.2.9)
| Hardware | Status |
|---|---|
| Display, touch, GPU | work (Phosh runs) |
| Main / ultra-wide / front camera | work, **with notrealOS patches** (IMX766 driver is out of tree, imx471 Bayer-order fix) |
| Autofocus | works through a userspace daemon |
| Speaker, main mic | work (PulseAudio forced to s16le; the DSP garbles S24_LE) |
| Bottom mic | **broken** (ADC3 reads zeros) |
| Voice calls | work (q6voice DT changes + UCM VoiceCall.conf) |
| USB-C host | works (L2B regulator at 3.072 V) |
| Glyph | works with the out-of-tree `leds-aw21018` driver |
| Vibration | works (PM8350B haptics); ours works too since boot-fp6: [haptics-glyph.md](haptics-glyph.md) |
| Suspend | **s2idle only**: deep sleep resets the SoC. Draws ~235 mA asleep because the ADSP never sleeps |
| USB plugged in while asleep | used to reboot the phone. USB wake is disabled as a workaround |

### Halium / Ubuntu Touch (Android-based, for reference only)
Nearly everything works on 5.4 + Halium 11, but none of it is mainline. Only useful for comparing behaviour and finding hardware details.

## Notes
- Denial suggests a "Snapdragon 7 Gen 1 or newer". The 778G+ is slightly older, but mainline support is strong.
