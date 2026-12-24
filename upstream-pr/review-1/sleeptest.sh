#!/bin/sh
# Run as root on the phone: sleeptest.sh TAG DELAY SECONDS
tag=$1; delay=$2; secs=$3; out=/var/tmp/sleeptest-$tag.log
q=/sys/kernel/debug/qcom_stats
snap() { echo "== $1 $(date +%s)"; for f in adsp adsp_island cdsp cxsd aosd ddr modem wpss; do printf '%s ' $f; tr '\n' ' ' < $q/$f; echo; done; cat /sys/kernel/debug/qcom_stats/ddr_stats; }
{
  uname -v; sleep "$delay"
  snap before
  echo s2idle > /sys/power/mem_sleep
  t0=$(date +%s); rtcwake -m mem -s "$secs"; t1=$(date +%s)
  echo deep > /sys/power/mem_sleep
  echo "slept $((t1 - t0)) s"
  snap after
  dmesg | sed -n '/PM: suspend entry/,/PM: suspend exit/p' | tail -25
} > "$out" 2>&1
