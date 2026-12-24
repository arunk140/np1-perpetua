On the Nothing Phone (1), `systemd-backlight@backlight:ae94000.dsi.0` fails on every boot since mobile.config dropped the framebuffer console (e8292b4cbc24):

```
systemd-backlight[877]: ae94000.dsi.0: Failed to write system 'brightness' attribute: Invalid argument
systemd[1]: systemd-backlight@backlight:ae94000.dsi.0.service: Failed with result 'start-limit-hit'.
```

**Cause.** Nothing turns the panel on before userspace does now. systemd-backlight restores the saved level about 8 s into boot, while the panel is still unprepared, and rm692e5's `update_status` sends the brightness DCS over a link that is down. Reading `actual_brightness` at that point fails the same way.

**Commit:** `drm/panel: visionox-rm692e5: don't use the link while the panel is off`. While the panel isn't prepared, `update_status` keeps the level and sends nothing, and `get_brightness` reports the stored level. `drm_panel_enable()` calls `backlight_enable()` once the panel is on, which sends it. This is what ams643ag01 and nt37706 do.

**Tested** on the Nothing Phone (1) (spacewar), together with #186, which is the only user of this panel. There the change applies to #186's versions of the two functions: the guard goes first in each.
- boot: the unit now finishes at 8.37 s, with no failed units; the restored level (1638) is on the panel
- screen on: 300, 4095 and 1638 written, and each read back from the panel by `actual_brightness`
- screen off (power button): writing 800 succeeds, and `actual_brightness` reports 800 without touching the link. After the screen came back on, the panel read 800.

Right after that wake, a write of 1638 still read back 800 for a moment, and then 1638. That is probably the lock screen lighting the fingerprint sensor: #186 holds back brightness changes while it is lit. I haven't confirmed that, and it doesn't come from this commit.

**Merge order:** this applies to `perpetua/v7.3` alone and conflicts with #186 in these two functions. Whichever goes in second, I'll rebase it.

**Not tested:** other devices. No other device in the tree uses this panel.

**Checks:** based on a3529d72955e. checkpatch has no findings; the panel driver builds without `W=1` warnings on this base. With #186: `devices/config spacewar` prints nothing, `Image modules` builds without warnings, and `devices/check spacewar` passes.

AI model used: Claude Opus 5.5 (Claude Code).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
