Thanks for the careful review. Both commits are redone; the branch is updated (head 17fc8c7ba).

**qcom-spmi-haptics:** you're right. ff-core already emulates the rumble through `FF_PERIODIC`, and the native case changed the strength of unequal rumbles. The `FF_RUMBLE` part is gone; the commit now only caps the FIFO drive voltage (`Input: qcom-spmi-haptics - cap the FIFO drive voltage`). On spacewar, `FF_RUMBLE` is still advertised, and equal, strong-only and weak-only rumbles all upload and play; hapticd works as before.

**lpass-tx-macro:** I found the register state, so this is your first option, and no votes are held any more. On SM7325 the TX macro's `CDC_TX_TOP_CSR_SWR_AMIC0_CTL` and `AMIC1_CTL` come back at their reset value 0x0e after the codec core loses power. They are volatile, so `regcache_sync()` skips them, and only component probe writes them. With 0x0e every capture sample is zero. I compared the hardware registers (regmap debugfs with `cache_bypass`, while a stream held the clocks) between a working boot and the broken state: these two were the only TX macro registers that mattered. Writing 0x00 to them during a silent recording brought the audio back within half a second.

SuperKali had already found the same thing on QCS6490 and fixed it in Armbian, so the commit is now their patch, authored as them, with a paragraph on the SM7325 result: `ASoC: codecs: lpass-tx-macro: restore SWR mic clocks on runtime resume` ([Armbian 0707](https://github.com/armbian/build/blob/main/patch/kernel/archive/qcs6490-7.3/0707-ASoC-codecs-lpass-tx-macro-restore-SWR-mic-clocks-on.patch)). It writes the two controls in runtime resume after the cache sync and drops the probe-time write. For other SoCs, the only change is that the value probe used to write once is now written on each resume.

Measured on spacewar, `qcom_stats` across `rtcwake -m mem -s 60` in s2idle, USB unplugged:

| | old commit (votes held while bound) | new commit |
|---|---|---|
| `LPASS_HW_MACRO` / `DCODEC` enable count, audio idle | 1 / 1 | 0 / 0 |
| `adsp` sleep count, from boot to the end of the test | 0 | 6543 |
| ADSP asleep during the 62 s | 0 s | ≈59.5 s |
| `cxsd` / `aosd` / `ddr` counts | 0 / 0 / 0 | 0 / 0 / 0 |
| capture after resume | works | works (same level as before the sleep) |

So the ADSP now sleeps, both between uses and in s2idle. CX collapse, AOSS sleep and DDR low power don't happen on spacewar with either version, so something outside audio still blocks them there. I'll follow that up separately, as it isn't caused by this PR.

One question: I couldn't find cc9eed7f67ec (releasing the votes in system sleep) on `perpetua/v7.3` (tip 538e1ecdc). Is it on another branch?
