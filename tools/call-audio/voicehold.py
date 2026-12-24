#!/usr/bin/env python3
# Hold hw:0,2 (VoiceMMode1) prepared in both directions, never started, as callaudio does:
# voicehold.py SECONDS [TRIES]  (TRIES x 100 ms, like callaudio's 5)
import ctypes, sys, time
a = ctypes.CDLL("libasound.so.2")
def hold(stream):
    h = ctypes.c_void_p()
    r = a.snd_pcm_open(ctypes.byref(h), b"hw:0,2", stream, 0)
    if r < 0: return None, "open %d: %d" % (stream, r)
    r = a.snd_pcm_set_params(h, 2, 3, 1, 8000, 0, 100000)
    if r < 0: a.snd_pcm_close(h); return None, "set_params %d: %d" % (stream, r)
    return h, None
tries = int(sys.argv[2]) if len(sys.argv) > 2 else 1
t0 = time.monotonic()
for t in range(tries):
    p, e1 = hold(0)
    c, e2 = hold(1) if p else (None, None)
    if p and c: break
    if p: a.snd_pcm_close(p)
    print("try %d failed: %s" % (t + 1, e1 or e2), flush=True)
    time.sleep(0.1)
else:
    sys.exit("gave up")
print("held after %.0f ms" % ((time.monotonic() - t0) * 1000), flush=True)
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 10)
