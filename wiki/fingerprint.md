# Fingerprint

Started 2026-12-17.

## What the phone has

- Goodix under-display **optical** sensor. Stock: `goodix_fp.ko` + `libgf_hal.so` (HIDL 2.3), and the signed
  trusted app `goodixfp64` (vendor/firmware, split `.mdt/.b00-.b07`), Goodix "shenzhen" algorithms, G3S chip
  support in the app. The HAL talks to it through **QSEECom** (`QSEECom_start_app/send_cmd`), files under
  `/data/vendor/goodix`.
- SPI bus QUP SE14 belongs to the secure world. Stock node `goodix,fingerprint`: `fp-gpio-power` GPIO 2,
  `fp-gpio-irq` 34, `fp-gpio-reset` 61, `panel = rm692e5`.

## Phonewave pieces that fit

- `services/fingerprint/goodix` (nx809j, GUM5228 ultrasonic): loads `goodixfp64` through qcomtee's
  **IQSEECom compat app loader** (`registerLegacy`, object 122), the legacy path our app needs.
  `goodix-probe --version|--identify|--load goodixfp64.elf`.
- `services/fingerprint/g3s` (ivan, G3S optical but on Trustonic): packet set for the same chip family.
- fprintd + `fingerprint-phonewave` + `libfprint-phonewave` are already installed on the image.
- Optical sensors need `/dev/fp_illumination` in the panel driver (bright spot while a finger is down); ours is
  in patch 0016 (see "Light under the finger").

## Steps

1. Kernel (patch 0013): `vreg_fp_3p3` (fixed regulator on GPIO 2) and a `goodix,g3s` `tee-fp` node (reset 61
   active-low, IRQ 34), `CONFIG_TEE_FP=m`. boot-fp1.img.
2. `goodix-probe` built on the phone (`~/build/gfout`, gcc from pacman; pinned quic-teec/QCBOR/minkipc
   cloned by `build.py`). The assembled `goodixfp64.elf` stays on the phone/host, never in git.
3. boot-fp1 on boot_b: `tee-fp` binds, `/dev/tee_fp`. QTEE accepts `registerLegacy` and opens
   `IQSEEComCompatAppLoader`; `goodixfp64` **loads and runs**. On this QTEE `lookup` answers service error
   **2**, which is "unsupported request" (`QCOMTEE_MSG_ERROR_INVALID`), not "not loaded" (nx809j: 23).
4. The request envelope differs from nx809j's. Stock `goodix::CaEntry::sendCommand` (libgf_hal 0x2c4ec),
   one 64-byte block used for request and response through `QSEECom_send_modified_cmd` (32-bit):
   `+0x00` buffer address (patched by QSEECom), `+0x04` command size, `+0x08` counter, `+0x10` time-of-day ms,
   `+0x18` dump flag, `+0x1c` **status written by the app**, `+0x20` carveout buffer (2nd ion fd),
   `+0x24` its size. Buffer = command (+0x8000 with TA log dump).
   - 64-bit patch (`is64=1`): the 8-byte address overwrites the size; app answers **1012** at +0x1c.
   - 32-bit patch: service error 1, because qcomtee's buffers sat above 4 GiB (`0x1_202fb000`).
5. Patch 0014: `CONFIG_QCOMTEE_SHM_BELOW_4G` (ordinary qcomtee shared memory from ZONE_DMA32 first).
   boot-fp2.img.
6. boot-fp2 on boot_b: buffer at `0x808b2000`, 32-bit patch (`is64=0`), stock layout → the app **processes
   commands**: status 0 at +0x1c; G3S-style target 1002 commands (wake 9/32 B, init-detect 0/28 B,
   detect 1/76 B) answer. Detect returns `09 00 00 00 e0 00 00 00 c0 00 00 00` at packet +0x20: probably
   chip type 9 and a 224x192 image. First real data from the sensor (2026-12-17).
   Test-only probe edits (`STOCK_ENV`, `G3S_DETECT`) live in the phone's copy, `~/build/pw`; not committed yet.

