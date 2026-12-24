#!/bin/sh
# As the desktop user on the phone: mictest.sh  -> two 3 s recordings, 6 s idle between
export XDG_RUNTIME_DIR=/run/user/1000
an() { python3 - "$1" <<'P'
import sys, wave, struct, math
w = wave.open(sys.argv[1]); n = w.getnframes(); d = w.readframes(n)
s = struct.unpack('<%dh' % (len(d)//2), d)
nz = sum(1 for x in s if x); pk = max(abs(x) for x in s) if s else 0
rms = math.sqrt(sum(x*x for x in s)/len(s)) if s else 0
db = 20*math.log10(rms/32768) if rms else float('-inf')
print("%s: %d samples, nonzero %d, peak %d, rms %.1f dBFS" % (sys.argv[1], len(s), nz, pk, db))
P
}
for i in 1 2; do
  f=/tmp/mic$i.wav
  timeout 3 pw-record --format s16 --rate 48000 --channels 1 $f 2>/tmp/pwrec.err
  an $f
  [ $i = 1 ] && sleep 6
done
