#!/bin/sh
# As the desktop user: 1 kHz tone on the speaker, recorded by the default mic
export XDG_RUNTIME_DIR=/run/user/1000
python3 -c "
import wave,struct,math
w=wave.open('/tmp/tone.wav','w');w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000)
w.writeframes(b''.join(struct.pack('<h',int(6000*math.sin(2*math.pi*1000*i/48000))) for i in range(48000*4)))"
pw-play /tmp/tone.wav & sleep 0.5
timeout 2.5 pw-record --format s16 --rate 48000 --channels 1 /tmp/tone-rec.wav 2>/dev/null
wait
python3 - <<'P'
import wave,struct,math
w=wave.open('/tmp/tone-rec.wav');d=w.readframes(w.getnframes());s=struct.unpack('<%dh'%(len(d)//2),d)[4800:]
rms=math.sqrt(sum(x*x for x in s)/len(s)) if s else 0
# 1 kHz component by correlation
N=len(s);re=sum(x*math.cos(2*math.pi*1000*i/48000) for i,x in enumerate(s));im=sum(x*math.sin(2*math.pi*1000*i/48000) for i,x in enumerate(s))
a=2*math.hypot(re,im)/N/math.sqrt(2)
f=lambda v:20*math.log10(v/32768) if v else float('-inf')
print("tone recording: rms %.1f dBFS, 1 kHz %.1f dBFS, nonzero %d/%d"%(f(rms),f(a),sum(1 for x in s if x),N))
P
