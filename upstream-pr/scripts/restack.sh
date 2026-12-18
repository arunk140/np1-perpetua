#!/bin/bash
# Rebuild the spacewar series in the order .github/CONTRIBUTING.md asks for.
set -euo pipefail
cd /tmp/claude-1000/s/187964041394/scratchpad/pr-prep/tree
R=spacewar-rebased
NEW=/tmp/claude-1000/s/187964041394/scratchpad/pr-prep/new
AI='Assisted-by: Claude:claude-opus-5-5'
DTS=arch/arm64/boot/dts/qcom/sm7325-nothing-spacewar.dts

git checkout -q -B spacewar-upstream origin/perpetua/v7.3

# commit AUTHOR_OF MESSAGE (stdin is the message body after the subject)
commit() {
	local from=$1; shift
	local subject=$1; shift
	local body; body=$(cat)
	GIT_AUTHOR_NAME="$(git log -1 --format=%an $from)" \
	GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae $from)" \
	GIT_AUTHOR_DATE="$(git log -1 --format=%ad --date=raw $from)" \
	git commit -q -m "$subject" -m "$body"
}
# pick COMMIT: cherry-pick it, with the AI trailer in this tree's form
pick() {
	git cherry-pick "$1" >/dev/null
	git log -1 --format=%B | sed "s/^Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\$/$AI/" |
		git commit -q --amend -F -
}
maint() { python3 /tmp/claude-1000/s/187964041394/scratchpad/pr-prep/scripts/maint.py "$@"; git add MAINTAINERS; }
FT='FOCALTECH FT3680 TOUCHSCREEN DRIVER'
AW='AWINIC AW21018 LED DRIVER'
NP='NOTHING PHONE (1) PLATFORM SUPPORT'
# take COMMIT PATHS...: apply the changes COMMIT made to PATHS
take() {
	local c=$1; shift
	git diff "$c~1" "$c" -- "$@" | git apply --index
}

# --- bindings and drivers ---------------------------------------------------
cp "$NEW/focaltech,ft3680.yaml" Documentation/devicetree/bindings/input/touchscreen/
git add Documentation/devicetree/bindings/input/touchscreen/focaltech,ft3680.yaml
maint "$FT" 'L:linux-input@vger.kernel.org' 'S:Odd Fixes' 'F:Documentation/devicetree/bindings/input/touchscreen/focaltech,ft3680.yaml'
commit $R~13 "dt-bindings: input: touchscreen: document the FocalTech FT3680" <<MSG
The FT3680 is a flashless SPI touchscreen controller: after every reset
its boot ROM waits for the host to load the application into RAM. The
Nothing Phone (1) uses it.

$AI
MSG

take $R~13 drivers/input/touchscreen
maint "$FT" 'F:drivers/input/touchscreen/focaltech-ft3680.c'
commit $R~13 "Input: add FocalTech FT3680 SPI touchscreen driver" <<MSG
The FT3680 in the Nothing Phone (1) is flashless: after every reset the
boot ROM waits for the host to load the application into RAM. The driver
does that from firmware-name, checks the RAM checksum, starts it and
reports up to ten contacts. It follows the panel: the chip is held in
reset while the panel is off and loaded again when it comes back.

$AI
MSG

python3 - <<'PY'
p='Documentation/devicetree/bindings/sound/qcom,sm8250.yaml'
s=open(p).read()
old="          - google,barbet-sndcard\n"
assert old in s
s=s.replace(old, old+"          - nothing,spacewar-sndcard\n",1)
open(p,'w').write(s)
PY
git add Documentation/devicetree/bindings/sound/qcom,sm8250.yaml
commit $R~12 "ASoC: dt-bindings: qcom,sm8250: add the Nothing Phone (1) sound card" <<MSG
The Nothing Phone (1) (SM7325) uses the sm8250 machine driver.

$AI
MSG

take $R~12 sound/soc/qcom/sm8250.c
commit $R~12 "ASoC: qcom: sm8250: add the Nothing Phone (1) sound card" <<MSG
Match nothing,spacewar-sndcard with the driver name sm7325, for the UCM
configuration of the SM7325 Nothing Phone (1).

$AI
MSG

pick $R~11   # lpass-tx-macro, D.R.racer, unchanged

pick $R~15   # rm692e5 DSC Table E-5
pick $R~3    # rm692e5 fingerprint illumination
git commit -q --amend -F /tmp/claude-1000/s/187964041394/scratchpad/pr-prep/scripts/fp-msg.txt
pick $R~7    # fsa4480 retry

