# Installing on the phone (done 2026-12-17)

## What's on the phone now
| Partition | Contents | How to undo |
|---|---|---|
| `boot_b` (active slot) | Perpetua 7.3.7+ with the Phonewave ramdisk and the modules/firmware tail (`out/boot.img`) | `fastboot flash boot stock/V3.2-250926-1631/img/boot.img` |
| `userdata` (`sda10`, 226 GiB) | Arch Linux ARM, ext4, label `ALARM`, UUID in `device/spacewar/rootfs-uuid` | `fastboot -w` or flash the stock ROM. Android re-encrypts on first boot |
| everything else | untouched stock. All 87 partitions are backed up in `vault/spacewar/backup/` | |

`boot_a` is still stock Nothing OS, but **never switch slots** (Perpetua's rule). Restoring means flashing stock `boot` to `_b`.

## 1. Root filesystem image (on the PC): `tools/build-rootfs.sh`
- Arch Linux ARM `ArchLinuxARM-aarch64-latest.tar.gz` from `de3.mirror.archlinuxarm.org`. The GPG signature was checked against the build key `68B3537F39A313B3E574D06777193F152BDBE6A6` (good signature). SHA-256 of the 2026-12-17 download: `42a4eeaa038994ffd31fa173256ef2f0ef511358eeb41b9ea1f8626391b9b319`.
- Built under `fakeroot`: `bsdtar --numeric-owner` and then `mkfs.ext4 -d`, so ownership and setuid bits are kept. This was checked with debugfs. No ARM programs run on the host.
- The script adds:
  - the Phonewave root marker `/usr/lib/phonewave-system/root`
  - fstab with the UUID, and hostname `spacewar`
  - networkd for `usb0` at 10.77.71.2/30
  - root and `alarm` SSH keys, with password login off and **the default passwords locked**
  - `modules-load.d` (qrtr, qrtr-smd, qcom_pd_mapper, qcom_battmgr)
  - sshd, networkd, resolved, timesyncd and `serial-getty@ttyGS0` enabled; wait-online masked
- An 8 GiB image, converted with `img2simg` (1.7 GB sparse).

## 2. Flash, from the Phonewave rescue fastboot (serial `7.3.7+`)
```sh
fastboot -s 7.3.7+ getvar denial-install   # yes = the rescue fastboot, not the ABL
fastboot -s 7.3.7+ flash boot out/boot.img # writes boot_b only (the booted slot)
fastboot -s 7.3.7+ flash userdata out/userdata.img
fastboot -s 7.3.7+ reboot
```
`boot_b` was read back over SSH and its SHA-256 matched `out/boot.img`.

## 3. First boot of the installed system
- systemd `running`, no failed units. Root `/dev/sda10`. `/usr/lib/modules` is the erofs tail, mounted read-only straight from `boot_b` at the tail offset.
- ADSP, CDSP and WPSS start without help. Battery reads. Wi-Fi is `wld0` (udev name).
- **Clock:** the RTC can't be set, so it came up in July. Set it from the PC: `ssh root@10.77.71.2 "date -u -s @$(date +%s)"`. Phonewave's `rtc-offset` should handle this once installed.
- Grew the filesystem online: `resize2fs /dev/sda10` gives 223 GB.

## 4. Internet over USB without touching the PC's network
A reverse SOCKS proxy over the SSH session:
```sh
ssh -N -R 127.0.0.1:1080 root@10.77.71.2          # on the PC, keep running
export ALL_PROXY=socks5h://127.0.0.1:1080         # on the phone; pacman and curl use it
```

## 5. pacman fixes
- `pacman-key --init && pacman-key --populate archlinuxarm`
- The generic `linux-aarch64` package owns `/usr/lib/modules/...`, which is read-only here, so `pacman -Syu` failed. Fix: `pacman -Rdd --dbonly linux-aarch64`, then add to `/etc/pacman.conf [options]`: `NoExtract = usr/lib/modules/* boot/*` and `IgnorePkg = linux-aarch64`.
- Removed `mkinitcpio` and its preset, since nothing uses an initramfs from `/boot`.

## 6. Denial repositories (what `install.denialwm.org` does, by hand)
- Key: `https://packages.denialwm.org/denial-repo-key.asc`. Its fingerprint **must** be `AE4108FA5E91E26BE0EE331E0F5B3AD16E023091` (matched). Then `pacman-key --add` and `--lsign-key`.
- Repos, placed **before** `[core]` as Phonewave does:
```
[denial]
SigLevel = Required TrustedOnly
Server = https://packages.denialwm.org/arch/$arch

[denial-phone]
SigLevel = Required TrustedOnly
Server = https://packages.denialwm.org/phone/$arch
```
- Installing `phonewave-system`, which pulls in `phonewave-image` (the full phone set: Denial, `mesa-denial`, `vulkan-freedreno-denial`, `qrtr`/`rmtfs`/`tqftpserv`, NetworkManager, PipeWire and more). It leaves `usb0` to networkd, and SSH stays key-only on 10.77.71.2.
- The first-start setup in Denial needs touch, and touch doesn't work yet. Phonewave's `first-user` can make the account over SSH instead (`first-user USERNAME FULL_NAME PHONE_NAME LANGUAGE TIME_ZONE`, with password and PIN on stdin).

## 7. Installing phonewave-system, and Denial's first run (2026-12-17)
- The first `pacman -S phonewave-system` failed with a **file conflict on `/usr/lib/phonewave-system/root`**: our rootfs script creates that marker so the early userspace boots the root, and the package ships it too. Fix: `pacman -S --overwrite /usr/lib/phonewave-system/root phonewave-system`. The package then owns the marker.
- Installed: `denial 0.7.3-1`, `mesa-denial 27.0.0_devel.20261103`, `phonewave-system 2026.12.16.r53-2` and the rest of `phonewave-image`.
- Phonewave's pacman hooks moved the repos into `/etc/pacman.d/denial.conf` (an `Include` before `[core]`) and added `phonewave-noextract.conf`. Our `NoExtract = usr/lib/modules/* boot/*` and `IgnorePkg = linux-aarch64` lines survived.
- `first-user` refuses if any normal account exists, and ALARM ships `alarm` (uid 1000). We removed it with `userdel -r alarm`.
- Account made over SSH: `first-user arun "Arun" spacewar en Asia/Kolkata`, with password and PIN on stdin (not recorded here). Groups: wheel, audio, input, render, video, dmail, gatekeeper. The SSH key was added to `/home/arun/.ssh/authorized_keys`.
- `first-user --start` starts `denial.service` as `arun`.
- **Denial runs**: Stagecraft on Vulkan ("Adreno 7c+ Gen 3" is how Mesa names this A660 variant), Impeller on Vulkan, DSI-1 1080×2400 at **120 Hz**. The panel won't switch to 90 or 60 Hz without a modeset, so for now Denial stays at 120.
- Input devices: only `gpio-keys` (volume), `pmic_pwrkey` and `pmic_resin`. **No touchscreen** (no DT node for the FT3680).
- The full journal is in `logs/install-first-denial-journal.txt` (not committed).

## 8. SSH after phonewave-system
- Phonewave's sshd config listens only on 10.77.71.2 and allows keys only. **Root key login is now refused**, even though `/root/.ssh/authorized_keys` is still there (not looked into yet). Log in as `arun` with the same key, and use `sudo` for root.

## 9. Apps

No app store: Arch Linux ARM's repos through `pacman` ([core] [extra] [alarm] [aur] in pacman.conf).
Firefox 162.0.1 installed 2026-12-17 (`sudo pacman -S firefox`), with postmarketOS's
`mobile-config-firefox` for a phone layout. That is not in Arch Linux ARM's repos: our own recipe,
`device/spacewar/pkgs/mobile-config-firefox/PKGBUILD`, pinned to upstream commit 84913a3, built on the
phone with `makepkg` (needs `fakeroot`, installed) and installed with `pacman -U`. It adds files only
(`/usr/lib/firefox/{distribution/policies.json,defaults/pref/mobile-config-prefs.js,mobile-config-autoconfig.js}`,
`/usr/lib/mobile-config-firefox/`); `pacman -R mobile-config-firefox` removes it. Firefox must restart to
pick it up. Chromium and Epiphany are in [extra] too.
