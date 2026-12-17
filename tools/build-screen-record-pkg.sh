#!/usr/bin/env bash
# Cross-build phonewave's screen-record here, package it on the phone; installs nothing.
# Usage: tools/build-screen-record-pkg.sh HOST [SSH-OPTIONS...]   -> out/screen-record-*.pkg.tar.*
set -euo pipefail
cd "$(dirname "$0")/.."
host=${1:?usage: build-screen-record-pkg.sh HOST [SSH-OPTIONS...]}; shift
src=phonewave/services/screen/screen-record
work=$PWD/out/screen-record-build; mkdir -p "$work/lib"
# libgbm to link against: the phone's own.
ssh "$@" "$host" 'cat /usr/lib/libgbm.so.1' > "$work/lib/libgbm.so"
cat > "$work/cc" <<CC
#!/usr/bin/env bash
# Zig names its target itself and takes no --target of rustc's.
# It lacks the Cortex-A53 erratum option too; the phone has A55 and A78 cores.
args=(); for a; do case \$a in --target=*|-Wl,--fix-cortex-a53-843419) ;; *) args+=("\$a");; esac; done
exec "$PWD/.tools/bin/python" -m ziglang cc -target aarch64-linux-gnu.2.39 "\${args[@]}"
CC
chmod +x "$work/cc"
export CARGO_TARGET_DIR=$work/target CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=$work/cc
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS="-L native=$work/lib -C link-arg=-Wl,--allow-shlib-undefined"
(cd "$src" && cargo +1.98.0 fmt --check &&
  cargo +1.98.0 clippy --locked --target aarch64-unknown-linux-gnu -- -D warnings &&
  cargo +1.98.0 build --release --locked --target aarch64-unknown-linux-gnu)
bin=$work/target/aarch64-unknown-linux-gnu/release
rm -rf "$work/pkg"; mkdir -p "$work/pkg/screen-record"
cp device/spacewar/pkgs/screen-record/PKGBUILD "$bin/screen-record" "$work/pkg/screen-record/"
tar c -C "$work/pkg" screen-record |
  ssh "$@" "$host" 'mkdir -p ~/build/pkg && cd ~/build/pkg && tar x && cd screen-record && rm -f ./*.pkg.tar.* &&
    makepkg -f --nodeps --noconfirm >&2 && tar c ./*.pkg.tar.*' | tar x -C out
ls out/screen-record-*.pkg.tar.*