take $R~5 drivers/tee
commit $R~5 "tee: qcomtee: optionally allocate shared memory below 4 GiB" <<MSG
Legacy QSEECom applications reached through IQSEEComCompatApp can take
their shared buffer's address as 32 bits, as Android's
QSEECom_send_modified_cmd patches it. The Nothing Phone (1)'s goodixfp64
rejects the 64-bit form (the address overwrites the size that follows),
and the 32-bit form fails while the buffer lies above 4 GiB.

With CONFIG_QCOMTEE_SHM_BELOW_4G, ordinary shared memory comes from
ZONE_DMA32 first, falling back to any memory.

$AI
MSG

cp "$NEW/goodix,g3s.yaml" Documentation/devicetree/bindings/misc/
git add Documentation/devicetree/bindings/misc/goodix,g3s.yaml
commit $R~6 "dt-bindings: misc: document the Goodix G3S fingerprint platform control" <<MSG
tee-fp matches goodix,g3s, which the OnePlus Nord CE 2 5G and the
Nothing Phone (1) use for their optical sensors, but no binding
described it. Document it like goodix,gum5228, with the optional SPI
controller clock the OnePlus Nord CE 2 5G lists.

$AI
MSG

# --- the board's device tree ------------------------------------------------
take $R~18 $DTS
commit $R~18 "arm64: dts: qcom: sm7325-nothing-spacewar: boot arguments and fdt-handoff" <<MSG
Give /chosen the boot arguments and the fdt-handoff node that lets the
built-in tree replace the bootloader's: it picks a qcom,yupik tree from
vendor_boot, applies a dtbo overlay and passes the vendor_boot ramdisk
followed by the boot one. The phone launched with Android 12 and has no
init_boot partition, so the ramdisk is kept, and so is the slot suffix.

$AI
MSG

for i in 17 14; do pick $R~$i; done  # USB peripheral, DSPs

take $R~13 $DTS
commit $R~13 "arm64: dts: qcom: sm7325-nothing-spacewar: FocalTech FT3680 touchscreen" <<MSG
The touchscreen is an FT3680 on spi13: IRQ GPIO 81, reset GPIO 105, and
L3C/L8C fixed at 3.008 V / 1.8 V. L3C at 3.3 V, as the vendor driver
asks, froze the boot once; 3.008 V lies in Yupik's stock range of
2.8-3.54 V and works.

$AI
MSG

take $R~12 $DTS
commit $R~12 "arm64: dts: qcom: sm7325-nothing-spacewar: speakers on the two TFA9873 amplifiers" <<MSG
The earpiece (0x34) and the bottom speaker (0x35) are TFA9873s on i2c2,
fed over the primary MI2S, data line 1, as stock does. GPIO 101 is their
shared reset; stock lists it on 0x34 only. The card is the sm8250
machine driver's, as nothing,spacewar-sndcard (driver name sm7325), with
the MultiMedia1 front end and the MI2S pins at stock's 8 mA.

Also correct the L3C comment: Yupik's stock range is 2.8-3.54 V, so
3.008 V is a value that works, not stock's.

$AI
MSG

take $R~10 $DTS
commit $R~10 "arm64: dts: qcom: sm7325-nothing-spacewar: microphones on the WCD9385" <<MSG
WCD9385 codec (reset GPIO 83, L18B rxtx/io, L17B buck, BOB mic bias at
stock's 2.75/2.70/2.75/2.75 V, no us-euro switch: GPIO 81 is the touch
interrupt), LPASS RX/TX/VA macros on the ADSP's q6afe clocks (the RX macro
on the TX core clocks, as qcs6490-audioreach.dtsi), SoundWire swr0/swr1 and
a WCD capture link on TX_CODEC_DMA_TX_3 into MultiMedia2.

AMIC1 is the bottom mic and AMIC3 the top one.

$AI
MSG

take $R~9 $DTS
commit $R~9 "arm64: dts: qcom: sm7325-nothing-spacewar: route WCD ADC3/ADC4 to SWR_DMIC0/1" <<MSG
The TX macro is LPASS v9.4 but driven with v9 data: the WCD9385's second
TX port (ADC3/ADC4) arrives on the mux inputs v9 names SWR_DMIC0/1, as
stock's SWR_MIC4/5. AMIC5 on ADC4 is the second top microphone; AMIC4 is
not wired.

$AI
MSG

take $R~8 $DTS
commit $R~8 "arm64: dts: qcom: sm7325-nothing-spacewar: front (IMX471) and ultra-wide (S5KJN1) cameras" <<MSG
CAMSS with CSIPHY 0 for the front IMX471 on cci0 (MCLK0 at 19.2 MHz, reset
GPIO 20) and CSIPHY 2 for the ultra-wide S5KJN1 on cci1 (MCLK2 at 24 MHz,
the only rate its driver takes; reset GPIO 77), pins and supplies as
stock. The main IMX766 (C-PHY) has no driver yet.

