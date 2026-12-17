# USB-C, charging, hotspot

## USB-C switch and charging (2026-12-17)

- The USB-C switch at i2c-1 0x42 (`fcs,fsa4480`, ID register reads `0xf1`) missed its first ID read at
  boot (`FSA4480 not found`, -ENODEV). Without it the altmode driver stayed deferred and UCSI timed out
  ("failed to reset PPM"). Binding it again by hand brought up altmode and UCSI (`/sys/class/typec/port0`
  with a partner). Fix: patch 0012 retries the read five times, 10 ms apart (boot-usbc1.img, d12c6a0b…, on boot_b). Confirmed after reboot: switch bound at boot, port0 + partner, UCSI charger device `ucsi-source-psy-pmic_glink.ucsi.01`, dmail and modem up at boot.
- Charging is done by the ADSP's charger firmware (`qcom-battmgr`), which works. On the PC's USB 2 port
  the phone sees SDP and a 100 mA input limit (power_operation_mode `default`, no PD), so it barely
  charges there. Use a wall charger to check fast charging/PD.

## Hotspot

- Denial's Settings lists Hotspot but its page is a placeholder (`denial-apps`
  `apps/settings/src/catalog.rs`: `content: Content::Unavailable`), so it stays greyed out on every phone.
- NetworkManager can do it: profile `Hotspot` (SSID "Nothing Phone (1)", WPA2, 2.4 GHz, `ipv4.method
  shared`, autoconnect off). Needs `dnsmasq` (installed; NM starts it, no service enabled). Tested
  2026-12-17: AP up on channel 11, phone 10.42.0.1/24, visible from the PC at full signal.
  The password is not in the repo.
- Turning it on replaces the Wi-Fi client connection (`nmcli con up Hotspot`, back with
  `nmcli con up <home network>`). With no SIM there is no mobile data to share.

## DroidLoom (Android apps)

Installed 2026-12-17 from its repository (`/etc/pacman.d/droidloom.conf`, unsigned over HTTPS as
phonewave's image builder adds it): droidloom-runtime/image 0.1.0-66, base 0.1.0-49 (about 2.5 GB).
Kernel already has binder/binderfs. Configured for `arun`, renders on the Adreno through Mesa.
Turned on from Settings (Android switch) or `droidloomctl start`.