## Next

- Turn the stock envelope into a proper transport option in phonewave's goodix worker (or a spacewar
  worker combining it with the g3s packet set), and check each g3s packet size against libgf_hal.
- Sensor init (472 B screen/SDC), algorithm init (484 B), capture, enroll/verify; factory calibration
  from `persist` (read-only).
- `/dev/fp_illumination` in `panel-visionox-rm692e5.c` (light under the finger).

## Stock command sizes (libgf_hal `HalBase::invokeCommand` callers)

| Function | Spacewar | ivan G3S |
|---|---|---|
| Sensor wakeup / sleep, cancel, postEnroll | 32 / 28, 28, 28 | same |
| SensorDetector::detectSensor | 44 | 76 |
| Sensor::captureImage | 40 | 72 |
| preEnroll / enroll / authenticate | 40 / 108 / 48 | 72 / 140 / 72 |
| enumerate / remove / saveTemplates / setActiveGroup | 112 / 120 / 36 / 288 | 144 / 152 / 68 / 320 |
| SZAlgo::init | 180 | 484 |
| SZSensor::init | 728 | 472 |
| SZAlgo::enrollImage / authImage | 48 / 156 | 76 / 216 |

Most packets with a payload are exactly 32 B shorter than ivan's (a field ivan's Trustonic build adds?);
the two init packets differ outright and need their fields read from `SZSensor::init` / `SZAlgo::init`.
Disassembly: `llvm-objdump -d -C libgf_hal.so`; command table script in the session scratchpad (cmds.py).

## Startup sequence works (2026-12-17, boot-fp2)

All in the stock 32-bit envelope, status at +0x1c = 0:

| Step | target:cmd:size | Request fields | Reply |
|---|---|---|---|
| wakeup | 1002:9:32 | none | +0x1c = 1 |
| init-detect | 1002:0:28 | none | |
| detect | 1002:1:44 | none | +0x20: 9, 224, 192 (chip type?, image w x h?) |
| SZSensor::init | 1002:2:728 | +0x2d4 = isDeviceUnlocked (1: bootloader unlocked) | 432 B sensor config at +0x20 (HAL keeps it), module id `P3N922` + OTP at +0x1d0 |
| SZAlgo::init | 1001:0:180 | +0x24 = 1 | +0x28 = 60, +0x2c = 41 (HAL keeps +0x24/+0x28) |

| Sensor::captureImage | 1002:3:40 | +0x1c, +0x20 = the HAL's two arguments (0, 0 tried) | status 0 with no finger; the image stays in the app |

Stock waits for the sensor UI (screen spot) before capture only if sensor config +0x47 is set; on this phone it is 0.
Headers come from libgf_hal rodata (`0x19220` → 1002:3) (`0x19050` → 1002:2, `0x19230` → 1001:0). No finger, no lighting
and no calibration files were needed for these. Test tool: the phone's patched probe copy
(`STOCK_ENV=32 G3S_DETECT=1 G3S_STEPS="t:c:size[:off=byte],..." goodix-probe --identify goodixfp64.elf`).

## Enrollment path (2026-12-17)

Still stock 32-bit envelope, after sensor+algo init:

| Step | target:cmd:size | Notes |
|---|---|---|
| setActiveGroup | 1000:0:288 | +0x1c group id, +0x20 path string (`/data/vendor_de/0/fpdata`). status 0 |
| preEnroll | 1000:2:40 | returns a 64-bit **challenge** at +0x20. status 0 |
| enroll | 1000:3:108 | +0x1c group; +0x20 a zero byte; **+0x21** the 69-byte HAT (hw_auth_token) (corrected). Empty HAT → **1058 GF_ERROR_INVALID_CHALLENGE** |

