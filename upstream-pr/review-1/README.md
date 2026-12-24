# Review 1 on PR #186: v2, prepared locally

Review: synthia-si, 2026-12-19, CHANGES_REQUESTED on head 671632352.

**Status: local only. Nothing is pushed to the fork or the PR.** Both changes compile with
`W=1`, have no checkpatch issues except the Signed-off-by the repo doesn't need, and pass
`devices/check spacewar OBJDIR 3f760a095`. Neither has run on the phone yet.

- Branch: `spacewar-pr-v2` in `linux-perpetua/`, based on `spacewar-pr` (671632352).
  Head 10f47a1e1. 24 of 26 commits are unchanged (`range-diff.txt`).
- Changed commits (patches in this folder):
  - `ae954f063 ASoC: codecs: lpass-tx-macro: keep the core votes on SC7280 while bound`
  - `77b494d76 Input: qcom-spmi-haptics - cap the FIFO drive voltage`
- `../PR.md` is updated for v2 (microphone row, haptics row, commit list, shared changes).

## What changed

**lpass-tx-macro.** This is the reviewer's second option. The preferred fix needs the phone.
- Adds a new flag, `LPASS_MACRO_FLAG_KEEP_CORE_VOTES`, in `lpass-macro-common.h`. Only the new
  `lpass_ver_9_sc7280` match data sets it, for `qcom,sc7280-lpass-tx-macro`. SM8250 and SC8280XP
  keep `lpass_ver_9`. Spacewar is the only perpetua device on SC7280.
- With the flag, probe takes the macro and dcodec votes and remove releases them, as v1 did.
- The new system-sleep ops release the votes after `pm_runtime_force_suspend()` and take them
  back before `pm_runtime_force_resume()`. Holding them through sleep is the reviewer's main
  worry (no LPASS island or CX collapse). Without the flag, the ops behave as before.

**qcom-spmi-haptics.** The `FF_RUMBLE` case and capability are removed; only the FIFO voltage
cap is left. ff-core already sets `FF_RUMBLE` for `FF_PERIODIC` drivers and converts a rumble to
a sine of `strong/3 + weak/6` (checked in `drivers/input/ff-core.c`).

## To do on the phone before pushing

1. Boot an image of `spacewar-pr-v2`.
2. Haptics: `hapticd` still vibrates at its three strengths, and DroidLoom apps still vibrate.
3. Microphones: record after the TX macro has been idle (more than 100 ms autosuspend; wait a few
   seconds, then record again). Capture must not be all zeros.
4. Sleep: read `/sys/kernel/debug/qcom_stats/` (cxsd/aosd counts), run
   `echo s2idle > /sys/power/mem_sleep; rtcwake -m mem -s 30`, then read the counters again.
   The CX collapse count must go up. Run the same check on v1 (`boot-pr1.img`) for comparison.
5. **Risk:** after resume, check that recording still gives real audio. The votes are dropped in
   sleep, so the codec core may lose the same state as in the original bug. If capture is zeros
   after resume, either keep the votes through sleep and say so in the commit (with the
   measurement), or do the preferred fix.
6. A lead for the preferred fix: probe writes `CDC_TX_CLK_RST_CTRL_SWR_CONTROL` (SWR reset, then
   clock enable). `regcache_sync()` skips registers that are at their default value, and these
   writes may also need the core to be up in order. Compare the TX macro registers before and
   after a runtime suspend while a stream holds the clocks (read only
   `/sys/kernel/debug/regmap/3220000.codec-tx_macro`; see the warning in `wiki/audio.md`).

## Draft reply to the review (post after the phone tests; fill in the numbers)

> Thanks for the careful review.
>
> **qcom-spmi-haptics:** you're right, ff-core already emulates the rumble through
> `FF_PERIODIC`, and the native case changed the strength of unequal rumbles. The `FF_RUMBLE`
> part is dropped; the commit now only caps the FIFO drive voltage. hapticd still plays its
> rumbles on spacewar: <tested / result>.
>
> **lpass-tx-macro:** for now I took your second option. A new `LPASS_MACRO_FLAG_KEEP_CORE_VOTES`
> is set only in new SC7280 match data, so SM8250, SC8280XP and the rest keep runtime PM as it
> is. The votes are also released in system sleep and taken back on resume. On spacewar, s2idle
> <reaches / does not reach> CX collapse: `qcom_stats` <counter> went from <a> to <b> across
> `rtcwake -m mem -s 30`. Capture after resume: <result>. I'll keep looking for the register
> state that `regcache_sync()` misses, and switch to restoring it in runtime resume if I find it.
>
> One question: I couldn't find cc9eed7f67ec (releasing the votes in system sleep) on
> `perpetua/v7.3` (tip 538e1ecdc). Is it on another branch, or still to be pushed?

## Publishing v2 (when tested)

