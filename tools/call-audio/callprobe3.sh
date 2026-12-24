#!/bin/sh
# Run as root. During the next call, without opening any PCM: who holds the capture PCMs, their states, the routing.
out=/var/tmp/callprobe3.txt; : > $out
since=$(date +%s)
until journalctl --no-pager -t callaudio --since "@$since" | grep -q "call audio on,"; do
  # also note anyone opening the mic PCM before the call
  sleep 1
done
t0=$(date +%s)
while [ $(( $(date +%s) - t0 )) -lt 45 ]; do
  {
    printf "%s " "$(date +%T)"
    for n in 1 2; do
      for d in c p; do f=/dev/snd/pcmC0D$n$d; printf "[D$n$d: %s | %s] " "$(fuser $f 2>/dev/null | xargs -r -n1 sh -c 'cat /proc/$0/comm' | tr '\n' ,)" "$(head -1 /proc/asound/card0/pcm$n$d/sub0/status)"; done
    done
    printf "[VoiceTX=%s] " "$(amixer -c0 cget 'name=VoiceMMode1 Capture Mixer TX_CODEC_DMA_TX_3' | grep ': values' | sed 's/.*values=//')"
    printf "[MM2 mix=%s] " "$(amixer -c0 cget 'name=MultiMedia2 Mixer TX_CODEC_DMA_TX_3' | grep ': values' | sed 's/.*values=//')"
    echo
    journalctl --no-pager -t callaudio --since "@$since" | tail -1 | cut -c17-
  } >> $out 2>&1
  sleep 2
done
dmesg | tail -5 >> $out; echo done >> $out