So enroll needs a hw_auth_token signed over the pre-enroll challenge by the TEE Gatekeeper after a PIN
verify — phonewave's `goodix-gatekeeper-worker` + keymaster shared secret (same as nx809j). The sensor
commands are solved; the blocker to a real enroll is standing up Gatekeeper/keymaster, not the sensor.

Error names decoded from libgf_hal `err_table` (0x69a60, 305 entries): 1012 GENERIC, 1051 TA_DEAD,
1058 INVALID_CHALLENGE, 1096 TOO_FAST, 1155 UI_DISAPPEAR.

## Gatekeeper: which protocol this phone needs (2026-12-17, offline)

Correction to the note above: nx809j's Gatekeeper worker does **not** fit. `keymaster64` here is **Keymaster 4.x**
(`GK_NEW_*`, `computeSharedHmac`), not OneKeyMint. Read from stock `gatekeeper@1.0-impl-qti.so`,
`libqtikeymaster4.so`, `libkeymasterdeviceutils.so`:

| Command | Id | Request (CBOR map) | Reply (CBOR map) |
|---|---|---|---|
| GET_VERSION | 0x200 | none | raw words: status, TA major, TA minor, two more |
| GET_HMAC_SHARING_PARAMS | 0x220e | none | 41: seed, 42: nonce |
| COMPUTE_SHARING_HMAC | 0x220f | 43: 64 B (seed, nonce) per participant | 44: check |
| Gatekeeper enroll | 0x21001 | 3 uid, 5 current handle, 7 current password, 8 new password | 6: handle |
| Gatekeeper verify | 0x21002 | 3 uid, 4 challenge, 6 handle, 9 password | hw_auth_token fields |

Frame: `u32 id` + CBOR; reply `i32 status`, `u32 length`, CBOR. The HAL falls back to older "legacy" ids
(0x20e/0x20f) if TA major <= 4 and TA minor = 0. It also sends a 24-byte SET_VERSION at startup (not decoded).

- phonewave's `gatekeeper/gatekeeper-qseecom.c` (vili) already has this enroll/verify codec with the same labels, but
  talks to `/dev/qseecom_app`, which we don't have. ~~Plan: that codec over qcomtee.~~ Superseded, see "QSEECom route" below.
  vili's backend does not do the HMAC sharing step; whether we need it is not known yet.
- `device/spacewar/fingerprint/km41-probe.c`: sends only GET_VERSION and GET_HMAC_SHARING_PARAMS. No PIN, no key
  agreement, no storage. Built on the phone at `~/build/km41-probe`. Needs root.
  - Run 1 and 2 (2026-12-17): register and compat loader succeed; `lookup keymaster64` and `lookup keymaster` both
    → service **2**. That is "unsupported request", so this QTEE (TZ.XF.5.11) has no lookup over qcomtee, and the
    runs say nothing about whether the app is loaded. ABL starts it as `keymaster`.
  - `/proc/cmdline` cannot show whether ABL started it (`androidboot.keymaster=1`): our boot replaces ABL's bootargs.
- A PIN enroll needs the storage service with `persist` mounted writable, and commits to **RPMB**, which cannot be
  restored from a backup. `vault/spacewar/backup/parts/persist.img` passes its SHA-256 check.
- SSH: the installed system's host key is `SHA256:11fx4AU8lVA52c5EL13UjDnVOjS8sIVUkQiSM48zYRE` (ed25519); the key
  saved at 11:46 was the rescue's.

## QSEECom route (2026-12-17)

- `CONFIG_QCOM_QSEECOM_APP` (already in Perpetua, "keymaster64 on QTEE 5.x") gives `/dev/qseecom_app`. It was off in
  our build. boot-fp2 already logs `qseecom: found qseecom with version 0x1402000`.
- With it, phonewave's installed `qseecom-gatekeeper-worker` and `qseecom-secure-storage` (vili) should fit as they are.
- `device/spacewar/fingerprint/km41-qseecom-probe.c`: the same two read-only queries over `/dev/qseecom_app`; built at
  `~/build/km41-qseecom-probe`.
