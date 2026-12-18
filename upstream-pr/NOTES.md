# Nothing Phone (1) pull request to denialwm/linux-perpetua: notes

Nothing has been pushed, forked or opened. Everything below is local.

- Worktree: `/tmp/claude-1000/s/187964041394/scratchpad/pr-prep/tree` (a worktree of
  `/home/arun/Projects/np1-denial/linux-perpetua`, so its branches also exist in the main clone)
- Base: `origin/perpetua/v7.3` = `3f760a0959937f11f4a8e52587633eee51fa2f71` (2026-12-17)
- `spacewar-upstream` (21 commits, `33f29d931`): the device PR, tested features only
- `spacewar-haptics-glyph` (`spacewar-upstream` + 5, `57bbcc294`): held back until tested on the phone
- `spacewar-rebased`: the original 19 commits rebased unchanged onto the new base (clean, no
  conflicts), kept for comparison. `git diff spacewar-rebased spacewar-haptics-glyph` shows only the
  new bindings, MAINTAINERS and `dt-schema.known`
- `scripts/restack.sh` rebuilds both branches from `spacewar-rebased`; `new/` holds the three
  binding files it adds
- PR text: `PR.md`. Check logs: `checkpatch.txt`, `check-upstream.log`, `check-haptics.log`
- The scratchpad can be cleared. Before that, copy `PR.md` and `NOTES.md` somewhere durable and run
  `git worktree prune` in the main clone. The branches stay.

## The guide and how the series meets it

The repo's guide is `.github/CONTRIBUTING.md` (linked from `.github/README.md`). It also points to
`devices/README` and `.claude/skills/add-device/SKILL.md`. The top-level `README` is the kernel's;
it points AI tools to `Documentation/process/coding-assistants.rst`.

| Requirement | Status |
| --- | --- |
| PR against the current release branch `perpetua/v<version>` | `perpetua/v7.3`, rebased onto its tip |
| Layout: `devices/<codename>/{device,kernel.config}`; board DTS at `<soc>-<maker>-<codename>.dts`; root compatible in the bindings | Yes. The DTS and `nothing,spacewar` were already in mainline |
| Order: backports, SoC dtsi, bindings then drivers (each with binding and Kconfig), board DTS then one commit per feature, config fragments (`arm64: configs: <soc>:`, `devices: <codename>:`) | Restacked into that order. The first commit used to mix DTS, SoC fragment and `devices/`; the touchscreen, speaker, camera and fingerprint commits mixed driver, DTS and config. All split now |
| Subject conventions per subsystem | The `spacewar: ...` subjects became `arm64: dts: qcom: sm7325-nothing-spacewar: ...` |
| Signed-off-by not needed | None added. The kernel's coding-assistants.rst also says AI must not add one |
| `scripts/checkpatch.pl` passes on each commit | 0 errors. Remaining warnings below |
| No vendor stacks, out-of-tree modules, `of_machine_is_compatible()`, textually included code, module parameters that enable hardware | `devices/check` passes all four code checks. The panel's `-fp.h` header is the tree's own form (ams643ag01, nt37706, s6e3fc3 use it) and the check accepts it |
| Every compatible has a binding (devices/check with dt-schema) | Added `focaltech,ft3680`, `awinic,aw21018` and `goodix,g3s` bindings and `nothing,spacewar-sndcard` in `qcom,sm8250.yaml`. The only finding left is the tree-wide `chosen: 'fdt-handoff'` one, listed in `devices/spacewar/dt-schema.known` as ai2202, hawao and lemonade do |
| Handoff: describe the stock tree with words that name the device, not only the SoC | **Not met.** `devices/check` fails: `stock-compatible = "qcom,yupik"` only. Needs `stock-model` or `stock-bootargs` from the real stock tree (see below) |
| `devices/handoff/test`: 0 with our stock tree, 2 for every pairing with other devices; attach the stock tree | **Not done**: needs the stock `/sys/firmware/fdt` and the kernel range from `/proc/iomem` |
| PR text: device, SoC, stock firmware version | In PR.md |
| PR text: `devices/config` output, build of `Image modules dtbs` (no new warnings), `devices/check ... BASE` | `devices/config`: no output, exit 0. `devices/check`: everything passes except the handoff naming. **A clean full build on the final topic is still needed** (I did not run one while your build was running): the single dtb and all qcom dtbs built cleanly with `W=1`, and the 8 added or changed driver objects compiled with `W=1` without warnings |
| PR text: feature list (display, touch, storage, USB, Wi-Fi, BT, audio, charging, battery, sensors, thermal, suspend, extras) and whether it charges | In PR.md, from the wiki only. Bluetooth and thermal are "not tested": the wiki has nothing on them |
| PR text: AI model and version, which parts were not tested on the device | In PR.md |
| Kernel only; userspace as separate PRs later | Yes |
| Shared changes: rebuild and `devices/check` the other devices it affects | **Not done** (needs full builds). Affected: lpass-tx-macro, fsa4480, qcomtee, sm8250 machine driver, visionox-rm692e5 |

