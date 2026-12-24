#!/bin/sh
# Run as root. Trace the next call's first 15 s: control changes, DAPM power events, the TX bus DP1 mask.
o=/var/tmp/calltrace; rm -rf $o; mkdir -p $o
T=/sys/kernel/tracing; [ -d $T/events ] || T=/sys/kernel/debug/tracing
echo 0 > $T/tracing_on; echo > $T/trace; echo 8192 > $T/buffer_size_kb
for e in asoc/snd_soc_dapm_widget_power asoc/snd_soc_dapm_start asoc/snd_soc_dapm_done asoc/snd_soc_bias_level_start; do
  [ -e $T/events/$e/enable ] && echo 1 > $T/events/$e/enable || echo "no $e" >> $o/notes
done
since=$(date +%s)
alsactl monitor hw:0 > $o/controls.txt 2>&1 & M=$!
echo 1 > $T/tracing_on
# keep the trace short of noise until the call: restart it at call start
until journalctl --no-pager -t callaudio --since "@$since" | grep -q "call audio on,"; do sleep 0.2; echo > $T/trace; : > $o/controls.txt; done
date +%T.%N > $o/start
i=0; while [ $i -lt 60 ]; do
  printf "%s %s\n" "$(date +%T.%N | cut -c1-12)" "$(awk '$1=="0x1124:"{print $2}' /sys/kernel/debug/soundwire/master-3-0/qualcomm-sdw/qualcomm-registers)" >> $o/mask.txt
  sleep 0.25; i=$((i+1))
done
echo 0 > $T/tracing_on; cat $T/trace > $o/trace.txt; kill $M
journalctl --no-pager -t callaudio --since "@$since" > $o/callaudio.txt
echo done > $o/done