- Roll back: `boot_b` before this change is `vault/spacewar/boot-history/boot-fp2.img` (`003f118e...`, read back and
  matched).
- Patch 0015 turns the option on (module). Built 2026-12-17 as `boot-fp3.img` (`9afac758...`); the `.config` differs
  from boot-fp2 in that option only. Written to `boot_b` over SSH (dd, direct readback matched), rebooted: system
  `running`, no failed units, `/dev/qseecom_app` present.
- **keymaster64 answers (2026-12-17, boot-fp3).** `lookup keymaster64` → app id 1 (`keymaster`: not found, so ABL's copy
  registers as `keymaster64`). GET_VERSION → status 0, words `4 1 4 558`: TA 4.1, so the new CBOR commands apply, not the
  legacy ones. GET_HMAC_SHARING_PARAMS → status 0, {41: 32 B, 42: 32 B}, as decoded from the stock library.
- **TEE PIN enrolled (2026-12-17, with the owner's go-ahead).** `systemctl start qseecom-secure-storage` (not enabled;
  mounts `persist` rw), then `qseecom-gatekeeper-worker` run directly over pipes: enroll → 58-byte handle, verify →
  69-byte token with our challenge and secure ID, all status 0. Three authenticated RPMB commits, result 0. No HMAC
  sharing step was needed to get a token. The PIN is sent as plain digits, as Denial does.
- State: `/var/lib/qseecom-gatekeeper/enrollment` (handle and SID). RPMB cannot be rolled back.
- `/run/gatekeeper/worker.sock` was deliberately **not** created, so Denial still uses the software PIN.
- Backups: `persist.img` (11:46) was stale: `nt_battery` had changed, the secure files under `data/` had not. The
  copy from right before enrolling is `vault/spacewar/backup/parts/persist-before-tee-pin.img` (`08429350...`).

## Enroll is authorized (2026-12-17, boot-fp3)

`1000:3:108` (enroll) → **status 0**. No finger has been enrolled yet: the test sent postEnroll straight after.

| Attempt | Result |
|---|---|
| Empty token | 1058 INVALID_CHALLENGE |
| Signed token at +0x21, no key step | 1012 GENERIC (the app had no key to check the signature) |
| Key step first, then the same | 0 |

- Key step (stock `CaEntry::startTap`, right after loading the app): over QSEECom send `keymaster64` the words
  `0x205, 2`, 256-byte reply (status, offset 12, length 152); put the whole reply at +0x1c of sensor command
  **1000:10:284**. Opaque to us; never log it. nx809j puts it at +0x20 of a 288-byte packet.
- Full order: 1000:10 key, 1002:9, 1002:0, 1002:1, 1002:2, 1001:0, 1000:0 group, 1000:2 preEnroll (challenge),
  Gatekeeper verify with that challenge, 1000:3 enroll, 1000:4 postEnroll.
- No HMAC sharing (0x220e/0x220f) was needed.
- Tools in `device/spacewar/fingerprint/`: `goodix-probe-spacewar.patch`, `hat-helper.py`, `fp-enroll-auth.sh`,
  `tee-pin.py` (PIN on stdin only). Needs `qseecom-secure-storage` running; stopped again afterwards, `persist` unmounted.
- The probe still exits 1: unloading the app through qcomtee answers service 2. A later run loads it again without trouble.

