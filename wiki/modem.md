# Modem

Brought up 2026-12-17 without a SIM (none available to test with).

Stack, as on every phonewave phone: **dmail** (phonewave's modem service, replaces ModemManager;
Denial's Calls/Messages talk to it), whose `modem-setup` starts `rmtfs` (**read-only**, `-r -P`: the
modem's EFS writes stay in memory, `modemst1/modemst2/fsg/fsc` never change) and `tqftpserv`, then
boots the `modem` remoteproc from `qcom/sm7325/nothing/spacewar/dsp/modem.mdt` (stock `modem_b`).

Phone-specific: `device/spacewar/tail/dmail/device.toml` (boot tail; `/etc/dmail/device.toml` overrides):
SM7325 IPA v4.11 endpoints `rx = 2` (AP_MODEM_TX), `tx = 16` (AP_MODEM_RX), in the order vili's working
SM8350 file uses. `rmtfs_mem` stays where upstream's DT put it (`0xf8500000`, 6 MiB).

`systemctl enable dmail` (the package ships it disabled). `arun` is in `dmail`.

## Without a SIM

`dmailctl status`: modem online, **both IMEIs valid**, SIM 1/2 empty, network searching (sees 404-92,
signal 95%). `dmailctl services` lists WDS, DMS, NAS, WMS, Voice, UIM, LOC, IMS, IMSA, PDC, DPM, WDA.

tqftpserv's "failed to open ota_firewall/ruleset" and "mcfg.tmp" are files the modem asks for before
it has written them; harmless.

## Not tested (needs a SIM)

Registration, calls, SMS, mobile data (`dmailctl data up APN`), VoLTE (`[ims]` in device.toml, not set).
Partition backups of the EFS: `vault/spacewar/backup/parts/{modemst1,modemst2,fsg,fsc,persist}.img`.

## GPS (2026-12-18)
- dmail drives the modem's GNSS engine over QMI LOC (`dmailctl location`, up to 15 min).
- Indoors, on boot-fp6: engine unlocks, time injected, session starts, 26 satellites predicted
  (orbit data present), **0 tracked** in 90 s; only the network's coarse position (±1090 km).
  Most likely just indoors. Stock dtbo has no GNSS/LNA node: the modem runs the antenna path.
- GeoClue is installed but inactive until a client asks; dmail feeds it through its NMEA socket.
- Next: run `dmailctl location` with the phone by a window or outside (Wi-Fi SSH).

## SIM in (2026-12-24)
User test with a SIM: **mobile data works, SMS works, calls connect but had no audio.**

## Call audio (2026-12-24): **working** (earpiece, speakerphone, mic, toggle)
Cause: no voice path. On this APR DSP the call's speech runs modem ↔ ADSP voice services (MVM/CVS/CVP) ↔ AFE
ports, and needs the kernel's q6voice (`CONFIG_SND_SOC_QDSP6_Q6VOICE`, not set for spacewar) plus a UCM
`Voice Call` verb for Phonewave's `callaudio` (it logged: "waiting for a sound card with a "Voice Call" UCM verb").
Done the way Perpetua's barbet (Pixel 5a) does it, commits d716138deaa4 / 8b3494e013b2:
- Kernel branch `spacewar-voice` (on `test-bl`), local only:
  022e91dddee5 "arm64: dts: qcom: kodiak: add the ADSP's voice services" (MVM/CVS/CVP + `q6voicedai`; only
  fp5 also uses kodiak's APR, and it doesn't build q6voice), 6effd17b9a03 "sm7325-nothing-spacewar: add the
  voice call link" (`VoiceMMode1` after MultiMedia2 = PCM 2, `Q6VOICE=m`). No driver change: q6voice already
  has `PRI_MI2S_RX Voice Mixer` and `VoiceMMode1 Capture Mixer TX_CODEC_DMA_TX_3`.
- Image `vault/spacewar/boot-voice1.img` (sha256 71379f44…), on boot_b. Fallback: boot-bl1.img.
- UCM: `Qualcomm/sm7325/Nothing-Phone-1/VoiceCall.conf` + a `Voice Call` use case in the conf.d file (in
  `device/spacewar/rootfs/`). Downlink on **both** amps for now (tfa987x has no per-amp mute, so no earpiece-only
  device yet), uplink the bottom mic (AMIC1). Volume `VoiceMMode1 Playback Volume`, mute `VoiceMMode1 Capture Switch`.
- After boot: PCM 2 `VoiceMMode1`, `snd_q6voice` loaded, callaudio found the verb, PipeWire lists "Voice Call".
  Next: a real call.
- First call: downlink heard (on both speakers, as designed), **uplink silent**. The voice port
  (TX_CODEC_DMA_TX_3) runs in stereo (sm8250 BE fixup: 2 ch) but HiFi's Mic1 only feeds DEC0 → channel 0; the
  DSP's voice TX didn't use it. Fix in VoiceCall.conf: DEC0 **and** DEC1 both take AMIC1 (as vili's file).
  Probe during the next call (`callprobe.sh`, recorded the port through MultiMedia2): both channels −56.5 dBFS,
  identical. **User: the other side hears them now.**
- Still to do: earpiece-only (silence the bottom amp, 0x35 "Speaker", during handset calls; tfa987x has no
  control for it yet).
- Harmless at every call start: `soundwire sdw-master-2-0: clock stop deprepare wait failed:-110` (master 2 is
  the RX bus 3210000, unused by calls).
- **Earpiece (2026-12-24, testing):** kernel commit e690acacdf6e "ASoC: codecs: tfa987x: add a playback switch"
  on `spacewar-voice`: a DAPM switch before PWUP gives `Earpiece Playback Switch` / `Speaker Playback Switch`;
  off powers that amp down. **Gotcha:** a virtual DAPM switch starts *disconnected* unless it is inverted
  (`dapm_set_mixer_path_status`: `p->connect = invert`), so `SOC_DAPM_SINGLE_VIRT("Switch", 1)` left both amps
  silent after boot; `SOC_DAPM_SINGLE("Switch", SND_SOC_NOPM, 0, 1, 1)` (as tas675x) starts on.
  Checked: after boot both PWUP on (reg 0x00 = 0x4218); Speaker switch off → bottom amp 0x4211 (PWDN), top stays.
  UCM: `Earpiece` device (switch bottom amp off; priority 100, so calls start there) conflicting with `Speaker`
  (both amps, 50). Image `vault/spacewar/boot-voice3.img` (b113f078…), on boot_b. Call volume set to 4/7 for the
  first earpiece test (no handset gain profile on the amp).
- **Earpiece works (user, 2026-12-24); speaker button and mic too. But the earpiece is too loud** (call volume 4/7).
  Stock sets the handset level in its container/DSP, not in a register we can copy. Measured instead: tone on the
  earpiece amp alone, recorded by the top mic (Mic2), gain written live over I2C (`i2ctransfer -f -y 2 … 0x34`):
  | TDMSPKG (reg 0x5f [9:6]) | 0 | 2 | 4 | 6 (stock) | 8 | 10 | 12 | 15 |
  |---|---|---|---|---|---|---|---|---|
  | 1 kHz at top mic, dBFS | −35.3 | −37.2 | −39.0 | −40.8 | −43.1 | −45.1 | −46.8 | −49.9 |
  Higher is quieter, ~1 dB/step, −8.8 dB at 15. `INPLEV` (reg 0x02 bit 4, "TDM output attenuation") adds
  −5.9 dB (6 → −46.9, 15 → −55.8). Next: pick the level by ear in a call, then a tfa987x gain control set by
  the Earpiece UCM device (the top amp also plays music, so it can't stay lowered).
- **User: earpiece level fine at TDMSPKG 15 (−8.8 dB). But in that call the mic stopped working.** HiFi mic still
  works afterwards (mictest: both mics live), so it's call-specific. That call had a loudspeaker → earpiece toggle
  (callaudio 23:05:20/22). Probe `callprobe2.sh` (mic-port level + controls every ~2 s for 40 s) armed for the next call.
- **Prior art: https://github.com/alghiffaryfa19/debian-nothing-spacewar** (Debian on spacewar, sc7280-mainline 7.2;
  kernel patches from https://github.com/woodyst/spacewar-pmos, GPL-2.0). Its VoiceCall.conf is a draft marked
  untested on the phone. Its TFA patches match ours: 0011 the same inverted virtual DAPM switch ("Output Switch"),
  0017 AMPGAIN as "Amp Gain Volume" (they found only ~4.4 dB over 90 steps), 0020 TDMSPKG as "Total Gain Volume"
  (not inverted there, though higher is quieter). Also worth a look later: Bluetooth SCO offload over SLIMbus
  (0008–0028), WIP IMX766 main camera (0033/0034), an LPASS VA macro "audio reprobe" service.
- Kernel now (spacewar-voice): 1c4bc0ef84a5 "tfa987x: add an output switch" (renamed to woodyst's control name,
  with a Link), 24ef9cef4741 "tfa987x: add a total gain control" (inverted TDMSPKG). Image
  `vault/spacewar/boot-voice4.img` (646afa03…), **not flashed yet** (waiting for the mic probe call).
  VoiceCall.conf updated to match (Earpiece: `Speaker Output Switch` off, `Earpiece Total Gain Volume` 0; back to 9).

### Silent uplink after the first calls: root cause (2026-12-24)
- Calls from 23:04 on: no uplink, even on a clean boot. Probes: the mic port (read via MultiMedia2) carries
  sound at call start, then **exact zeros**; every ALSA control still right; nothing else opens a PCM
  (`fuser`); AMIC0/1_CTL stay 0 (not the review-1 TX macro bug). Hardware dumps (`hwdump.sh`, cache_bypass)
  no-call vs in-call: TX macro and WCD938x TX CSR identical; **TX SoundWire master DP1 PORT_CTRL (0x1124)**
  `0x3000101` → `0x2000101`: EN_CHAN (bits 31:24) lost bit 0 = **ADC1**, the call's mic. ADC2 stayed.
- Mechanism (reproduced, `racerepro.sh`: hold the voice PCM on HiFi, then switch to Voice Call):
  1. On HiFi, `VoiceMMode1 Capture Mixer` is off, so the held voice FE has no BE (`0x101`, no channels).
  2. The Voice Call **verb** EnableSequence turned that mixer on: DPCM starts the TX_CODEC_DMA_TX_3 BE and the
     SoundWire stream at once, with the ADCs switched on at that moment, but HiFi's Mic1 disable had just set
     `ADC1 Switch` 0 → stream carries ADC2 only.
  3. The Voice Call `Mic` device then sets `ADC1 Switch` 1, which the WCD938x does **not** apply to a running
     stream. Zeros for the rest of the call.
  callaudio switches the profile and holds the PCM asynchronously, so whether calls worked depended on order and
  on which profile the card was on (my repro left it on a Voice Call profile once: that call's mask stayed 0x3).
- **Fix (UCM):** the uplink route moves from the verb to the **end of the Mic device's EnableSequence** (and first
  in its DisableSequence), after the ADC/decimator setup. Kernel bug to report: wcd938x ADC switches are ignored
  on a running SoundWire stream.
- My mistake: twice ran a profile-switching test during the user's live call. Test scripts now refuse to run
  while `/dev/snd/pcmC0D2*` is open. Tools: `tools/call-audio/`.
- Fix verified without a call (`callsim.sh`: from HiFi, switch profile and hold like callaudio, 5 × 100 ms):
  3/3 runs DP1 `0x3000101`, mic port live; the hold now succeeds on callaudio's 2nd try (~720 ms).
- **User test call: heard from the start on the earpiece, and still after earpiece → speaker → earpiece.**
- State now: kernel `spacewar-voice` (local): 022e91dddee5 kodiak voice services, 6effd17b9a03 spacewar voice
  link, 1c4bc0ef84a5 tfa987x output switch, 24ef9cef4741 tfa987x total gain; image `boot-voice4.img` on boot_b.
  UCM `VoiceCall.conf` in `device/spacewar/rootfs/`, installed on the phone by hand.
- To do: upstream PR (kernel commits + Phonewave UCM/device files); report the wcd938x "ADC switch ignored on a
  running stream" behaviour; earpiece gain chosen by ear at TDMSPKG 15.
