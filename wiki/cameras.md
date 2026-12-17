# Cameras

Since `boot-cam1.img` (sha256 20357575…), kernel patch 0011.

| Camera | Sensor | Bus | CSI | MCLK | Reset | Driver | State |
|---|---|---|---|---|---|---|---|
| Front | Sony IMX471 @ 0x1a | cci0 master 0 (i2c-16) | CSIPHY 0, D-PHY 4 lanes | MCLK0, GPIO 64, 19.2 MHz | GPIO 20 | `imx471` | **works**, 1928×1088 raw frames and in the camera app |
| Ultra-wide | Samsung S5KJN1 @ 0x2d | cci1 master 0 (i2c-18) | CSIPHY 2, D-PHY 4 lanes | MCLK2, GPIO 66, 24 MHz (stock 19.2; driver needs 24) | GPIO 77 | `s5kjn1` | **works**, 4080×3072 (confirmed in the Denial camera app) |
| Main | Sony IMX766 @ 0x10 | cci1 master 1 | CSIPHY 3, **C-PHY** | MCLK3, GPIO 67 | GPIO 78 | none | not started |

Supplies are the fixed regulators upstream already had (front: vana GPIO 43, vdig GPIO 35;
ultra-wide: vana GPIO 68, vdig GPIO 50; shared vio GPIO 49), matching stock's `dtbo11` sensor nodes.
EEPROMs: 16-0051 (ultra-wide), 17-0050 (main), 18-0052 (front).

## CCI probe failure (fixed)

Both CCIs failed at boot with "deferred probe timeout, ignoring dependency" then -110: the camcc
module registered `CAM_CC_TITAN_TOP_GDSC` after the 21 s deferred-probe deadline, so the power-domain
lookup gave up. `CONFIG_SC_CAMCC_7280=y` fixes it (a later manual bind also worked).

## Raw capture

`~/camtest.sh front|uw` on the phone (run as root: the media device is not writable by the user):
sensor → csiphyN → csid0 → vfe0_rdi0 → `/dev/video2`, packed RAW10 (`pRAA`/`pgAA`, 5 bytes per 4
pixels; strides 2416 and 5104). Black level is about 64.

The Denial camera app uses its own `braun` camera service (not libcamera; WirePlumber notes that the
libcamera SPA plugin is missing) and worked on the first try.
