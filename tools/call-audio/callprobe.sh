#!/bin/sh
# Run as root. Waits for callaudio's "call audio on", then records what reaches the
# mic port (TX_CODEC_DMA_TX_3 via MultiMedia2) and dumps the TX path state.
out=/var/tmp/callprobe.txt; : > $out
since=$(date +%s)
while :; do
  journalctl --no-pager -t callaudio --since "@$since" | grep -q "call audio on" && break
  sleep 1
done
sleep 4
{
  echo "== $(date) call on"
  for c in "VoiceMMode1 Capture Mixer TX_CODEC_DMA_TX_3" "PRI_MI2S_RX Voice Mixer VoiceMMode1" "MultiMedia2 Mixer TX_CODEC_DMA_TX_3" \
           "TX DEC0 MUX" "TX DEC1 MUX" "TX SMIC MUX0" "TX SMIC MUX1" "TX_AIF1_CAP Mixer DEC0" "TX_AIF1_CAP Mixer DEC1" \
           "ADC1 Switch" "ADC1_MIXER Switch" "VoiceMMode1 Capture Switch" "VoiceMMode1 TX Mute"; do
    printf "%s: %s\n" "$c" "$(amixer -c0 cget "name=$c" | grep ": values" | sed 's/.*values=//')"
  done
  echo "== DAPM widgets on"
  d=/sys/kernel/debug/asoc/Phone1
  grep -l ": On" $d/dapm/* $d/*/dapm/* 2>/dev/null | sed "s#$d/##" | tr '\n' ' '; echo
  echo "== pcm status"
  for f in /proc/asound/card0/pcm*/sub0/status; do echo "$f: $(tr '\n' ' ' < $f | cut -c1-120)"; done
  echo "== record 3 s from hw:0,1 (2 ch)"
  arecord -D hw:0,1 -f S16_LE -r 48000 -c 2 -d 3 /var/tmp/callprobe.wav 2>&1 | tail -2
  python3 - <<'PY'
import wave,struct,math
w=wave.open('/var/tmp/callprobe.wav'); n=w.getnframes(); d=w.readframes(n)
s=struct.unpack('<%dh'%(len(d)//2),d)
for ch in (0,1):
    x=s[ch::2]; nz=sum(1 for v in x if v); r=math.sqrt(sum(v*v for v in x)/max(1,len(x)))
    print('ch%d: frames %d nonzero %d peak %d rms %.1f dBFS'%(ch,len(x),nz,max(map(abs,x)) if x else 0,20*math.log10(r/32768) if r else -999))
PY
  echo "== dmesg since call"
  dmesg | tail -25
} >> $out 2>&1
echo done >> $out
