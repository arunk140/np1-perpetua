#!/usr/bin/env python3
"""First real finger capture (root). The screen must be on and unlocked.

Shows the spot, lights it while a finger is on it, and has the sensor app
capture and judge the image as stock does for an unlock: 1000:1 start,
1002:3 capture, 1001:2 judge, 1000:8 cancel. Nothing is enrolled, no PIN or
token is used, and the image never leaves the sensor app.
--no-finger stops after the first capture, which needs no touch.
"""
import os, sys, time
from fp_common import *


def sample(probe, name):
    """Light, capture, light off, then judge."""
    log(name)
    rc = steps(probe, "1000:1:48")
    if rc:
        return rc, None
    t = time.monotonic()
    lit(1)
    try:
        time.sleep(SETTLE)
        cap = steps(probe, "1002:9:32,1002:3:40:20=2")
    finally:
        lit(0)
    log(f"  light was on for {time.monotonic() - t:.2f} s")
    judged = steps(probe, JUDGE, show=True) if not cap else None
    steps(probe, "1000:8:28")
    return cap, judged


ui = probe = None
results = []
try:
    env = {"XDG_RUNTIME_DIR": f"/run/user/{user.pw_uid}", "WAYLAND_DISPLAY": "wayland-1",
           "HOME": user.pw_dir, "PATH": "/usr/bin"}
    ui = Child([B + "fpspot/fp-spot"], env=env, user=user.pw_uid, group=user.pw_gid,
               extra_groups=[])
    log("screen", ui.until(lambda l: l.startswith("ready"), 10)[-1])
    probe = Child([B + "gfout-cap/goodix-probe", "--identify", B + "gfout/goodixfp64.elf"],
                  env={"STOCK_ENV": "32", "G3S_DETECT": "1", "G3S_STDIN": "1",
                       "FP_STORE": STORE + "files", "FP_STORE_LOCK": STORE + "empty", "PATH": "/usr/bin"})
    if steps(probe, INIT):
        sys.exit("sensor start-up failed")
    results.append(("no finger, lit", *sample(probe, "no finger")))
    for n in range(1, 1 if "--no-finger" in sys.argv else 4):
        while not ui.q.empty():
            ui.q.get()
        ui.send("spot 1")
        log(f"touch {n}: waiting for a finger on the white circle")
        try:
            ui.until(lambda l: l == "down", 90)
        except TimeoutError:
            log("no touch for 90 s, stopping")
            break
        held = time.monotonic()
        got = sample(probe, f"finger {n}")
        early = not ui.q.empty()
        results.append((f"finger {n}" + (" (lifted early)" if early else ""), *got))
        ui.send("spot 0")
        ui.send(f"dots {n}")
        if not early:
            try:
                ui.until(lambda l: l == "up", 20)
            except TimeoutError:
                pass
        log(f"  finger was down for {time.monotonic() - held:.2f} s")
    steps(probe, "1002:8:28")
finally:
    try:
        lit(0)
    except OSError:
        pass
    for c in (probe, ui):
        if c:
            c.stop()
    os.close(light)
    print("\nresult (capture status, judge status)")
    for r in results:
        print(f"  {r[0]:28} {r[1]} {r[2]}")
