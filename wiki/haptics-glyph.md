# Vibration and Glyph lights

## Vibration (PM7325B / PM8350B haptics)
- The motor is an LRA (linear resonant actuator) driven by the haptics block of
  the PM7325B power chip (`pm8350b_haptics`, SPMI SID 3, `0xf000`/`0xf100`).
- Linux Perpetua already has a driver, `qcom-spmi-haptics`, but it was not built
  and the device tree left the block disabled. Before this, `hapticd` logged
  nothing to drive and DroidLoom said "the host has no vibrator".
- Stock settings (Nothing's `dtbo.img`, yupik QRD overlays, all identical):
  `qcom,lra-period-us = 5880` (170 Hz), `qcom,Vrms_mv = 1270`, normal effects
  at `wf-vmax-mv = 3600`, global limit `vmax-mv = 9150`.
- We use `qcom,vmax-microvolt = 1800000`: the binding asks for √2 × V(RMS) =
  1.80 V. notrealOS uses 2.0 V, the Xiaomi vili 1.65 V with the same period.
- Driver changes (kernel patch 0017):
  - **FF_RUMBLE**: `hapticd`, feedbackd and SDL all play a rumble; the driver
    only took constant/periodic effects. A rumble now plays the stronger
    magnitude as a constant sine.
  - **Voltage cap**: raw FIFO waveforms (`FF_CUSTOM`) carried their own peak
    voltage, up to 10 V, chosen by any program that can open the device. Now
    capped at twice the rated peak (3.6 V, what the stock effects use).
- `hapticd` finds the motor by itself (`70-hapticd-builtin.rules` tags a
  force-feedback input not on USB/Bluetooth). Do not configure stored
  `effects` for it: this driver's `FF_CUSTOM` is raw samples, not a wavetable
  index (it rejects hapticd's one-value request anyway).

## Glyph lights (Awinic AW21018)
- I2C1 (`qupv3_se1`, same bus as the FSA4480), address `0x20`. Powered by
  GPIO 18 (stock: `output-high`). Chip ID register `0x70` reads `0x02`.
- Before the new boot image GPIO 18 was low, so the chip did not answer
  (`i2cget -y 1 0x20 0x70` → read failed). Expected.
- Mainline has no AW21018 driver (`leds-aw200xx` is a different family). We
  carry notrealOS's `leds-aw21018.c` (GPL-2.0-only, credited in the file) as
  kernel patch 0018. 12-bit brightness (0–4095), one LED device per channel.
- Device tree (patch 0019): channel names and per-channel scaling from notrealOS.
  LEDs appear as `/sys/class/leds/glyph:<zone>`:

| Channel | Name | | Channel | Name |
|---|---|---|---|---|
| 0 | diagonal | | 9 | bar-4 |
| 1–4 | ring-1 … ring-4 | | 10 | bar-7 |
| 6 | camera | | 11 | bar-5 |
| 7 | bar-1 (bottom, D1_1) | | 12 | bar-8 (top, D1_8) |
| 8 | bar-6 | | 13 | bar-3 |
| 14 | bar-2 | | 15 | dot |
| 16 | red (recording dot) | | 5, 17 | not used |

- Denial has no Glyph service yet. What the lights should do (notifications,
  charging, ringing) is the next decision.

## Status
- 2026-12-18: drivers and device tree written; `boot-fp6.img` written to
  boot_b (way back: `boot-fp5.img`). After the restart:
  - both modules load with no errors; `qcom-spmi-haptics` is `event4`, tagged
    `HAPTICD_ID=builtin`; `hapticctl list` shows `builtin evdev intensity=true`
  - DroidLoom now logs "host vibrator with strengths" (before: "the host has
    no vibrator")
  - GPIO 18 is high; all 16 `glyph:*` LEDs exist and take brightness writes
  - test: 300 ms buzzes at 0.3/0.6/1.0, then each zone at 600/4095 for 1.5 s
    in table order, then all at once for 3 s (repeated slower at 13:17).
    **User confirmed: all three buzzes felt, all zones lit as named and in
    order.** Vibration and Glyph work.

## Glyph in daily use: `glyphd` (2026-12-18)
Files in `device/spacewar/glyph/`; on the phone:

| File | Phone path |
|---|---|
| `glyphd` (Python, PyGObject) | `/usr/local/lib/spacewar/glyphd` |
| `glyphd.service` (user service, enabled for arun) | `/etc/systemd/user/glyphd.service` |
| `90-glyph.rules` (brightness writable by group `video`) | `/etc/udev/rules.d/90-glyph.rules` |
| `glyphctl` (`glyphctl torch [on\|off]`) | `/usr/local/bin/glyphctl` |
| `glyph-torch.desktop` ("Glyph Light" in the app list) | `/usr/local/share/applications/` |

Installed `python-gobject` with pacman (the `gi` folder already there belongs to at-spi2-core
and has no `gi.repository`).

What it does (levels out of 4095; the user asked for brighter than the 600 of the tests):
- **Notification**: rings + dot at 3000 for 0.8 s. Then, if the screen is off, the dot blinks
  (2000, 0.25 s every 3 s) until the screen is next on (`/sys/class/drm/card0-DSI-1/dpms`, polled
  every second). Skipped: replacements (`replaces_id` ≠ 0), `transient`, urgency low,
  `suppress-sound`. It sees `Notify` through a D-Bus monitor connection and reads only the hints.
- **Charging** (UPower DisplayDevice state charging / full / pending): the bar fills from the
  bottom (bar-1; fixed 2026-12-24, it filled from the top before) at 1200, one segment per 12.5 % rounded up.
- **Incoming call** (dmail `Voice1.Calls`, state `incoming`/`waiting`): rings chase at 3000, 0.25 s each.
- **Torch**: every zone at 4095; `org.spacewar.Glyph1.SetTorch`/`ToggleTorch` on the session bus.
- Off: `systemctl --user disable --now glyphd`.

Gotcha: a GDBus filter that returns `None` for every message also eats the bus's reply to
`BecomeMonitor`, and the call never returns. Only the watched `Notify` calls may be dropped.

Tested: `test-frames.py` (patterns, on the PC); on the phone a normal notification flashed the
rings and dot at 3000 for < 1.2 s, a low-urgency one did nothing, torch on/off went 4095/0.
Not yet seen: the blink with the screen off, charging (the phone read "discharging" on USB),
calls (no SIM), Android app notifications through DroidLoom.

Fix (13:40): tapping "Glyph Light" did nothing. Denial started `glyphctl` (journal: `launched application
… executable="/usr/local/bin/glyphctl"`) but it quit at once; the launcher most likely passed no
argument and the old script only knew `glyphctl torch`. It now toggles with no argument, finds the
session bus without `DBUS_SESSION_BUS_ADDRESS`, and logs failures (`journalctl -t glyphctl`). The
launcher's Exec has no argument. Tested with `env -i … glyphctl`: on, then off.

## Glyph Light app, UI fixes (2026-12-24)

The user built a per-zone Glyph Light app on the phone (glyphd gained `SetManual`/`SetZone`/`SetZones`/`SetAll`
and the `Manual`/`Zones` properties). Pulled as-is (commit fa9a2f7, screenshots `img/glyph-light-before-*.png`), then:
- slider knobs no longer spill into the other column: the slider's `margin: -8px` became vertical only,
  the scale gets `padding: 0 11px` (the knob's radius) and the columns 28 px apart
- the duplicate in-app title is gone (the window title bar already says Glyph Light)
- the page scrolls, with more room above the home indicator
- the preview is now the back of the phone, traced from the zone diagram in Nothing's
  [Glyph Developer Kit](https://github.com/Nothing-Developer-Programme/Glyph-Developer-Kit):
  A1 camera, B1 diagonal (+ red LED), C1–C4 ring, D1_1–D1_8 line, E1 dot
- **bar-1 is D1_1, the bottom of the line** (user, 2026-12-24); glyphd's charging fill started from bar-8
  (the top) and now fills from bar-1

Result: `img/glyph-light-after.png`.
