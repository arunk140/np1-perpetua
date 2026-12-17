# Audio

## Speakers: working (2026-12-17)
- Two **NXP TFA9873** amps on **i2c2**. `0x34` is the earpiece/top speaker (left channel), `0x35` is the bottom speaker (right channel, `nxp,tdm-slot = <1>`). Both report revision 0x0b73 (B0).
- Reset is **GPIO 101**, active high. Stock lists it on 0x34 only, so it's taken to be shared. It's pulsed when 0x34 probes, which happens before 0x35.
- Fed over **Primary MI2S** (`q6afedai PRIMARY_MI2S_RX`, `qcom,sd-lines = <1>`): stock RX line mask 0x02, TX (sense) line mask 0x01. The pins are GPIOs 96 (MCLK, unused), 97 (SCK), 98 (data 0, sense in), 99 (data 1, playback) and 100 (WS), all 8 mA with no bias, as stock sets them.
  - Careful: the stock vendor_boot holds 21 base DTBs, and the "Yupik SoC" one is `base17`. `base8` is **Lahaina**, and I misread pins and L3C from it at first.
- Driver: Perpetua's `tfa987x` (16-bit I2S, 48 kHz, no sense). Machine driver: `sm8250.c`, compatible `nothing,spacewar-sndcard`, driver name `sm7325`, card "Nothing Phone (1)". The route control is `PRI_MI2S_RX Audio Mixer MultiMedia1`.
- Kernel patch: `patches/0007-spacewar-speakers-on-the-two-TFA9873-amplifiers.patch`.

## Speaker safety
- Stock runs **speaker protection on the ADSP**: `vendor/firmware/tfa98xx.cnt` holds "SB"/"BQFB"/"MBDRC" algorithm messages and uses the amps' current/voltage sense on data line 0. **We have none.**
- The amps' own gain matches stock: the stock profiles write `TDMSPKG` = 6 (the reset default) and leave `AMPGAIN` at its default (reg 0x52 = 0x17d0).
- This APR firmware's ASM exposes **no volume control**, so the only volume is PipeWire's software volume.
- So WirePlumber caps the speaker sink at **`channelmix.max-volume = 0.5` (−6 dB)**, the same ceiling Phonewave gives the Nothing Phone (2)'s TFA9873s.

## Userspace files (`device/spacewar/rootfs/`, copied onto the phone by hand for now)
- `usr/share/alsa/ucm2/conf.d/sm7325/Nothing Phone (1).conf` and `Qualcomm/sm7325/Nothing-Phone-1/HiFi.conf`: verb HiFi, device Speaker, PCM `hw:0,0`, stereo.
- `etc/wireplumber/wireplumber.conf.d/60-spacewar-speakers.conf`: the −6 dB cap.
- Result: PipeWire sink **"Speakers"** (`alsa_output.platform-sound.HiFi__Speaker__sink`), the default.

## Tests
- Raw ALSA 440 Hz tones, left then right: top then bottom, confirmed by ear.
- The same through `pw-play`.

## Not done yet
- **Microphones**: WCD9385 codec over SoundWire (LPASS TX/VA macros). Stock lists AMIC1-5 and DMICs.
- Earpiece-only routing for calls, USB-C audio, and DisplayPort audio.
- Real speaker protection, which would need the sense data plus an algorithm.
