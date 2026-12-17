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

## Reported 2026-12-17, for the next build

- **KDE Connect in DroidLoom is not seen by other devices.** It runs and listens on 1716 (tcp and udp), but in Android's own
  network (`10.177.0.2`, behind NAT on `dlh1000`). DroidLoom's `forward` chain drops new connections from outside, and
  broadcasts are not forwarded, so discovery cannot work in either direction. DroidLoom has no setting for it (cell.json,
  `droidloomctl`). Options: let port 1716 through from Wi-Fi (rules in DroidLoom's table, which it makes anew at each start;
  broadcasts need their packet type changed first), or the native `kdeconnect` package from Arch Linux ARM. Neither tried.
- **The phone went down when a screen recording was started** (boot-fp4). Log ends at 17:00:12; the last files written, at
  17:00:26, are three empty Mesa cache files of the user's, as a GL program that just started would leave (probably
  `screen-record`; not proven). The next boot started at 17:06:27 (its first log lines say 16:59 because the clock was
  still wrong). So about six minutes without writes: hang or crash screen. No kernel message survived. Suspect:
  first use of the `qcom_iris` encoder, which this port never tested. Firmware region `0x8b200000` matches stock.
  Next: turn on `systemd-pstore.service` (disabled now, so the crash's ramoops was lost), then repeat once with the kernel
  log streamed to the PC, encoder alone first. **Do not record the screen until then.**
- **Charging was not fast**: 1.2-1.4 A at 4.33 V into the battery, 5.2-6.1 W, at 82-84 %, 26-27 °C (17:57-18:05). What the
  charger offered was not logged. `device/spacewar/charge-log.sh` records it; use it with the 33 W/PD charger below 50 %.

### Follow-up, same day

- **Android reachable from Wi-Fi, for every app**: `device/spacewar/droidloom-lan/droidloom-lan up` sends new TCP/UDP and
  broadcasts from `wld0` to Android, except ports Linux listens on when it runs, SSH, DHCP, mDNS, and Android's debugging
  port 5555. Works: the PC lists "Nothing Phone 1" in KDE Connect, the owner's phone finds devices; 22 still reaches Linux and
  5555 is closed. `droidloom-lan.service` is installed and enabled (stop and start tested; an
  Android or phone restart not yet); undo with `systemctl disable --now droidloom-lan`. It opens every port Android listens on to anyone on the same Wi-Fi. IPv4 only.
  Multicast discovery (casting, some printers) is not passed on. The kernel lacks `NFT_SOCKET`; with it, "Linux's own ports
  first" could be checked per packet instead of listed once.
- The recording crash: the owner saw the screen freeze, then go blank, which fits a hang.
- **Camera hole over the clock.** Denial has no notion of a cutout (also not in its latest source). Hole, from LineageOS's
  overlay for this phone: x 89-142 px, y 42-95 px, from the top left in portrait. Denial puts the clock 20 logical px from the left
  (`_StatusGeometry.collapsedHorizontalInset` in `plugins/denial_desktop/.../shade/status_bar.dart`), used for both ends and by the
  slide into the shade. Fix: a separate start inset that ends past 142 px, in portrait only. Needs a patched Denial shell
  (`libapp.so`) build.
- Restart, same day: `droidloom-lan.service` starts by itself. Wi-Fi got its interface 31 s after the kernel started (17 s the boot before).
- **Crash logs**: `systemd-pstore.service` is enabled now, but after a plain restart the kernel said `ramoops: found existing invalid
  buffer` and kept nothing: the memory comes back with flipped bits (an earlier log was readable but garbled). The node also has no
  `record-size`, so there is no place for a panic dump, and `ecc: 0`. For the next kernel (patch 0017): add `record-size` and `ecc-size`.
  Until then, stream the kernel log to the PC over USB when provoking the recording crash.
- **KDE Connect paired but "not reachable" after the restart**: only searches from the LAN got in. Android's own broadcasts stayed on
  `dlh1000`, and neither side searches again by itself. `droidloom-lan` now also sends Android's UDP broadcasts to the Wi-Fi's broadcast
  address (`bc_forwarding` on `all` and `dlh1000`; off again with `down`), and the NetworkManager dispatcher script `50-droidloom-lan`
  refreshes it when Wi-Fi changes. Tested: a broadcast from Android's network arrives at the PC; both are reachable again.
  Left: at boot Android is up before Wi-Fi (about 25 s against 40 s), so an app's first search is lost, and Android does not see
  Wi-Fi networks change. Opening KDE Connect searches again.

### Screen recording: the encoder alone resets the phone (2026-12-17, boot-fp5)

- With the owner's OK, `v4l2-ctl` on `/dev/video1` (`qcom-iris-encoder`), log and driver calls streamed over USB
  (`logs/iris-encoder-test1.log`, local). Opening works: power on, firmware loaded and booted. Encoding 640x480: the session opens, the
  firmware answers, both queues start (driver state 4), then the phone resets within moments. So neither `screen-record` nor the GPU is needed.
- The crash's console log survived this time (`/var/lib/systemd/pstore/console-ramoops-0` on the phone): it stops at the test's
  marker, without a kernel error. The reset comes from below Linux (secure firmware or hypervisor).
- Stock's node compared: same register base, firmware, clocks, preset register and non-secure stream ID `0x2180/0x20`. A second ID
  (`0x2184`) is said to crash some SC7280 phones ([thread](https://www.mail-archive.com/linux-kernel@vger.kernel.org/msg2563946.html)), so one entry is right.
- Main theory: the codec block is powered off between frames and loses what TrustZone programmed, such as its stream IDs
  ([patch describing that](https://ratatoskr.run/lkml/2026/03/3490385/t); the tree already has its fix). Second: too little
  clock or bandwidth once the driver scales down.
- `device/spacewar/iris-encoder-test.patch`: module switches `test_no_collapse` and `test_max_power` to tell them apart without flashing.
- Also seen: a [pending series](https://ratatoskr.run/linux-arm-msm/2026/08/17429833/t) says this block is IO-coherent and adds `dma-coherent`
  to its node; ours lacks it. It explains wrong picture data more than a reset.
- **Both theories ruled out (same evening)**, with the owner's OK for three resets: the test module with `test_no_collapse=1`, with
  `test_max_power=1`, and with both. Each time the same: 640x480, driver state 4, reset, no kernel error in the saved console log.
  So neither power-off between frames nor low clock/bandwidth explains it. Logs: `logs/iris-encoder-test2-{1,2,3}.log` (local).
- The phone recovers alone each time; fingerprint, `droidloom-lan` and the PIN socket came back.
- Workaround, not applied: keep `qcom_iris` and `venus_core` (it matches the same device) from loading. `screen-record` then encodes with
  libx264 (`capture.rs` falls back when no hardware encoder is found). Cost: no hardware video decoding, more battery use.
- Left to try, each may reset the phone: the decoder (is it the encoder or the whole codec block?), the older `venus` driver on the same
  block, and the internal buffer sizes this phone's older firmware expects against what `iris_vpu_buffer.c` allocates.

### Docker Engine and btop (2026-12-17)

- Installed from Arch Linux ARM: `docker` 29.10.2, `btop` 1.4.8. `docker.service` is enabled. Compose and buildx are not installed.
- Kernel needs no change. It lacks `NFT_COMPAT` and IP sets, so Docker uses its own nftables backend:
  `device/spacewar/docker/daemon.json` -> `/etc/docker/daemon.json`, and `90-docker-forward.conf` -> `/etc/sysctl.d/` (that backend
  wants `ip_forward` on beforehand).
- `droidloom-lan` sends new connections from Wi-Fi to Android, so its prerouting chain now runs after Docker's (`dstnat + 10`):
  ports published by Docker win over Android's.
- Checked: container DNS and HTTPS, memory limit, a published port from the phone and from the PC over Wi-Fi and USB; Android still has
  internet, 1716 and 22 answer, 5555 closed. Docker also started by itself after a restart.
- Published ports are open to the whole Wi-Fi network; `-p 127.0.0.1:8080:80` keeps one on the phone.
- `docker` needs `sudo`: the user was not put in the `docker` group, which amounts to root.
- No I/O limits (`io.weight`, `io.max`): the kernel does not offer the cgroup `io` controller.
- Undo: `systemctl disable --now docker.service docker.socket`, `pacman -Rns docker btop`, delete the two files.
- Seen meanwhile, before the install (18:54:25): one gatekeeper verify ended with result -13 and left a failed unit. Cause not checked;
  a verify 22 s earlier succeeded.

### Video chip drivers blocked; recording works in software (2026-12-17)

- `device/spacewar/video-block/90-spacewar-no-video-codec.conf` -> `/etc/modprobe.d/`. After a restart neither `qcom_iris` nor
  `venus_core` is loaded. The GPU has its own driver (`msm`) and is unaffected: the shell's GPU time keeps growing.
- `screen-record toggle` then used libx264: no reset, valid 1080x2400 file with a real picture. About 24% of the whole CPU.
- But its settings (60 fps, 1 thread) are too much for this phone: about 12 s of recording gave a 16.4 s file, finished some 20 s
  after the stop. ffmpeg alone, fed through a pipe: 38 fps with 1 thread, 54 with 4; at 720x1600, 85 and 102.
- Live with `screen-record capture --fps 30`: 1 thread finished 12 s after the stop, 4 threads 2 s after (324 frames, 185 captured).
  So 30 fps with 4 threads is the setting for this phone.
- Built in and installed as `screen-record` 2026.12.16.r5-1.1 (`patches-phonewave/0003`, `tools/build-screen-record-pkg.sh`): used only when
  no hardware encoder is found. `screen-record toggle` for 10 s: 10.2 s file at 30 fps, finished 2.1 s after the stop, decodes cleanly.
  A newer stock release replaces it. Way back: `pacman -U /var/cache/pacman/pkg/screen-record-2026.12.16.r5-1-aarch64.pkg.tar.zst`.
- With the screen off the recorder waits for it to turn on; stopping before that leaves no file.
- Not checked: video playback in Linux and Android apps without the chip.
- Undo: delete the file and restart. The encoder will then reset the phone again.

### Sensors and auto-rotate (2026-12-17)

- Auto-rotate did nothing because the ADSP offered no sensors (`steinerctl list`: all `none`): its drivers take their settings from
  `hexagonrpcd`, which `phone.conf` in the boot tail did not turn on. Rotation lock was off.
- `systemctl start hexagonrpcd@adsp.service` brought them up in seconds, without restarting the ADSP: accelerometer and gyroscope
  (LSM6DSO), compass (MMC56x3x), light and proximity (STK32660), step detector. The files come read-only from stock `vendor` and `persist`.
- Flat on its back the accelerometer reads z = +9.75, as expected. Which way is up is not checked yet; if rotation is off by a
  quarter or half turn, the tail needs `steinerd/top`.
- On the phone now: `systemctl add-wants multi-user.target hexagonrpcd@adsp.service`. For the next boot image: `sensors=adsp` in
  `device/spacewar/tail/phone.conf`. Not checked: a restart with it on.
- Undo: `systemctl disable --now hexagonrpcd@adsp.service`, or delete the link in `/etc/systemd/system/multi-user.target.wants/`.

### btop on the phone's screen

- All four boxes need 80 columns; the terminal has 46. `shown_boxes = "proc"` in `~/.config/btop/btop.conf` fits, and so does memory
  with network. The old file is `btop.conf.before-small`.

