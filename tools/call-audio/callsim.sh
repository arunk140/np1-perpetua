#!/bin/sh
# Run as root, no call active: what callaudio does at a call's start. From HiFi (Mic1), switch to the Voice
# Call profile and at once try to hold the voice PCM 5 x 100 ms; then the TX bus mask and the mic port level.
fuser /dev/snd/pcmC0D2c /dev/snd/pcmC0D2p >/dev/null 2>&1 && { echo "voice PCM in use (a call?): not running"; exit 1; }
U="su arun -c"; X="XDG_RUNTIME_DIR=/run/user/1000"
dev=$($U "$X wpctl status" | grep -A3 "Devices:" | grep -o "[0-9]\+\." | head -1 | tr -d .)
vidx=$($U "$X pw-cli enum-params $dev EnumProfile" | awk '/Int /{i=$2} /String "Voice Call \(Earpiece/{print i; exit}')
hifi=$($U "$X pw-cli enum-params $dev EnumProfile" | awk '/Int /{i=$2} /String "HiFi \(Mic1, Speaker\)"/{print i; exit}')
mask(){ awk '$1=="0x1124:"{print $2}' /sys/kernel/debug/soundwire/master-3-0/qualcomm-sdw/qualcomm-registers; }
lvl(){ arecord -q -D hw:0,1 -f S16_LE -r 48000 -c 2 -d 1 /var/tmp/p.wav; python3 -c "
import wave,struct,math
w=wave.open('/var/tmp/p.wav');d=w.readframes(w.getnframes());s=struct.unpack('<%dh'%(len(d)//2),d)
r=math.sqrt(sum(v*v for v in s[0::2])/max(1,len(s)//2));print('ch0 %.1f'%(20*math.log10(r/32768) if r else -999))"; }
$U "$X wpctl set-profile $dev $hifi"; sleep 1.5
for run in 1 2 3; do
  $U "$X wpctl set-profile $dev $vidx" & python3 /var/tmp/voicehold.py 5 5 & A=$!
  sleep 2; echo "run $run: DP1 ctrl $(mask)   mic port $(lvl)"
  wait $A; $U "$X wpctl set-profile $dev $hifi"; sleep 1.5
done
echo "left on: $($U "$X pw-cli enum-params $dev Profile" | grep -o 'String "[^"]*"' | head -1)"
