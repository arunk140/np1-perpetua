# Building a test boot image

Everything here runs locally. Folders that git ignores: `linux-perpetua/`, `phonewave/`, `vault/`, `.tools/`, `build-*/`, `out/`, `stock/`.

## Host packages
`sudo dnf install lld android-tools dtc perl lz4 python3-pyelftools dwarves`. `dwarves` provides pahole, which BTF needs; Perpetua requires `SCHED_CLASS_EXT`, which needs BTF.

## 1. Kernel
```sh
cd linux-perpetua            # branch spacewar = perpetua/v7.3 + patches/
ARCH=arm64 LLVM=1 devices/config spacewar ../build-spacewar
make ARCH=arm64 LLVM=1 O=../build-spacewar -j16 Image modules
```

## 2. Early userspace: the Phonewave rescue ramdisk
Phonewave's `image/init-boot --ramdisk` is the same on every phone. It reads the codename from the DT compatible. With no Linux root on `userdata`, it stops in **rescue mode**:
- USB ECM network, with SSH at **10.77.71.2** (root, using your key when built with `--dev-access`)
- a serial shell on ttyGS0, which shows up as `/dev/ttyACM*` on the PC
- its own fastboot (`getvar denial-install` → yes)
- a message on the bootloader's framebuffer

It needs static ARM64 `busybox` and `dropbearmulti` in `$PHONEWAVE_VAULT/image/initramfs-bin/`. Denial's own vault is private, so we made our own:
- busybox: Alpine `busybox-static-1.38.0-r9` (aarch64), from the official Alpine mirror
- dropbear 2026.94: built from source (SHA-256 checked) with Zig's musl cross-compiler: `--disable-zlib`, utmp off, `MULTI=1`
- `aarch64-linux-gnu-gcc` is the wrapper `.tools/bin/aarch64-linux-gnu-gcc` → `zig cc -target aarch64-linux-musl` (pip package `ziglang` in the `.tools` venv)
- the dev SSH key goes in `vault/spacewar/private-rootfs/root/.ssh/authorized_keys`

```sh
PATH=$PWD/.tools/bin:$PATH PHONEWAVE_VAULT=$PWD/vault PHONEWAVE_KERNEL=$PWD/linux-perpetua \
  phonewave/image/init-boot out/ramdisk.lz4 --ramdisk --dev-access
```

## 3. Boot image
`linux-perpetua/devices/boot/android-gki boot <stock boot.img> <Image> out/boot.img --ramdisk out/ramdisk.lz4`. The modules tail (`--tail`, built by `image/boot-tail`) is left out for the first boot.

## 4. Test, RAM only
`fastboot boot out/boot.img`. This doesn't write any partition, and a reboot returns to Nothing OS.