Remaining checkpatch warnings (`--no-signoff`):
- FT3680 driver: 2 × `msleep < 20ms`. Left on purpose: they are the boot-ROM entry timing that
  works on the phone. `fsleep()` would sleep shorter and could break ROM entry. Change only with a
  test boot.
- Board DTS, fdt-handoff commit: the `bootargs` line is 123 columns. `pong` has the same line.
- "MAINTAINERS need updating?" for `panel-visionox-rm692e5-fp.h` and the `goodix,g3s` binding. No
  other `-fp.h` header or tee-fp binding has an entry. Added MAINTAINERS entries (no M: line, in
  the style of the OnePlus 9 entries) for the FT3680 driver, the AW21018 driver and
  "NOTHING PHONE (1) PLATFORM SUPPORT" (DTS, `sm7325.config`, `devices/spacewar/`).
- AW21018 commits: "awinic,aw21018 appears un-documented" appears only when checkpatch runs with
  `spacewar-upstream` checked out. The binding is in the commit before it.
- spdxcheck could not run (`python3-gitpython`/`ply` are not installed). All new files have SPDX
  lines.

## Commit inventory (original `spacewar` commits)

| # | Original | What it does | Verdict |
| --- | --- | --- | --- |
| 1 | fdb6e60a7 devices: add Nothing Phone (1) | fdt-handoff + bootargs, `sm7325.config`, `devices/spacewar` | Upstream, split into DTS / SoC fragment / devices. **Needs** a device-naming `stock-model`/`stock-bootargs` |
| 2 | 4ce713a83 dts: USB default peripheral | role-switch default so rescue USB works before pmic_glink | Upstream |
| 3 | b245b33b9 configs: refgen built in | DSI refgen regulator | Upstream, folded into the SoC fragment commit (same author, same file) |
| 4 | 8c0038f22 rm692e5 DSC Table E-5 | Fixes display stripes | Upstream (tested, boots 3–5) |
| 5 | ffdb371a2 dts: DSPs from modem partition | `.mdt` firmware paths under `dsp/`, as pong does | Upstream. Depends on Phonewave's stock-firmware layout, which is the project convention |
| 6 | b63cf089e FT3680 driver + DTS + config | New flashless touch driver | Upstream, split into binding (new), driver, DTS, config |
| 7 | 6e3bca20e speakers | DTS + sm8250 compatible + config | Upstream, split into binding (new), ASoC, DTS, config |
| 8 | 90288b51a lpass-tx-macro votes (D.R.racer) | Mic capture otherwise all zeros | Upstream, author kept. From an **unmerged** sc7280-mainline PR; a shared change for every LPASS TX macro user. Reviewers may want it tested elsewhere |
| 9, 10 | dba45fea3, a12e54d37 microphones | DTS only | Upstream (tested) |
| 11 | 058b260e2 cameras | DTS + config | Upstream, split |
| 12 | 0717cd75b fsa4480 retry | USB-C comes up at boot | Upstream (tested). Shared driver; the retry loop is a workaround for a missed first read, not a root cause |
| 13 | fb91906db fingerprint control | DTS + tee-fp config | Upstream. Added the missing `goodix,g3s` binding before it |
| 14 | ed1f665a7 qcomtee below 4 GiB | Kconfig option + allocator | Upstream with a caution: a Kconfig switch in a shared TEE driver. Maintainers may prefer it per-application or always on. Tested on the phone (fingerprint works) |
| 15 | 0b0237149 QSEECOM bridge | config only | Upstream, folded into the devices commit |
| 16 | 61bcc6335 rm692e5 fp illumination | `/dev/fp_illumination` | Upstream (tested: panel readback and an enrolled finger unlocks). Same `-fp.h` pattern as three other panels |
| 17 | 529dd69fa spmi-haptics FF_RUMBLE + voltage cap | Shared haptics driver | **Hold back**: not tested on hardware. The FIFO cap (2 × vmax) also changes behaviour on other boards with this driver (aston, infiniti, pudding, rtwo, vili build it) |
| 18 | ec43c806f leds-aw21018 | Glyph LED driver from notrealOS | **Hold back**: not tested. Origin out of tree (notrealOS, file GPL-2.0-only, repo has no licence file). Authorship question below. A binding was added |
| 19 | 9bc5cf11a dts haptics + Glyph | DTS + config | **Hold back** with 17–18 |

