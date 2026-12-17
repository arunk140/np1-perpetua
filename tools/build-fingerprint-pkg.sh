#!/usr/bin/env bash
# Build device/spacewar/pkgs/fingerprint-spacewar on the phone; installs nothing.
# Usage: tools/build-fingerprint-pkg.sh HOST [SSH-OPTIONS...]   -> out/*.pkg.tar.*
set -euo pipefail
cd "$(dirname "$0")/.."
host=${1:?usage: build-fingerprint-pkg.sh HOST [SSH-OPTIONS...]}; shift
git -C phonewave archive spacewar services/fingerprint > out/phonewave.tar
tar c -C device/spacewar/pkgs fingerprint-spacewar -C "$PWD/out" phonewave.tar |
  ssh "$@" "$host" 'mkdir -p ~/build/pkg && cd ~/build/pkg && tar x && mv phonewave.tar fingerprint-spacewar/ &&
    cd fingerprint-spacewar && rm -f ./*.pkg.tar.* && makepkg -f --nodeps --noconfirm >&2 && tar c ./*.pkg.tar.*' | tar x -C out
ls out/fingerprint-spacewar-*
