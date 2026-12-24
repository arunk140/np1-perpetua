#!/usr/bin/env python3
# Hold hw:0,2 (VoiceMMode1) prepared in both directions, never started, as callaudio does. voicehold.py SECONDS
import ctypes, sys, time
a = ctypes.CDLL("libasound.so.2")
SND_PCM_FORMAT_S16_LE, ACCESS_RW = 2, 3
def hold(stream):
    h = ctypes.c_void_p()
    r = a.snd_pcm_open(ctypes.byref(h), b"hw:0,2", stream, 0)
    if r < 0: sys.exit("open %d: %d" % (stream, r))
    r = a.snd_pcm_set_params(h, SND_PCM_FORMAT_S16_LE, ACCESS_RW, 1, 8000, 0, 100000)
    if r < 0: sys.exit("set_params %d: %d" % (stream, r))
    return h
p = hold(0); c = hold(1)
print("held", flush=True)
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 10)
