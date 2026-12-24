#!/bin/sh
# Run as root. From callaudio's "call audio on": every ~2 s for 40 s, the mic port level and key controls.
out=/var/tmp/callprobe2.txt; : > $out
since=$(date +%s)
until journalctl --no-pager -t callaudio --since "@$since" | grep -q "call audio on,"; do sleep 1; done
t0=$(date +%s)
while [ $(( $(date +%s) - t0 )) -lt 50 ]; do
  {
    printf "%s " "$(date +%T)"
    for c in "VoiceMMode1 Capture Mixer TX_CODEC_DMA_TX_3" "TX SMIC MUX0" "TX SMIC MUX1" "TX_AIF1_CAP Mixer DEC0" "TX_AIF1_CAP Mixer DEC1" "ADC1 Switch" "ADC2 Switch" "Speaker Output Switch" "Earpiece Total Gain Volume"; do
      printf "[%s=%s] " "$(echo $c | sed 's/VoiceMMode1 Capture Mixer TX_CODEC_DMA_TX_3/VoiceTX/;s/ Switch//;s/TX_AIF1_CAP Mixer //;s/ Output//;s/Earpiece Total Gain Volume/EarGain/')" "$(amixer -c0 cget "name=$c" | grep ": values" | sed 's/.*values=//')"
    done
    a0=$(python3 /var/tmp/devmem.py 0d0 | awk '{print $NF}'); a1=$(python3 /var/tmp/devmem.py 0d4 | awk '{print $NF}')
    printf "[AMIC0=%s AMIC1=%s] " $a0 $a1
    if [ $(( $(date +%s) - t0 )) -ge 8 ] && [ -z "$fixed" ] && [ "$a0" != 0x00000000 -o "$a1" != 0x00000000 ]; then
      python3 /var/tmp/devmem.py 0d0 0 >/dev/null; python3 /var/tmp/devmem.py 0d4 0 >/dev/null; fixed=1; printf "[WROTE AMIC 0] "
    fi
    arecord -q -D hw:0,1 -f S16_LE -r 48000 -c 2 -d 1 /var/tmp/p.wav 2>&1 | tr '\n' ' '
    python3 -c "
import wave,struct,math
w=wave.open('/var/tmp/p.wav');d=w.readframes(w.getnframes());s=struct.unpack('<%dh'%(len(d)//2),d)
for ch in (0,1):
  x=s[ch::2];r=math.sqrt(sum(v*v for v in x)/max(1,len(x)))
  print('ch%d %.1f'%(ch,20*math.log10(r/32768) if r else -999),end='  ')
print()"
    journalctl --no-pager -t callaudio --since "@$since" | tail -1 | cut -c17-
  } >> $out 2>&1
  sleep 1
done
dmesg | tail -8 >> $out; echo done >> $out
