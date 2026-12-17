#!/usr/bin/env bash
# Build out/userdata.img: Arch Linux ARM configured for the Nothing Phone (1)
# under Phonewave's early userspace, as an ext4 sparse image for
# `fastboot flash userdata`. Runs on the x86 host under fakeroot: no ARM
# programs run, so pacman-key and the like are left for the first boot.
# Usage: tools/build-rootfs.sh [SIZE]   (default 8G; grow on the phone with resize2fs)
set -euo pipefail
top=$(cd "$(dirname "$0")/.." && pwd); cd "$top"
size=${1:-8G}
archive=stock/alarm/ArchLinuxARM-aarch64-latest.tar.gz
pubkey=${SSH_PUBKEY:-$HOME/.ssh/id_ed25519.pub}
uuid=$(cat device/spacewar/rootfs-uuid 2>/dev/null || { uuidgen | tee device/spacewar/rootfs-uuid; })
work=$(mktemp -d -p "$top" .rootfs.XXXXXX); trap 'rm -rf "$work"' EXIT
mkdir -p out
fakeroot -- bash -euo pipefail -c '
work=$1 archive=$2 pubkey=$3 uuid=$4 size=$5 top=$6
r=$work/root; mkdir "$r"
bsdtar --numeric-owner -xpf "$archive" -C "$r"
# Phonewave early userspace: this partition holds a root it may boot.
mkdir -p "$r/usr/lib/phonewave-system"; : > "$r/usr/lib/phonewave-system/root"
echo "UUID=$uuid / ext4 defaults,noatime 0 1" > "$r/etc/fstab"
echo spacewar > "$r/etc/hostname"
# The USB link the early userspace leaves bound (ecm.usb0): the phone is .2.
cat > "$r/etc/systemd/network/10-usb0.network" <<NET
[Match]
Name=usb0
[Link]
RequiredForOnline=no
[Network]
Address=10.77.71.2/30
LinkLocalAddressing=no
IPv6AcceptRA=no
NET
# Key-only SSH for root; default passwords locked.
install -d -m700 "$r/root/.ssh"; install -m600 "$pubkey" "$r/root/.ssh/authorized_keys"
install -d -m700 -o 1000 -g 1000 "$r/home/alarm/.ssh"; install -m600 -o 1000 -g 1000 "$pubkey" "$r/home/alarm/.ssh/authorized_keys"
mkdir -p "$r/etc/ssh/sshd_config.d"
printf "PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin prohibit-password\n" > "$r/etc/ssh/sshd_config.d/10-keys-only.conf"
sed -i -E "s/^(root|alarm):[^:]*:/\1:!:/" "$r/etc/shadow"
# QRTR is a protocol: nothing would load it, and the DSPs need it.
printf "qrtr\nqrtr-smd\nqcom_pd_mapper\nqcom_battmgr\n" > "$r/etc/modules-load.d/spacewar.conf"
# Services (enable by symlink: no ARM systemctl here).
w=$r/etc/systemd/system; mkdir -p "$w/multi-user.target.wants" "$w/sockets.target.wants" "$w/sysinit.target.wants" "$w/getty.target.wants" "$w/network-online.target.wants"
ln -sf /usr/lib/systemd/system/sshd.service "$w/multi-user.target.wants/sshd.service"
ln -sf /usr/lib/systemd/system/systemd-networkd.service "$w/multi-user.target.wants/systemd-networkd.service"
ln -sf /usr/lib/systemd/system/systemd-resolved.service "$w/multi-user.target.wants/systemd-resolved.service"
ln -sf /usr/lib/systemd/system/systemd-timesyncd.service "$w/sysinit.target.wants/systemd-timesyncd.service"
ln -sf /usr/lib/systemd/system/serial-getty@.service "$w/getty.target.wants/serial-getty@ttyGS0.service"
rm -f "$w/network-online.target.wants/systemd-networkd-wait-online.service"
ln -sf /dev/null "$w/systemd-networkd-wait-online.service"
ln -sf /usr/lib/systemd/system/multi-user.target "$w/default.target"
ln -sf /run/systemd/resolve/stub-resolv.conf "$r/etc/resolv.conf"
# The generic archive'"'"'s kernel never boots here (Perpetua is in boot_b).
rm -rf "$r/boot/"*
mkfs.ext4 -q -L ALARM -U "$uuid" -O ^orphan_file -E lazy_itable_init=0,lazy_journal_init=0,nodiscard -d "$r" "$work/raw.img" "$size"
' _ "$work" "$archive" "$pubkey" "$uuid" "$size" "$top"
img2simg "$work/raw.img" out/userdata.img
echo "built out/userdata.img (UUID $uuid, $(du -h out/userdata.img | cut -f1) sparse)"
