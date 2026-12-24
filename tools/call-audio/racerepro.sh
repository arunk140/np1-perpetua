#!/bin/sh
# Run as root. Like callaudio's race: hold the voice PCM first, then switch to the Voice Call profile.
fuser /dev/snd/pcmC0D2c /dev/snd/pcmC0D2p >/dev/null 2>&1 && { echo "voice PCM in use (a call?): not running"; exit 1; }
U="su arun -c"; X="XDG_RUNTIME_DIR=/run/user/1000"
dev=$($U "$X wpctl status" | grep -A3 "Devices:" | grep -o "[0-9]\+\." | head -1 | tr -d .)
vidx=$($U "$X pw-cli enum-params $dev EnumProfile" | awk '/Int /{i=$2} /String "Voice Call/{print i; exit}')
cur=$($U "$X pw-cli enum-params $dev EnumProfile" | awk '/Int /{i=$2} /String "HiFi \(Mic1, Speaker\)"/{print i; exit}')
$U "$X wpctl set-profile $dev $cur"; sleep 1.5
mask(){ awk '$1=="0x1124:"{print $2}' /sys/kernel/debug/soundwire/master-3-0/qualcomm-sdw/qualcomm-registers; }
lvl(){ arecord -q -D hw:0,1 -f S16_LE -r 48000 -c 2 -d 1 /var/tmp/p.wav; python3 -c "
import wave,struct,math
w=wave.open('/var/tmp/p.wav');d=w.readframes(w.getnframes());s=struct.unpack('<%dh'%(len(d)//2),d)
r=math.sqrt(sum(v*v for v in s[0::2])/max(1,len(s)//2));print('ch0 %.1f'%(20*math.log10(r/32768) if r else -999))"; }
echo "HiFi Mic1 is $cur, set; voice is $vidx; active now: $($U "$X pw-cli enum-params $dev Profile" | grep -o "String \"[^\"]*\"" | head -1)"
python3 /var/tmp/voicehold.py 12 & A=$!; sleep 1
echo "held on HiFi:     DP1 ctrl $(mask)"
$U "$X wpctl set-profile $dev $vidx"; sleep 1.5
echo "after switch:     DP1 ctrl $(mask)   port $(lvl)"
sleep 1; echo "                  DP1 ctrl $(mask)   port $(lvl)"
kill $A; wait $A 2>/dev/null
$U "$X wpctl set-profile $dev $cur"; sleep 1
echo "back on HiFi:     port $(lvl)"