Test-only items: none of the 19 commits are test-only. The test-only pieces (iris encoder test
switches, `STOCK_ENV`/`G3S_DETECT` probe edits) live outside the kernel series. Bring-up
leftovers that stay because `pong` carries the same: `loglevel=7` in bootargs and the
Terminus 16x32 console font in `kernel.config`.

## What still has to happen before opening the PR

1. **Handoff identity** (blocking: `devices/check` fails). On the phone, read the bootloader's tree
   (`/sys/firmware/fdt`; with fdt-handoff it should be the tree the ABL passed, check its `model`).
   Or reconstruct it as SKILL.md step 0.4 says. Then add to `fdt-handoff` in the fdt-handoff DTS
   commit a `stock-model` (likely one of "Qualcomm Technologies, Inc. Yupik QRD" or
   "... Yupik QRD + PM7250B", the `0x1db`/QRD overlays in stock `dtbo`; not verified) and/or a
   `stock-bootargs` word the ABL writes that names this phone. A QRD model string is not unique to
   the phone (pong uses QRD strings too); a Nothing-specific bootargs word is better if there is one.
2. Run `devices/handoff/test` with the built dtb, the stock tree and the kernel range from
   `/proc/iomem` (0), and against the other devices' stock trees you can get from their PRs (2).
   Attach the stock tree with `androidboot.serialno` and any other per-unit values zeroed at equal
   length.
3. Fill the binding maintainers: the three new YAML files say `Arun Khanchandani <TODO-email>`
   (dt-schema requires an address). I did not put your address into new text.
4. Full build of `Image modules dtbs` on `spacewar-upstream` and the final `devices/check`. Then
   build and check the other qcom devices with the series (shared changes).
5. One confirmation boot of `spacewar-upstream` on the phone (display, touch, audio, Wi-Fi,
   cameras, fingerprint). The features were tested on the same patches over the older base
   `03e189ba5`.
6. Fill the TODOs in PR.md.

## Open questions for you

1. **Identity for the trailers.** CONTRIBUTING says Signed-off-by is not needed; coding-assistants.rst
   says AI must not add it. Add your own `Signed-off-by` anyway? The commits are authored by you
   (lpass-tx-macro by D.R.racer).
2. **AI trailer.** I replaced `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` with
   `Assisted-by: Claude:claude-opus-5-5`, the tag `Documentation/process/coding-assistants.rst`
   asks for, which checkpatch accepts (the Co-Authored-By spelling raised two warnings per
   commit). Keep it that way?
3. **Haptics and Glyph**: leave them out of the device PR (my recommendation: they are untested),
   and send `spacewar-haptics-glyph` as a follow-up after a test boot?
4. **AW21018 authorship**: the driver comes from notrealOS. Make notrealOS the commit author (needs a
   name and address they agree to), or keep you as author with the credit line in the file and the
   commit message? Their repo has no licence file; the file itself says GPL-2.0-only.
5. **lpass-tx-macro**: send D.R.racer's unmerged patch as is (author kept, link in the message), or
   wait for it to be merged in sc7280-mainline or posted to the lists?
6. **One PR or several**: the guide wants the device as one PR and the maintainers place the commits
   into their topics. I suggest one PR for `spacewar-upstream`, then a follow-up for haptics and
   Glyph (as infiniti did for its later features). The shared fixes (fsa4480, lpass-tx-macro,
   qcomtee) could also go as separate small PRs first if you prefer.
7. **Fork name**: there is no fork yet. `gh repo fork` would create `arunk140/linux-perpetua`.
8. **Binding maintainer address** for the three new bindings (see above).

## Commands to push and open the PR after approval (not run)

```sh
cd /home/arun/Projects/np1-denial/linux-perpetua          # the branches live here too
git fetch origin                                            # check the base did not move
git log --oneline origin/perpetua/v7.3 -1                   # 3f760a095? If not: rebase and recheck
gh repo fork denialwm/linux-perpetua --clone=false --remote=false
git remote add fork https://github.com/arunk140/linux-perpetua.git
git push fork spacewar-upstream
gh pr create --repo denialwm/linux-perpetua --base perpetua/v7.3 \
    --head arunk140:spacewar-upstream \
    --title "devices: spacewar: Add the Nothing Phone (1) (SM7325)" \
    --body-file /path/to/PR.md                              # with the TODOs filled
```

Later, after testing haptics and Glyph on the phone: rebase `spacewar-haptics-glyph` on whatever
the maintainers merged, push it, and open a second PR with its own short test section.
