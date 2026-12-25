# Linux Perpetua (Denial's kernel)

Mainline Linux plus device trees, drivers and fixes for a small set of phones. Each release has its own branch: current is **`perpetua/v7.3`**.

## Layout
- `devices/<codename>/device`: shell variables `name`, `vendor`, `soc`, `boot`
- `devices/<codename>/kernel.config`: sets `CONFIG_BUILTIN_DTB_NAME` and the device's own drivers
- Config merge order: `defconfig` → `mobile.config` → `<vendor>.config` → `<soc>.config` → device `kernel.config`
- **The device tree is built into the kernel.** `ARM64_FDT_HANDOFF` swaps in the built-in tree and carries over the memory map and other details from the bootloader's tree. The DTS needs a `/chosen/fdt-handoff` node.

## Build
```sh
git clone -b perpetua/v7.3 https://github.com/denialwm/linux-perpetua.git
cd linux-perpetua
ARCH=arm64 LLVM=1 devices/config <codename> ../build-<codename>
make ARCH=arm64 LLVM=1 O=../build-<codename> Image modules
```

## Boot chains (`devices/boot/`)
- `android-gki`: covers Android 12 launch devices with a **v3 boot image and ramdisks in vendor_boot**, which get only the kernel in `boot`. That is probably the Phone (1)'s case. Check against its stock boot.img.
- Perpetua provides no ramdisk and no rootfs. `devices/arch-linux-arm.md` describes Arch Linux ARM on an existing partition (usually `userdata`).

## Flash safety rules
- Keep the stock `boot.img`. Flash one partition at a time.
- Never change the active slot. Never write vbmeta, dtbo, vendor_boot or firmware partitions.

## Adding a device (`.claude/skills/add-device/SKILL.md`)
1. **Import** only what the tree is missing. 2. **Boot it as is.** 3. **Fix** only what that boot proves broken, one fix at a time.
- Upstream first (cherry-pick, then posted patches, then the vendor kernel rewritten).
- **No out-of-tree modules** and no board checks in drivers. `devices/check` enforces this.
- Keep the device record (serials, backups) outside the tree.

## Reference: Nothing Phone (2), `devices/pong`
```
name='Nothing Phone (2)'  vendor=qcom  soc=sm8475  boot=android-gki
```
Its kernel.config: built-in DTB name, overlayfs, SPI touch, speaker amps (m), haptics (m), panel built in (`=y`), big console font for bring-up.

## Our spacewar work
Branch `spacewar` in `linux-perpetua/`, exported as patches to [`patches/`](../patches):
- `devices/spacewar/{device,kernel.config}`: vendor=qcom, soc=sm7325, boot=android-gki. The panel driver is visionox rm692e5, built in.
- `arch/arm64/configs/sm7325.config`: SC7280-family clocks, pinctrl, UFS, USB PHY and watchdog, built in.
- DTS: `/chosen` gets bootargs plus `fdt-handoff { stock-compatible = "qcom,yupik"; keep-initrd; keep-bootargs = "androidboot.slot_suffix="; }`.
- **Touchscreen is missing from mainline DTS.** It's a FocalTech FT3680 on spi13, and the DTS has only a comment. Not needed for the first boot.
- The firmware paths the DTS expects are `qcom/sm7325/nothing/spacewar/{a660_zap,ipa_fws,adsp,cdsp,modem,wpss,vpu20_1v}.mbn`.

## Upstream pull request (2026-12-18)
- https://github.com/denialwm/linux-perpetua/pull/186, base `perpetua/v7.3` 3f760a095, head 671632352
  (fork `arunk140/linux-perpetua`, branch `spacewar`). 26 commits, haptics and Glyph included.
- Branch built by `upstream-pr/scripts/finalize.py` from the subagent's restack (`restack.sh`).
- Confirmation boot of exactly this code: `boot-pr1.img` (on boot_b now).
- Still to do by hand: attach `vault/spacewar/spacewar-stock-reconstructed.dtb` (SHA-256 dc845d59…)
  in a PR comment, as the guide asks.

## Review 1 (2026-12-19, synthia-si, CHANGES_REQUESTED on 671632352)
Device tree, rm692e5 decoder, fingerprint illumination and the FIFO drive cap are fine. Two commits to redo:
- **lpass-tx-macro (keep macro/dcodec votes while bound):** holds the HLOS `LPASS_HW_MACRO`/`DCODEC`
  votes on every SoC, also through system sleep, which blocks LPASS island / CX collapse in s2idle.
  Preferred fix: find the codec-core state that `regcache_sync()` doesn't restore and restore it in
  runtime resume. Fallback: keep the votes only for SM7325 via a match-data flag (like
  `LPASS_MACRO_FLAG_RESET_SWR`), with a comment on what was measured. Either way, show s2idle still
  reaches CX collapse (`/sys/kernel/debug/qcom_stats/` before/after). The commit the reviewer cites
  (cc9eed7f67ec, "release the votes in system sleep") is not in `perpetua/v7.3` as of 538e1ecdc.