### Still to do
1. Light under the finger: driver done and tested (patch 0016); position known; `dim_layer` values are missing.
2. ~~The capture/enroll loop with a real finger, then template save and load.~~ Done, see "First enrollment".
3. A spacewar worker for phonewave's helper (stock envelope + QSEECom key step), `sensor.conf`, `fingerprint.json`.
4. Moving the lock screen to the TEE PIN (`gatekeeper=qseecom`, `secure-storage=qseecom` in the tail's `phone.conf`).

## Light under the finger (patch 0016, 2026-12-17)

Our panel's driver is `panel-visionox-rm692e5.c` (node `nothing,rm692e5-spacewar`, fallback `visionox,rm692e5`).
Earlier notes here named `panel-raydium-rm692e5.c`; that one is the Fairphone 5's.

- Stock has **no local lighting commands** for this panel. `msm_drm.ko`
  (`_sde_connector_update_finger_hbm_status` -> `sde_backlight_device_update_status`) replaces the backlight level
  with `qcom,mdss-dsi-bl-hbm-level` = **0xffe** (DCS 0x51, high byte first) for the whole panel while the
  fingerprint flag is set, then writes the normal level back. The seven overlays that carry that level agree.
- So the driver does the same: SET 1 writes 0x0ffe, SET 0 / close / blank / 3000 ms timeout restores the requested
  level. Backlight changes made while lit are applied afterwards. Device name `nothing,rm692e5-spacewar`.
- Since the whole screen brightens, `fingerprint.json` needs a `dim_layer` table (as on ivan) so Denial darkens
  everything around the spot. Its values have to be made for this panel; ivan's are for a 0-2047 range, ours is 0-4095.
- **Sensor position**: centre (540, 2170), radius 94 in panel pixels (1080x2400), so for `fingerprint.json`
  `x` 446, `y` 2076, `width` 188, `height` 188. From LineageOS `android_device_nothing_Spacewar` (commit `02595ff`),
  `properties/vendor.prop`: `persist.vendor.fingerprint.sensor_location=540|2170|94`. A photo of a stock phone's
  lock screen measured by hand gives about (549, 2129), which agrees. Not yet tried against the sensor itself.
- Image: `vault/spacewar/boot-history/boot-fp4.img`, sha256 `473e29db1f32...`. Kernel config same as fp3.
  Rollback: `boot-fp3.img` (`9afac7584f1a...`).
- Flashed to `boot_b` 2026-12-17, readback verified, boots to `running` with no failed units.
- `device/spacewar/fingerprint/fp-light-test.py` (root, screen on) **passes**: the panel reports 4094 while lit and
  2375 (the requested level) after SET 0 and after the 3 s timeout. No panel or DSI errors in the kernel log.
  This is the panel's own readback; the user also saw the
  screen brighten (2026-12-17). Whether the sensor gets enough light is not measured yet.

## Capture chain ready for a finger (2026-12-17)

- Test: `fp-capture-test.py` (root, screen on and unlocked), with `fp-spot.c` (full-screen Wayland page: black, white disc
  at the sensor, reports touches) and the probe's new `G3S_STDIN=1` mode (one step list per line).
- It uses stock's **unlock** path, so no PIN, token or enrollment: 1000:1:48 authenticate (+0x1c group, +0x20 challenge),
  light on, 150 ms, 1002:9 wake, 1002:3:40 capture (+0x1c retry, **+0x20 mode: 1 enroll, 2 unlock**), light off,
  1001:2:156 authImage (+0x24 = 1, +0x55 = 0x02000000), 1000:8:28 cancel. The image stays in the app.
- **Calibration**: without file access authImage answers **1060 INVALID_BASE**. The app reads
  `/mnt/vendor/persist/goodix/` (`cali_data.so`, `caliParamsInfo.so`, `BMatrix.so`, `HLBMatrix.so`, `highflesh.so`,
  `midbase.so`) through listeners 0x0a (stat/remove) and 0x7000 (read/write), over qcomtee `IRegisterListenerCBO`.
  Templates: `/data/vendor_de/0/fpdata/finger_0_N.so` + `_bak`, `auth_token_0.so`.
- phonewave's `goodix-storage.h` rejects GPFS requests above 500 KiB (EINVAL). Stock `libdrmfs` clamps them and reports the
  short count, and the app asks again. **The rejection is dangerous**: after the failed reads the app removed
  `BMatrix.so` and `caliParamsInfo.so` to rebuild them. That happened in our private copy only. Clamped in
  `goodix-storage-cap.h`; a real worker must do the same.
- The app may remove or rewrite calibration, so **never point it at `persist`**. The test uses `/var/lib/goodix-test/files`
  (root, 0700), copied from `persist-before-tee-pin.img`. RPMB is not offered to it.
- With the clamp: all start-up steps 0, no file changed, and authImage without a finger answers **1011 PREPROCESS_FAILED**,
  the sensible answer to an empty picture.

### First finger on the sensor (2026-12-17)

| Case | capture 1002:3 | authImage 1001:2 |
|---|---|---|
| No finger, lit (2 runs) | 0 | 1011 PREPROCESS_FAILED |
| Finger, 3 of 3 touches | 0 | 1004 BAD_PARAMS |

- The answers differ every time, so the sensor sees the finger: position, light and calibration work together.
- Likely reading of 1004: the image passed preprocessing and the comparison then had no templates to compare with. Not
  proven: 1004 also came back once without a finger, while `cali_data.so` could not be read. Enrolling settles it,
  because enrollImage (1001:1) answers with progress.
- Touch to lit 0.1 s or less, light on for 0.25 s, judging about 20 ms. No calibration file changed.
- Next: enroll. Open point: `qseecom-secure-storage` (for the PIN token) and the sensor app's file service may both want
  listeners 0x0a and 0x7000.

## PIN token and calibration together (2026-12-17)

- `qseecom-secure-storage` and the sensor app's file service both need listener **0x7000**, so they run one after the
  other: key step, preEnroll, token, stop the service and unmount `persist`, register our store, sensor and algorithm
  init, group, enroll. The challenge survives the later start-up steps: enroll answers **0**.
- One token costs one authenticated RPMB commit (the PIN failure counter).
- `fp-enroll-test.py --start-only` (root, PIN on stdin) checks all this without a finger. Without the option it enrolls,
  saves (1000:9:36, +0x1c group, +0x20 finger id), reloads the app and compares touches. `fp_common.py` is shared.
- enrollImage 1001:1:48 reply, from the stock loop: +0x20 finger id, +0x28 u16 touches left.
- The calibration originals in `persist/goodix` are intact (all 10 files equal the backup).

## First enrollment (2026-12-17)

- 20 touches, all accepted (19 left after the first), enrollImage about 100 ms each, 23 s in total. Saved with status 0:
  `finger_0_0.so` (409418 B), `finger_extra_info_0_0.so`, their `_bak` copies, `auth_token_0.so`.
- After unloading and reloading the app the print is listed and the enrolled finger matches: 2 of 2, status 0,
  authImage about 70 ms.
- In that run two touches meant for a different finger matched as well, about 1 s after the enrolled one. The
  comparison-only run below did not repeat it, so most likely the enrolled finger was used again.

### Comparison (2026-12-17, `fp-enroll-test.py --compare-only`)

| Touch | authImage |
|---|---|
| Not enrolled, 3 of 3 | **1008 NOT_MATCH** |
| Enrolled, 2 of 2 | **0, match** |
| No finger, 3 of 3 (earlier) | 1011 |

- That is a functional check with a handful of touches, not a measurement of the false-accept rate.
- Stock `onAuthDownEvt` goes by the status alone. The script first also looked for the finger id at +0x2c and so showed the
  two matches as "no match" with a red dot; the 8 bytes there are probably group (0) and id, which puts the id at +0x30
  (to be confirmed on the next touch). The token is at +0x3c (69 bytes).
- 1004 from the very first finger touches is explained: with no print enrolled the app answers 1004, with one 1008 or 0.

## Fingerprint service: the worker (2026-12-17)

Built and tested from `~/build` on the phone, **not installed**. `patches-phonewave/0001-*` (phonewave branch `spacewar`).

- phonewave's `g3s-worker` now has two TEE backends: Trustonic (as before) and QTEE (`g3s-qtee.h`, built as
  `g3s-qtee-worker`). Same commands, this phone's packet sizes, group 0, stock 32-bit envelope, token key step.
