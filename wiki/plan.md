# Rough plan (draft)

1. Add `devices/spacewar/` to Perpetua: `device` (vendor=qcom, soc=sm7325, boot=android-gki?) and `kernel.config` (DTB `qcom/sm7325-nothing-spacewar`, panel driver built in, touch driver, and so on). Add `arch/arm64/configs/sm7325.config`.
2. Add a `/chosen/fdt-handoff` node to the spacewar DTS. Compare with pong's DTS.
3. Pull the stock `boot.img` / `vendor_boot.img` from the phone and check the header version.
4. Build the kernel and **`fastboot boot`** it (RAM only) to get a USB-SSH rescue.
5. Arch Linux ARM on `userdata` (devices/arch-linux-arm.md), then install the `denial` ARM64 package.
6. Port the useful notrealOS fixes properly (in-tree drivers and DT changes upstream-style) for cameras, Glyph and audio. The UCM configs go in userspace.

## Later tasks
- [x] Copy `vault/spacewar/backup/` (and `stock/`) to the 15 TB drive (`/mnt/wwn-0x5000cca0f2cfc57e-part1`) once we're done building. It's exFAT, so use a tar archive to keep permissions, and check it against SHA256SUMS. Done 2026-12-18: `NP1Backup` (vault, logs, stock.tar), all checksums verified.
- [x] **PR #186 v2: test on the phone first, then update the PR** (tested 2026-12-24 as v3, rebased, pushed and replied the same day) (2026-12-24: v2 broke the mic after resume; root cause found (SWR AMIC clock controls), v3 uses SuperKali's Armbian fix; see `upstream-pr/review-1/README.md`) (decided 2026-12-19; we were remote).
  Branch `spacewar-pr-v2` (10f47a1e1) in `linux-perpetua/`, not pushed. Steps, from
  `upstream-pr/review-1/README.md`:
  1. Build and boot an image of `spacewar-pr-v2`.
  2. Haptics: hapticd's three strengths and DroidLoom apps still vibrate (rumble now goes through ff-core).
  3. Mics: record, wait a few seconds idle, record again. Must not be all zeros.
  4. Sleep: `/sys/kernel/debug/qcom_stats/` before and after `rtcwake -m mem -s 30` in s2idle.
     The CX collapse count must rise. Compare with v1 (`boot-pr1.img`).
  5. Record again after resume. If it's zeros, the votes must stay held through sleep (say so with
     the numbers) or we do the preferred fix (restore the lost codec state in runtime resume).
  6. Then: push `spacewar-pr-v2` to the fork as `spacewar`, fill in and post the draft reply.
     See [perpetua.md](perpetua.md#review-1-2026-12-19-synthia-si-changes_requested-on-671632352).
- [x] Call audio: q6voice + Voice Call UCM, earpiece/speaker, mic (2026-12-24, see modem.md). In PR #186 since v4 (2026-12-24).
- [ ] Glyph Light app (built on the phone 2026-12-24): pull into `device/spacewar/glyph/` and fix the slider overlap.
- [ ] Find what blocks CX collapse / AOSS sleep / DDR low power in s2idle (all 0 on every kernel so far; not audio).
- [x] rm692e5: no brightness DCS while the panel is off: PR #293 (2026-12-24).
- [x] Update the PR #186 description to v3 (done 2026-12-24 from `upstream-pr/PR.md`; GitHub: mergeable).