- **qcom-spmi-haptics FF_RUMBLE:** not needed. ff-core sets `FF_RUMBLE` for any `FF_PERIODIC` driver
  (`input_ff_create`) and turns a rumble into a sine of `strong/3 + weak/6` (`compat_effect`).
  Checked in our tree: correct. Our native case made strong-only rumbles 1.5x and weak-only 3x
  stronger. Drop it; keep the FIFO voltage cap as its own commit. (Our earlier wiki note that the
  driver "only took constant/periodic effects" was wrong.)
- **v2 prepared locally (2026-12-19), not pushed, not tested on the phone** (we were remote). **Plan: test on the phone first, then update the PR** (checklist in [plan.md](plan.md)): branch
  `spacewar-pr-v2` (head 10f47a1e1). The TX macro now uses an SC7280-only `LPASS_MACRO_FLAG_KEEP_CORE_VOTES`
  and releases the votes in system sleep. The haptics commit is now only the FIFO cap. Notes, patches, phone
  test plan and a draft reply are in `upstream-pr/review-1/`; `upstream-pr/PR.md` is updated.
- **2026-12-24, v3:** the cause is the SWR AMIC0/1 clock controls (volatile, reset to 0x0e, never restored).
  The TX macro commit is now SuperKali's Armbian fix (write them in runtime resume), which is the reviewer's
  preferred option. Branch `spacewar-pr-v2`, notes in `upstream-pr/review-1/README.md`, cause in `audio.md`.
  The reviewer's cited cc9eed7f67ec is still not on `perpetua/v7.3`.
- **2026-12-24, published:** rebased onto `perpetua/v7.3` a3529d72955e (upstream had pulled in full mainline
  history, 1.49M commits; tree +2289 files). Fork's `perpetua/v7.3` synced with `gh repo sync`, then
  `spacewar-pr-v3-rebased` force-pushed (lease on 671632352) to `arunk140/linux-perpetua` `spacewar`:
  **PR head a4cb25240e8d**, 26 commits. Reply posted:
  https://github.com/denialwm/linux-perpetua/pull/186#issuecomment-8025602977 (text in `upstream-pr/review-1/reply.md`).
- Rebase change: dropped `CONFIG_FONTS`/`FONT_TER16x32`/`FONT_8x16` from `devices/spacewar/kernel.config`.
  Upstream e8292b4cbc24 removed the framebuffer console from mobile.config (`devices/README`: phones boot
  without text), so `devices/config` rejected them. Image `vault/spacewar/boot-pr4.img` (64f9dbd0…), 7.3.10+, on boot_b.
- New on that base: `systemd-backlight@backlight:ae94000.dsi.0` fails at boot (EINVAL): the panel is still
  off at ~8 s without fbcon, and rm692e5 `update_status` sends DCS anyway. Not from our PR; follow-up fix planned.
- PR description replaced with the v3 `upstream-pr/PR.md` (same day): review-1 summary at the top, new base/topic, devices/check with dt-schema at the new base (dt-validate is in the old pr-prep scratchpad venv), smoke checks on boot-pr4 (handoff, model, panel, touch, Wi-Fi, 17 video nodes, USB-C partner, charging, 16 Glyph zones, fprintd, steinerctl sensors), backlight note. GitHub reports MERGEABLE.
- **2026-12-24: np1-perpetua made public** (https://github.com/arunk140/np1-perpetua). History audited first: no
  passwords, keys, tokens, IMEIs or MACs; visible are the git email (already public via the PR), the time zone,
  the username and the fastboot serial in `my-phone.md`. The #186 description now links to the wiki.

## rm692e5 backlight fix: PR #293 (2026-12-24)
- https://github.com/denialwm/linux-perpetua/pull/293, branch `rm692e5-backlight-off` on the fork,
  one commit 7cd3c8301380 on `perpetua/v7.3` a3529d72955e. Text and patch: `upstream-pr/rm692e5-backlight/`.
- Fix: while `!ctx->panel.prepared`, `update_status` stores the level and sends nothing (`drm_panel_enable()`
  → `backlight_enable()` sends it later), and `get_brightness` returns `bl->props.brightness`. Same as
  ams643ag01/nt37706.
- Tested with #186 (local branch `test-bl`, image `vault/spacewar/boot-bl1.img` 0ed32440…, **on boot_b now**):
  systemd-backlight finishes at 8.37 s, no failed units; levels read back while on; 800 written while the screen
  was off (power button) came back on the panel (`bloff.sh`). Right after wake, a write read back the old level
  for a moment: probably the fingerprint illumination holding brightness changes, not confirmed.
- Conflicts with #186 in the two backlight functions; whichever merges second gets rebased.

## v4 topic (2026-12-24): call audio, rebased onto 3fda974c9675
- Branch `spacewar-pr-v4` = v3 topic + 022e91 kodiak voice services, spacewar voice link, tfa987x output
  switch, tfa987x total gain; rebased onto `perpetua/v7.3` 3fda974c9675 (10 new commits: ICE voltage
  scaling, UFS scaling ICE, GDSC wakeup domains out of CX, sm8450/8550/8750 dts). No conflicts.
- `devices/config` and `devices/check` exit 0 (same skips as v3), build without warnings, checkpatch: one
  106-column line in kodiak.dtsi (the `qcom,protection-domain` pair, same as the q6apm/q6asm nodes above it).
- Image `vault/spacewar/boot-v4.img` (48732cb3…), on boot_b; boot_b before it saved on the phone as
  `/var/tmp/boot_b-before-v4.img` (= boot-voice4). Booted: ICE v3.2.0 probes (no OPP table, so no
  scaling), UFS root fine, no failed units except systemd-backlight (fixed by #293, not in this topic).
- s2idle 40 s: suspends and resumes. CX/AOSS/DDR still 0, so the GDSC change is not the CX blocker. ADSP
  did not sleep this time (count unchanged; it slept 59/62 s before the SIM went in): to look at.
- Commit trailers fixed to the series' style (no Signed-off-by, `Assisted-by: Claude:claude-opus-5-5`, woodyst
  Link on the gain commit); same tree as the booted image. **Pushed to the fork as `spacewar` = 9b5a7c6a1068**
  (force over a4cb25240e8d). PR #186: 30 commits, mergeable; description from `upstream-pr/PR.md` (v3 kept as
  `PR-v3.md`), comment `upstream-pr/v4-comment.md` posted. User test call on this kernel: works.