- **Who serves 0x7000**: the kernel's qcomtee path does not forward to listeners registered over `/dev/qseecom_app`, so one
  owner for both would need a kernel change. Instead both sides take turns under
  `/var/lib/qseecom-secure-storage/listener.lock`: the worker for single commands, the PIN's storage service while it
  runs. `qseecom-secure-storage` has `StopWhenUnneeded`, so with `gatekeeper=qseecom` and no `secure-storage=qseecom`
  it runs (and `persist` is needed) only during a PIN request.
- The app needs 0x7000 for listing too: without it, it answers status 0 and **no prints**.
- Packets confirmed in the stock code: list 1000:7 count +0x1c, groups +0x20, ids +0x48; remove 1000:6 +0x1c group, +0x20
  id; after a match 1000:12 takes authImage's +0x1c, +0x28 (8 bytes) and the finger id from +0x30.
- Status 1141 is `not_match_not_live`; stock's `onError` treats 1008, 1137 and 1141 alike, as a wrong finger.

| Check (no finger) | Result |
|---|---|
| Session ready | 2.2 to 2.4 s, then kept |
| List | finds the print, about 95 ms |
| PIN storage service starting beside the idle worker | 33 to 36 ms |
| Both want 0x7000 | the later one waits, then works (both orders) |
| 40 lists | no memory growth |
| Delete | 227 ms, print and backups gone |
| Verify on an empty sensor | never a match (9 of 9), 0.33 to 0.43 s including 150 ms of light settling |
| Host tests, Trustonic and NX809J programs | pass / still build |

