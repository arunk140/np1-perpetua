#!/bin/sh
# Run as root: hwdump.sh TAG — hardware (cache_bypass) registers of the TX macro, the WCD938x TX CSR and the TX SoundWire master, plus voice controls.
o=/var/tmp/hw-$1; mkdir -p $o; R=/sys/kernel/debug/regmap
for dev in 3220000.codec 3370000.codec 3200000.codec; do echo "$dev $(cat /sys/bus/platform/devices/$dev/power/runtime_status)"; done > $o/status
for m in 3220000.codec-tx_macro $(ls $R | grep wcd938x_csr | head -1); do
  echo Y > $R/$m/cache_bypass; cat $R/$m/registers > $o/$m.hw; echo N > $R/$m/cache_bypass
done
cat /sys/kernel/debug/soundwire/master-3-0/qualcomm-sdw/qualcomm-registers > $o/swr3.hw 2>/dev/null
for c in "VoiceMMode1 Capture Switch" "VoiceMMode1 TX Mute" "VoiceMMode1 RX Mute" "VoiceMMode1 TX Topology" "TX0 MODE" "ADC1 Volume" "TX_DEC0 Volume"; do echo "$c: $(amixer -c0 cget "name=$c" | grep ': values' | sed 's/.*values=//')"; done > $o/controls
echo "dumped $o: $(cat $o/status | tr '\n' ' ')"
