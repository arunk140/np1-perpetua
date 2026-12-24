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

## Microphones

Working since `boot-mic3.img` (sha256 c03d15f2…), kernel patches 0008 and 0009; the third mic since
`boot-mic4.img` (sha256 95158aa6…), patch 0010.

- **0009 (DT):** WCD9385 (reset GPIO 83; L18B rxtx/io, L17B buck, BOB mic bias at stock's
  2.75/2.70/2.75/2.75 V; no us-euro switch, because qcard's GPIO 81 is our touch interrupt), the
  LPASS RX/TX/VA macros on `q6afecc` clocks (the RX macro on the TX core clocks, as
  `qcs6490-audioreach.dtsi`), SoundWire swr0 (RX, codec@0,4) and swr1 (TX, codec@0,3), and a
  "WCD Capture" link on `TX_CODEC_DMA_TX_3` into MultiMedia2 (`hw:0,1`).
- **0008 (driver):** [sc7280-mainline PR #50](https://github.com/sc7280-mainline/linux/pull/50),
  unmerged. Since 7.3, `lpass-tx-macro` drops its macro/dcodec votes on runtime suspend; the DSP
  then powers down the codec core and capture returns only zeros. The patch holds the votes while
  bound. Without it every sample was exactly 0 even though every DAPM widget was on.

Which mic is which (tone on one speaker, level at each input):

| Input | bottom speaker | top speaker | mic |
|---|---|---|---|
| AMIC1 (ADC1) | −31 dB | −45 dB | bottom (stock's handset mic) |
| AMIC3 (ADC2, INP3) | −38 dB | −25 dB | top |
| AMIC2 | silent | silent | headset input, no jack |
| AMIC5 (ADC4, INP5) | −35 dB | −22 dB | second top mic (stock pairs it with AMIC1 for calls) |
| AMIC4 (ADC3, INP4/INP6) | silent | silent | not wired |

UCM: `Mic1` (bottom, default), `Mic2` (top) and `Mic3` (second top) in `HiFi.conf`, all on DEC0.

ADC3/ADC4 reach the TX macro on the second SoundWire port (lane 1, as stock's `lahaina-port-config.h`).
Mainline drives this LPASS v9.4 TX macro with v9 data, so they arrive on the mux inputs it names
`SWR_DMIC0`/`SWR_DMIC1` (stock: `SWR_MIC4`/`SWR_MIC5`); the DT routes `ADC3_OUTPUT`/`ADC4_OUTPUT` there. PipeWire shows
"Built-in Audio Bottom microphone" with the top mic as a second port.

Still open:
- Selecting `SWR_DMIC0/1` logged once `tx_macro … ASoC error (-16)` on register 0xc0 (written while the macro was runtime-suspended); capture works.
- The RX SoundWire bus logs `clock stop deprepare wait failed:-110` every few seconds (harmless so far).
- Headset detection (MBHC) runs on a phone without a jack; its interrupt fires once at boot and the TX slave stays in Alert.
- [PR #37](https://github.com/sc7280-mainline/linux/pull/37) (q6afe channel mask) is needed only to record on decimators other than DEC0, as stock does with DEC1/DEC2.
- [alsa-ucm-conf PR #11](https://github.com/sc7280-mainline/alsa-ucm-conf/pull/11) has another spacewar mic UCM to compare.

**Do not read every `/sys/kernel/debug/regmap/*/registers`.** Unclocked MMIO regmaps raise a
synchronous external abort and the phone locks up and reboots (2026-12-17, saved by pstore in
`/sys/fs/pstore/console-ramoops-0`). Read only the audio regmaps (`3220000.codec-tx_macro`,
`sdw:3:0:0217:010d:00:3-wcd938x_csr`), and only while a stream holds their clocks.

## Charging note

From a PC's USB port the charger negotiates SDP with a 100 mA input limit, which does not keep up
with the screen on. Use a wall charger.

## Stutter in Android apps (2026-12-17)

- `pw-top` counted about 23 errors a second on the speaker sink while an Android app played, with the CPU 96% idle. DroidLoom asks for
  256-frame cycles (`PW_KEY_NODE_LATENCY` in its `pipewire.c`); the ALSA period of this DSP is 480 frames, so its position moves in
  steps larger than a cycle and the buffer runs dry.
- Output restarted three times per setting, errors counted over about 5 s: 256 frames 23.5/s each time, 512 and 1024 none. Going from a
  larger cycle back to 256 without a restart hides the fault, because the extra fill stays.
- Fix: `device/spacewar/audio/50-spacewar-quantum.conf` -> `/etc/pipewire/pipewire.conf.d/`, `default.clock.min-quantum = 512`
  (10.7 ms a cycle instead of 5.3). Set live with `pw-metadata -n settings 0 clock.min-quantum 512`.
- After it: three restarts, about two errors as the first one started, then none; none in 20 s of steady playback. Measured on the
  speaker only, not Bluetooth, USB or calls. Not checked: a restart of the phone (`pw-config` shows the file is read).
- Undo: delete the file and restart.


## Mic and system sleep (2026-12-24, PR #186 v2)
Releasing the TX macro's `LPASS_HW_MACRO`/`DCODEC` votes in s2idle lets the ADSP sleep (59 s of 62 s),
but capture after resume is all zeros, the same as the original runtime-suspend bug. So the state
the codec core loses has to be restored (or the votes kept). Details: `upstream-pr/review-1/README.md`.

### Root cause found (2026-12-24): the SWR AMIC clock controls
- After the LPASS codec core loses power, `CDC_TX_TOP_CSR_SWR_AMIC0_CTL` (0x0d0) and `AMIC1_CTL` (0x0d4)
  in the TX macro come back at their hardware reset value **0x0e** (CLK_SEL field, bits 3:1 = 7). They are
  marked volatile, so `regcache_sync()` never restores them, and only component probe writes them (to 0).
  With 0x0e the SoundWire mic path's clock is off and every capture sample is 0.
- Found by diffing hardware registers (regmap debugfs with `cache_bypass`, only while a stream holds the
  clocks) between a working boot and the broken state. The only other TX macro differences were
  wrong-default registers that don't matter. WCD938x: only HPH registers differed.
- Proof: writing 0x00 to both through `/dev/mem` during a broken recording brought real audio back within 0.5 s.
- **Any** s2idle reproduces it, even with the USB cable in (the votes still drop, and the ADSP sleeps briefly).
- `FREQ_MCLK` (0x090) always reads 0 in hardware, even when it works: that one is a red herring.
- The same bug and fix were already in Armbian for QCS6490 (SC7280 family), by SuperKali, 2026-12-11:
  https://github.com/armbian/build/blob/main/patch/kernel/archive/qcs6490-7.3/0707-ASoC-codecs-lpass-tx-macro-restore-SWR-mic-clocks-on.patch
  It writes both controls in `tx_macro_runtime_resume()` after the cache sync, so no clock votes are needed.
  That makes the sc7280-mainline PR #50 vote-holding patch unnecessary.
- Tools: `upstream-pr/review-1/regdump.sh` and `devmem.py` (refuses to touch MMIO unless the TX macro is
  runtime-active: unclocked reads lock the phone up).
- **v3 confirmed on the phone (2026-12-24):** with the Armbian fix the mic works after idle, after s2idle
  with the cable in, and after a 62 s s2idle with it out. No votes held (enable count 0 at idle), and the
  ADSP now sleeps, also while the phone is awake. CX collapse/AOSS/DDR still 0: a separate, non-audio problem.