For these checks the storage service ran with `persist` mounted read-only, so nothing in secure storage changed.

- **Not tested yet**: enrolling through the worker, the installed units, Denial's light request.
- Settings for the boot image tail wait in `device/spacewar/tail/` (since boot-fp5).


### Touches through the worker (2026-12-17, `fp-worker-test.py`)

| Touch | Result | Light on to answer |
|---|---|---|
| Not enrolled, 4 of 4 | 1008, no match | 365 to 407 ms |
| Enrolled, first two | match | 329 and 342 ms |
| Last one, not enrolled (confirmed by the user) | 1008, no match | 384 ms |

- So all 7 answers were right: 5 of 5 other fingers refused, 2 of 2 enrolled touches matched. A functional check, not a
  false-accept or false-reject rate; `fp-worker-test.py --same` compares ten enrolled touches if that is ever needed.
- The worker now logs the status of the update the app makes after a match (1000:12).

## Dimming around the bright spot (2026-12-17)

- The sensor light raises the whole panel to DBV 4094, so Denial draws a dark layer over the rest (`dim_layer`, pairs of
  raw brightness and alpha). The stock kernel has no table; stock Android computes it from the panel's curve.
- Curve: `screenBrightnessMap` in the stock `displayconfig/display_id_4630946480328692354.xml`, 2 nits at 0 to 672 nits at
  0.99976 (4094). Its last point, 1018 nits at 1.0 (4095), is another mode and not used.
- alpha = 255 * (1 - (nits(b) / 672)^(1/2.2)). 23 points; interpolating between them is at most 2.7 % off in brightness.
- **Calculated, not yet seen on the panel**: how even the dimming looks has to be judged by eye once Denial uses it.

## Install, prepared (2026-12-17): nothing installed or flashed yet

- `vault/spacewar/boot-history/boot-fp5.img`, sha256 `cc45a6bc08c2...`: kernel, ramdisk and header identical to boot-fp4; the
  tail gains only `fingerprint/sensor.conf`, `denial/fingerprint.json` and `firmware/goodix/goodixfp64.elf`.
  Way back: `boot-fp4.img` (`473e29db1f32...`).
- Package `device/spacewar/pkgs/fingerprint-spacewar`, built on the phone with `tools/build-fingerprint-pkg.sh`. Adds files
  only (worker, its unit, a drop-in for `qseecom-secure-storage`); `pacman -R` undoes it.