- Shared-change check: tfa987x.c W=1 clean for aston, instantnoodle, ivan, lemonade, pong; their amps all have
  a sound-name-prefix (ivan has one amp). q6voice only in spacewar's config.
- Speaker loudness after the call work (user: "feels lower"): amp registers = stock defaults, both amps on, sink
  and Android media at max; bottom-mic tone −48.8 dBFS vs −52.0 after the morning upgrade. No measurable drop.

## Merged into perpetua/v7.4 (2026-12-25)
- synthia-si closed #186 and #293: both are in `perpetua/v7.4` (7.4.0, new default branch), authors kept
  (29 commits by us, notrealOS's AW21018 driver, SuperKali's tx-macro fix). They have no phone: we must
  build v7.4, test it, and send fixes as PRs against `perpetua/v7.4`. Images are released only for devices
  tested on a release; v7.3 stays available until then.
- Changes to our files during the merge: Wi-Fi `qcom,calibration-variant = "Nothing_Spacewar"` (mainline v7.4;
  our board-2.bin has no such variant, only `Qualcomm_rb3gen2mm`, so ath11k must fall back); sm7325.config
  gains RPMHPD, AOSS_QMP, QMP_COMBO built in (berlna); **lpass-tx-macro 8914203fdae1 (CJNG20u, berlna):
  codec 2.0 sets SWR_CTRL AMIC_EN and AMIC0/1 CLK_SEL = 6 on each SWR_MIC decimator.** We measured CLK_SEL
  0 = works, 7 = zeros; 6 is untested on spacewar. Test the mics first.
- Open (maintainers): `devices/check` FAIL "identity differs from berlna": spacewar's fdt-handoff matches
  `qcom,yupik` + model "Yupik QRD"/"Yupik SoC", berlna `qcom,yupik` + `androidboot.hab.product=berlna`. A
  berlna tree with one of our models would match both. They asked berlna's owner for the model (#270).
  Can't help from here: `/sys/firmware/fdt` is our own built-in tree after the handoff.
- Build: `spacewar-v7.4-test` = fc1abf9d8fab; config/build clean (7 warnings, all lavender dts);
  devices/check: only the berlna identity FAIL. Image `vault/spacewar/boot-v74a.img` (346be651…), **on boot_b** (boot-v4 before it, saved on the phone as
  `/var/tmp/boot_b-before-v74a.img`).
- **v7.4 on the phone (2026-12-26):** 7.4.0+ boots, no failed units (systemd-backlight fixed by #293), Wi-Fi
  connected (ath11k falls back from the missing `Nothing_Spacewar` variant), panel, 16 Glyph zones, DroidLoom
  "Android is ready", both ICEs probe. Mics with the new AMIC_EN/CLK_SEL 6 code: bottom −48.1, top −41.8 dBFS
  (v4: −48.8/−41.9), and after a 47 s s2idle −43.9/−42.0: **work**. The ADSP now sleeps in s2idle (~43 of 47 s);
  CX/AOSS/DDR still 0. "Kernel image misaligned at boot" is printed on v4 too (not new).
- Calls and data not tested on 7.4: no SIM in the phone (dmail: both slots empty, as expected).
