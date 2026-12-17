#!/usr/bin/env python3
"""Check /dev/fp_illumination on the phone (root): identity, on, off, timeout.

Lights the whole panel at the fingerprint level for about 1 s, then once more
until the driver's own 3 s timeout turns it off. The screen must be on.
Uses no fingerprint data. Closing the device always turns the light off.
"""
import fcntl, glob, os, struct, sys, time

GET_INFO, SET = 0x80406100, 0x40046101
INFO = struct.Struct("=6I40s")
fd = os.open("/dev/fp_illumination", os.O_RDWR | os.O_CLOEXEC)
bl = glob.glob("/sys/class/backlight/*")[0]


def info():
    v, w, h, ms, on, panel, name = INFO.unpack(
        fcntl.ioctl(fd, GET_INFO, bytes(INFO.size)))
    return dict(version=v, size=(w, h), max_ms=ms, lit=on, panel_on=panel,
                name=name.split(b"\0")[0].decode())


def show(step):
    level = open(bl + "/actual_brightness").read().strip()
    want = open(bl + "/brightness").read().strip()
    i = info()
    print(f"{step}: lit={i['lit']} panel reports {level}, requested {want}", flush=True)
    return i["lit"], level, want


def set_light(on):
    fcntl.ioctl(fd, SET, struct.pack("=I", on))


print(info())
if not info()["panel_on"]:
    sys.exit("the screen is off; wake it and run this again")
ok = show("before")[0] == 0
set_light(1)
time.sleep(1)
lit, level, _ = show("on")
ok &= lit == 1 and level == "4094"
set_light(0)
time.sleep(0.1)
lit, level, want = show("off")
ok &= lit == 0 and level == want
set_light(1)
time.sleep(3.5)
lit, level, want = show("after the 3 s timeout")
ok &= lit == 0 and level == want
os.close(fd)
print("PASS" if ok else "FAIL")
sys.exit(not ok)