Push the branch to https://github.com/arunk140/linux-perpetua as `spacewar` (the PR's head) with
`git push --force-with-lease <fork> spacewar-pr-v2:spacewar`, then post
the reply.

## Phone tests, 2026-12-24

Images: v1 `boot-pr1.img` (3e402c56…), v2 `boot-pr2.img` (798d7efb…), both in `vault/spacewar/`.
v2 is on boot_b now. Scripts in this folder: `sleeptest.sh` (root; delayed s2idle + qcom_stats),
`mictest.sh` and `tonetest.sh` (as the desktop user), `rumble.py` (FF_RUMBLE strong/weak/equal).

| Test | v1 | v2 |
|---|---|---|
| Rumble, equal / strong-only / weak-only | plays | plays via ff-core (FF_RUMBLE still advertised), felt by the user |
| Mic after idle (quiet room) | ~94% nonzero, −67…−70 dBFS | ~93% nonzero, −70 dBFS |
| 1 kHz tone on speaker, mic level | −51.6 dBFS | −51.5 dBFS |
| s2idle 62 s, cable out: `adsp` count | 0 → 0 | 0 → 1651, ≈59 s of 62 s asleep |
| `cxsd` / `aosd` / `ddr` / `adsp_island` | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Mic after resume | (not tested on v1) | **all zeros**, tone too: the bug is back |

- The clock trace shows v2 drops `LPASS_HW_DCODEC`/`LPASS_HW_MACRO` at suspend and takes them back on
  resume. At runtime only the TX macro's vote holds them (`clk_enable_count` 1; RX/VA are runtime-suspended).
- CX collapse, AOSS sleep and DDR low power never happen on either version, so something outside audio
  also blocks them. Releasing the votes does let the ADSP sleep.
- USB connected stops s2idle from sleeping properly (`dwc3 … HS-PHY not in L2`), so test with the cable out.
  dmesg timestamps freeze during s2idle; use wall-clock time.
- Conclusion: releasing the votes in system sleep breaks capture after resume. v2 as written can't go up.

## Root cause and v3 (2026-12-24)
- The cause is the SWR AMIC0/1 clock controls (TX macro 0x0d0/0x0d4). They reset to 0x0e when the core
  loses power, and `regcache_sync()` skips them because they are volatile. Details in `wiki/audio.md`.
- v3 replaces the votes commit with SuperKali's Armbian patch (authored as them, with their
  Signed-off-by), plus a paragraph and a `Link:` for our SM7325 confirmation:
  `918f89bd2 ASoC: codecs: lpass-tx-macro: restore SWR mic clocks on runtime resume`. No new flag and no
  changes to `lpass-macro-common.h`. The haptics commit stays the FIFO cap only (`f588afa75`).
- Branch `spacewar-pr-v2` now holds v3 (26 commits; range-diff against v1: the same 2 replaced).
  The v2 votes version is kept as `spacewar-pr-v2-votes`.
- checkpatch: 0 errors. 3 "unknown commit id" warnings for SuperKali's mainline `Fixes:`/references,
  expected because perpetua's history is squashed.
- Image `vault/spacewar/boot-pr3.img` (aed126e3…), on boot_b. Phone tests below.
- **Flashing lesson:** block device names change between boots (boot_b was sdd35, then sde35). Always
  resolve `/dev/disk/by-partlabel/boot_b` and check `lsblk -no PARTLABEL` before dd. The guard caught it once.

## v3 phone tests (2026-12-24, `boot-pr3.img` aed126e3…, kernel #2; module hash matches the build)

| Test | v1 | v3 |
|---|---|---|
| Rumble, equal / strong-only / weak-only | plays | plays (ff-core emulation) |
| `LPASS_HW_MACRO`/`DCODEC` enable count, audio idle | 1 / 1 | 0 / 0 |
| Mic after idle | real audio | real audio |
| s2idle with the cable in, then record | (v2: zeros) | real audio, AMIC0/1_CTL read 0x00 |
| s2idle 62 s, cable out: ADSP asleep | 0 s (count 0) | ≈59.5 s (count 4904 → 6543) |
| `cxsd` / `aosd` / `ddr` | 0 / 0 / 0 | 0 / 0 / 0 (not audio; open) |
| Mic after the 62 s sleep | – | real audio, tone −51.6 dBFS (v1 −51.6) |

- The ADSP also sleeps while the phone is awake now (count 3686 within 80 s of boot); on v1 it never did.
- `W=1` build of both drivers: no warnings. `devices/check spacewar OBJDIR 3f760a095`: passes.
- Reply for the PR: `reply.md`. PR text `../PR.md` updated for v3.
- **To publish (needs the user's go-ahead):** push `spacewar-pr-v2` (17fc8c7ba) to the fork's `spacewar`
  branch with `--force-with-lease`, then post `reply.md` on PR #186.
