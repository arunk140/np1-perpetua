#!/bin/sh
# Run as root. Earpiece amp only; tone recorded by the top mic at several TDMSPKG values.
U="su arun -c"
dev=$($U 'XDG_RUNTIME_DIR=/run/user/1000 wpctl status' | grep -A3 "Devices:" | grep -o "[0-9]\+\." | head -1 | tr -d .)
idx=$($U "XDG_RUNTIME_DIR=/run/user/1000 pw-cli enum-params $dev EnumProfile" | awk '/Int /{i=$2} /String "HiFi \(Mic2, Speaker\)"/{print i; exit}')
cur=$($U "XDG_RUNTIME_DIR=/run/user/1000 pw-cli enum-params $dev Profile" | awk '/Int /{print $2; exit}')
echo "device $dev, Mic2 profile index $idx, current $cur"
$U "XDG_RUNTIME_DIR=/run/user/1000 wpctl set-profile $dev $idx"; sleep 1
amixer -q -c0 cset "name=Speaker Playback Switch" off
for g in 6 10 12 15; do
  v=$(( (0x0180 & ~0x03c0) | (g << 6) ))
  i2ctransfer -f -y 2 w3@0x34 0x5f $(( v >> 8 )) $(( v & 0xff ))
  r=$(i2ctransfer -f -y 2 w1@0x34 0x5f r2)
  printf "TDMSPKG=%-2d reg5f=%s  " $g "$r"
  $U "sh /tmp/tone1.sh" | tail -1
done
i2ctransfer -f -y 2 w3@0x34 0x5f 0x01 0x80
for g in 6 15; do
  v=$(( (0x0180 & ~0x03c0) | (g << 6) )); i2ctransfer -f -y 2 w3@0x34 0x5f $(( v >> 8 )) $(( v & 0xff ))
  i2ctransfer -f -y 2 w3@0x34 0x02 0x06 0x38
  printf "INPLEV=1 TDMSPKG=%-2d reg02=%s  " $g "$(i2ctransfer -f -y 2 w1@0x34 0x02 r2)"
  $U "sh /tmp/tone1.sh" | tail -1
  i2ctransfer -f -y 2 w3@0x34 0x02 0x06 0x28
done
i2ctransfer -f -y 2 w3@0x34 0x5f 0x01 0x80
echo "restored reg02=$(i2ctransfer -f -y 2 w1@0x34 0x02 r2)"
echo "restored reg5f=$(i2ctransfer -f -y 2 w1@0x34 0x5f r2)"
amixer -q -c0 cset "name=Speaker Playback Switch" on
$U "XDG_RUNTIME_DIR=/run/user/1000 wpctl set-profile $dev $cur"
