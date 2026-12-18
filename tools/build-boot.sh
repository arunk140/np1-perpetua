#!/usr/bin/env bash
# Build the Nothing Phone (1)'s test boot image: the Perpetua kernel, the
# Phonewave early userspace, and a tail with the modules and firmware.
# Modelled on phonewave/devices/pong/boot/build-boot.sh. No device access.
# Usage: tools/build-boot.sh [--no-tail] [INIT-BOOT-OPTIONS...]   (default: --dev-access)
# KERNEL_SRC and KERNEL_OBJ (absolute paths) build another kernel tree, such as
# an upstream topic branch's worktree, instead of linux-perpetua/build-spacewar.
set -euo pipefail
top=$(cd "$(dirname "$0")/.." && pwd)
cd "$top"
tail=1
[ "${1:-}" = --no-tail ] && { tail=; shift; }
[ $# -gt 0 ] || set -- --dev-access
src=${KERNEL_SRC:-$top/linux-perpetua}
build=${KERNEL_OBJ:-$top/build-spacewar}
release=release-spacewar
template=stock/V3.2-250926-1631/img/boot.img
echo "db085b2b17ccd36a3153c42be4cdf970a2fa9c6701c0f68f9f40700b847598b3  $template" | sha256sum -c --quiet
export PATH=$top/.tools/bin:$PATH PHONEWAVE_VAULT=$top/vault PHONEWAVE_KERNEL=$src

make -C "$src" ARCH=arm64 LLVM=1 O="$build" -j"$(nproc)" Image modules >"$top/build.log" 2>&1 ||
  { tail -30 "$top/build.log"; exit 1; }
name=$(cat $build/include/config/kernel.release)

# A release folder in linux-perpetua's devices/README "Build output" layout.
rm -rf "$release" && mkdir -p "$release/artifacts"
make -C "$src" ARCH=arm64 LLVM=1 O="$build" INSTALL_MOD_PATH="$top/$release/modules-root" \
  INSTALL_MOD_STRIP=1 modules_install >>"$top/build.log" 2>&1
cp $build/arch/arm64/boot/Image $build/.config $build/System.map $build/Module.symvers "$release/artifacts/"
mv "$release/artifacts/.config" "$release/artifacts/kernel.config"
printf '{"device": "spacewar", "release": "%s"}\n' "$name" > "$release/manifest.json"

work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
phonewave/image/init-boot "$work/ramdisk.lz4" --ramdisk "$@"
args=(--ramdisk "$work/ramdisk.lz4")
if [ -n "$tail" ]; then
  device=$work/device; mkdir "$device"
  cp -a device/spacewar/tail/. "$device/"
  fw=vault/spacewar/firmware
  (cd "$fw/tail" && sha256sum -c --quiet ../SHA256SUMS)
  mkdir -p "$device/firmware"; cp -a "$fw/tail/." "$device/firmware/"
  phonewave/image/boot-tail "$release" "$device" "$work/tail.erofs"
  args+=(--tail "$work/tail.erofs")
  mkdir -p out && cp "$work/tail.erofs" out/tail.erofs
fi
mkdir -p out
"$src"/devices/boot/android-gki boot "$template" "$release/artifacts/Image" out/boot.img "${args[@]}" >/dev/null
echo "built out/boot.img ($name)"
