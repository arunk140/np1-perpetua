#!/bin/sh
# One line every 2 s while charging: what the charger offers, what the phone
# takes and what reaches the battery. Reads only. charge-log.sh [SECONDS]
end=$(( $(date +%s) + ${1:-300} )); p=/sys/class/power_supply
r() { cat "$1" 2>/dev/null || echo 0; }
while [ "$(date +%s)" -lt "$end" ]; do
	v=$(r $p/qcom-battmgr-bat/voltage_now) i=$(r $p/qcom-battmgr-bat/current_now)
	uv=$(r $p/qcom-battmgr-usb/voltage_now) ui=$(r $p/qcom-battmgr-usb/current_now)
	u=$(ls -d $p/ucsi-source-psy-* 2>/dev/null | head -1)
	echo "$(date +%T) $(r $p/qcom-battmgr-bat/capacity)% battery $((v / 1000 * (i / 1000) / 1000)) mW, usb $((uv / 1000)) mV $((ui / 1000)) mA, offer $(($(r "$u"/voltage_max) / 1000)) mV $(($(r "$u"/current_max) / 1000)) mA, $(r $p/qcom-battmgr-usb/usb_type), typec $(r /sys/class/typec/port0/power_operation_mode)"
	sleep 2
done
