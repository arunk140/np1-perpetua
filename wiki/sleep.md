# Sleep and wake

Tested 2026-12-17 on `boot-mic4.img`.

| Test | Result |
|---|---|
| `rtcwake -m mem -s 30` (deep) | sleeps the full time, RTC alarm wakes it; Wi-Fi reassociates and pings, display, touch and speakers work after resume |
| deep sleep, power button pressed after ~30 s (alarm at 120 s) | woken by `pmic_pwrkey` after 34.9 s |
| first `rtcwake -s 20` with USB networking and SSH active | woke after ~4 s, no wakeup source counted; not seen again |

`/sys/power/mem_sleep` offers `s2idle [deep]`; deep reaches "Disabling non-boot CPUs" and resumes cleanly.

## Nothing suspends the phone on its own (by design, for now)

- phonewave-system ships `/usr/lib/systemd/sleep.conf.d/70-phone-no-sleep.conf` (`AllowSuspend=no` and
  friends: "the phones do not sleep yet … until their kernels resume reliably"). `systemctl suspend`
  answers "Sleep verb 'suspend' is disabled by config".
- Denial's settings (`~/.config/denial/settings.json`): `power.idleSuspendEnabled = false`,
  `powerButtonAction = dpms`. Screen off is only DPMS; the phone stays awake, which drains the battery.

To let it sleep, both would have to change (a drop-in with `AllowSuspend=yes` in `/etc/systemd/sleep.conf.d/`,
and idle suspend in Denial). Not done yet: power use asleep and wake from calls/modem are unmeasured.

## Gotchas

- Suspending underneath Denial (rtcwake from SSH) leaves Denial believing the output is off; the kernel
  console shows through until the power button is pressed.
- `console_suspend=N` (debugging) prints kernel messages on that console after resume.

## User checks (2026-12-18)
Auto-rotate and all sensors, Android audio and btop confirmed working by the user on boot-fp6;
the 18:54 failed PIN check was the user. Video playback not yet tried.