$AI
MSG

take $R~6 $DTS
commit $R~6 "arm64: dts: qcom: sm7325-nothing-spacewar: fingerprint sensor control" <<MSG
The Goodix optical sensor's SPI bus belongs to QTEE. Describe its power
switch (GPIO 2), reset (61) and interrupt (34) from stock's goodix_fp node
for tee-fp.

$AI
MSG

# --- configuration -----------------------------------------------------------
take $R~18 arch/arm64/configs/sm7325.config
take $R~16 arch/arm64/configs/sm7325.config
maint "$NP" 'L:devicetree@vger.kernel.org' 'L:linux-arm-msm@vger.kernel.org' 'S:Odd Fixes' "F:$DTS" 'F:arch/arm64/configs/sm7325.config'
commit $R~18 "arm64: configs: sm7325: add the SM7325 fragment" <<MSG
SM7325 (Yupik, Snapdragon 778G/778G+) is an SC7280 family SoC. Build in
its clocks, pinctrl and interconnects, the display and GPU clock
controllers, UFS and USB for the root filesystem and the rescue link, the
watchdog the bootloader leaves running, and the DSI PHY reference
regulator, without which msm_dsi defers forever and the panel never
lights.

$AI
MSG

mkdir -p devices/spacewar
git show $R:devices/spacewar/device > devices/spacewar/device
cat > devices/spacewar/dt-schema.known <<'KNOWN'
# Findings of dt-validate that this device accepts for now; devices/check
# fails on any other. Written by devices/check --record-dt-schema.
# Generic chosen.yaml does not allow the fdt-handoff child that this tree
# needs; arm/fdt-handoff.yaml describes it.
chosen: 'fdt-handoff' does not match any of the regexes: '^framebuffer', '^pinctrl-[0-9]+$'
KNOWN
git show $R:devices/spacewar/kernel.config | sed '/^# Vibration:/,$d' > devices/spacewar/kernel.config
# drop the blank line the cut leaves at the end
sed -i -e :a -e '/^\n*$/{$d;N;ba' -e '}' devices/spacewar/kernel.config
git add devices/spacewar
maint "$NP" 'F:devices/spacewar/'
commit $R~18 "devices: spacewar: add the Nothing Phone (1)" <<MSG
Register the Nothing Phone (1) (SM7325, android-gki boot chain) and its
fragment: the panel, SPI and overlayfs built in for the boot userspace,
the FSA4480 Type-C mux, the FT3680 touchscreen, the TFA9873 speaker
amplifiers, the front and ultra-wide camera sensors with camcc built in
(as a module it registered the Titan GDSC after the deferred-probe
timeout and both CCIs failed with -110), tee-fp for the fingerprint
sensor, qcomtee shared memory below 4 GiB for its legacy QSEECom
application and the QSEECOM userspace bridge for keymaster64
(Gatekeeper), which this phone's QTEE 5.11 offers only as a legacy
QSEECOM application.

$AI
MSG


# --- held back: not yet tested on the phone ---------------------------------
git checkout -q -B spacewar-haptics-glyph spacewar-upstream
pick $R~2    # haptics FF_RUMBLE

cp "$NEW/awinic,aw21018.yaml" Documentation/devicetree/bindings/leds/
git add Documentation/devicetree/bindings/leds/awinic,aw21018.yaml
maint "$AW" 'L:linux-leds@vger.kernel.org' 'S:Odd Fixes' 'F:Documentation/devicetree/bindings/leds/awinic,aw21018.yaml'
commit $R~1 "dt-bindings: leds: document the Awinic AW21018" <<MSG
An I2C LED driver with 18 constant-current channels, 12-bit PWM each.
The Nothing Phone (1) drives its Glyph lights with it.

$AI
MSG

pick $R~1    # leds-aw21018
maint "$AW" 'F:drivers/leds/leds-aw21018.c'
git commit -q --amend --no-edit
take $R $DTS
commit $R "arm64: dts: qcom: sm7325-nothing-spacewar: haptics and Glyph lights" <<MSG
Enable the PM7325B haptics block with the stock LRA's peak voltage
(sqrt(2) x 1.27 V RMS) and its 5880 us resonance period, and describe
the AW21018 that drives the Glyph lights, powered through GPIO 18.

$AI
MSG
git show $R:devices/spacewar/kernel.config > devices/spacewar/kernel.config
git add devices/spacewar/kernel.config
commit $R "devices: spacewar: haptics and Glyph lights" <<MSG
Build the PM8350B (PM7325B) haptics driver and the AW21018 LED driver as
modules.

$AI
MSG

# the trees must end where the device branch ended
git diff --stat $R spacewar-haptics-glyph -- . ':!Documentation/devicetree/bindings'
