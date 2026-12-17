#!/bin/sh
# Write a boot image to boot_b from the running phone, then restart. As root:
#   write-boot.sh IMAGE SHA256-OF-IMAGE SHA256-OF-BOOT_B-NOW
# Refuses unless the phone runs from slot _b, sizes match and both hashes are
# the expected ones. Does not restart when the read-back differs.
set -eu
img=$1 new=$2 old=$3
part=$(readlink -f /dev/disk/by-partlabel/boot_b)
size=100663296
h() { sha256sum | cut -d' ' -f1; }
die() { echo "write-boot: $*" >&2; exit 1; }
grep -q 'androidboot.slot_suffix=_b' /proc/cmdline || die "not running from slot _b"
[ "$(blockdev --getsize64 "$part")" = $size ] && [ "$(stat -c %s "$img")" = $size ] || die "wrong size"
[ "$(h < "$img")" = "$new" ] || die "the upload differs"
[ "$(h < "$part")" = "$old" ] || die "boot_b is not the expected image"
dd if="$img" of="$part" bs=4M oflag=direct conv=fsync status=none
[ "$(dd if="$part" bs=4M iflag=direct status=none | h)" = "$new" ] || die "READ-BACK DIFFERS, not restarting"
sync
echo "written and read back; restarting"
systemd-run --on-active=2 systemctl reboot >/dev/null 2>&1
