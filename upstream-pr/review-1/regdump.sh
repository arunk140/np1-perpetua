#!/bin/sh
# As the desktop user, with sudo cached: regdump.sh TAG
# Records 6 s and, while the stream holds the clocks, dumps hardware (cache_bypass) and cached
# values of the TX macro, plus the WCD938x TX CSR regmap and the TX SoundWire master.
tag=$1; o=/var/tmp/regdump-$tag; mkdir -p $o
export XDG_RUNTIME_DIR=/run/user/1000
timeout 6 pw-record --format s16 --rate 48000 --channels 1 $o/rec.wav 2>/dev/null &
sleep 2
R=/sys/kernel/debug/regmap
for dev in 3220000.codec 3370000.codec 3200000.codec; do
  echo "$dev $(cat /sys/bus/platform/devices/$dev/power/runtime_status)"
done | tee $o/status
if [ "$(cat /sys/bus/platform/devices/3220000.codec/power/runtime_status)" != active ]; then
  echo "TX macro not active, not reading"; wait; exit 1
fi
for m in 3220000.codec-tx_macro sdw:3:0:0217:010d:00:3-wcd938x_csr; do
  echo "$SUDO_PW" | sudo -S -p "" sh -c "cat $R/$m/registers" > $o/$m.cache
  echo "$SUDO_PW" | sudo -S -p "" sh -c "echo Y > $R/$m/cache_bypass; cat $R/$m/registers; echo N > $R/$m/cache_bypass" > $o/$m.hw
done
echo "$SUDO_PW" | sudo -S -p "" cat /sys/kernel/debug/soundwire/master-3-0/qualcomm-sdw/qualcomm-registers > $o/swr3.hw
wait
python3 - $o/rec.wav <<'P'
import sys,wave,struct
w=wave.open(sys.argv[1]);d=w.readframes(w.getnframes());s=struct.unpack('<%dh'%(len(d)//2),d)
print("recording: %d samples, nonzero %d, peak %d"%(len(s),sum(1 for x in s if x),max(map(abs,s)) if s else 0))
P
for m in 3220000.codec-tx_macro sdw:3:0:0217:010d:00:3-wcd938x_csr; do
  echo "== $m: cache vs hardware"; diff $o/$m.cache $o/$m.hw | grep "^[<>]" | head -40
done