- **Do not just turn on `qseecom-gatekeeper.socket`.** Denial prefers it at once, but `~/.local/state/denial/lock-pin` holds
  the software provider's handle and Denial does not convert such a record: the hardware worker refuses it (ESTALE) and
  every PIN fails. The switch must back up the record, write one with the secure ID and handle from
  `/var/lib/qseecom-gatekeeper/enrollment`, start the socket, test with `deniald --lock-pin` (`check`), and undo all of
  it if the answer is not `confirmed`.
- Turn the socket on with `systemctl enable`, not `gatekeeper=qseecom` in the tail, so that going back to an older boot image
  cannot separate the PIN service from its record.
- Order: package, boot-fp5 and reboot, check the session and fprintd, PIN switch, enroll in Settings.

### Steps (each needs the owner's OK; not done yet)

1. Phone: `pacman -U fingerprint-spacewar-1-1-aarch64.pkg.tar.xz`. Undo: `pacman -R fingerprint-spacewar`.
2. Phone: `device/spacewar/write-boot.sh boot-fp5.img <fp5 hash> <fp4 hash>`, which restarts. Undo: the same script with
   `boot-fp4.img` and the two hashes swapped, or `fastboot flash boot_b boot-fp4.img`.
3. Check `g3s-qtee-resident`, `fprintd-list`, `/etc/denial/fingerprint.json`, and that the software PIN still unlocks.
4. `pin-switch.py to-hardware` (PIN on stdin). Undo over SSH: `pin-switch.py undo`.
5. Enroll in Denial's Settings; unlock, wrong fingers, dimming by eye.

`device/spacewar/fingerprint/pin-switch.py` proves the PIN to the software provider and to the TEE first, saves the record in
`/var/lib/spacewar-pin`, arms a three-minute undo timer, switches, asks `deniald --lock-pin check`, and enables the socket only
after `confirmed`; any failure undoes it. If the PIN is changed later, undo brings the old PIN back.

Checked 2026-12-17: `test-pin-switch.py` on the PC (the switch, undo, and eight failures, all undone); on the phone `status` and
`check` (software, `confirmed`), and the generator with the new tail: no units without the package, only
`g3s-qtee-resident.service` with it; no file conflicts. Not run on the phone yet: the TEE check through systemd, the switch.

### Installed (2026-12-17): package and boot-fp5

- Steps 1 to 3 done with the owner's OK. `boot_b` is boot-fp5 (`cc45a6bc08c2...`, read back); software PIN `confirmed` after the restart.
- The worker did not start at boot: `phonewave-fingerprint-calibration` ran before udev had named `persist`, failed, and took
  the worker with it. Package release 2 orders it after the partition's device unit. Started by hand since: session ready in
  2.0 s, fprintd active. **Not yet proven across a restart.**
- Step 4 done the same day with the owner's OK: `pin-switch.py to-hardware` succeeded, `deniald --lock-pin check` answers `confirmed` through the TEE, status says
  `fingerprint_authorization: true`, the undo timer is gone, the socket is enabled. The storage service starts for each PIN request and stops after
  it, with the fingerprint worker running beside it. Undo: `/var/lib/spacewar-pin/pin-switch.py undo` as root.
- **Step 5: the owner enrolled a finger in Denial's Settings and unlocks the phone with it (2026-12-17).** 20 touches in 19 s, first try.
  After it: match (373 ms touch to result), two touches rejected (1008; 468 and 473 ms), match (391 ms). Denial lit the sensor and
  dimmed the rest on each touch logged (`dim_alpha=141`). Worker never restarted, no failed units.
- **Restarted 2026-12-17: the worker starts by itself** (session ready 2.9 s after its start), the PIN is `confirmed` through the TEE, no
  failed units. The calibration step was skipped, since its copy already exists, so the order fix of package release 2 is still
  unproven; it matters only on a first install.
- Not yet: unlocking with the screen off, dimming judged by eye, the old test print and `/var/lib/goodix-test` removed.
