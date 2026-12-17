# Build host (checked 2026-12-17)

- 16 cores, 58 GB RAM, 64 GB swap partition + 8 GB zram
- `/` and `/home`: btrfs on nvme0n1p3. 866 GB total, 254 GB free.
- nvme1n1: 466 GB ext4, **not mounted**. Spare room.
- sda1: 15 TB exFAT at `/mnt/wwn-...`. No symlinks or permissions, so don't build there. OK for images and backups.

Estimated need: about 30–150 GB, depending on whether the Flutter engine has to be built from source.
