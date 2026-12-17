#!/usr/bin/env python3
"""Compare touches through g3s-qtee-worker itself (root, screen on, unlocked).

Speaks to the worker as phonewave's fingerprint helper does, with a copy of the
test print under STORE/worker. No PIN, nothing installed. The orange ring asks
for a finger that is not enrolled. --no-finger compares an empty sensor.
--same compares ten touches of the enrolled finger. Prints no finger id.
"""
import os, sys, time
from fp_common import *

NO_FINGER = "--no-finger" in sys.argv
WORKER = B + "g3sq/out/g3s-qtee-worker-test"
APP = STORE + "worker/goodixfp64.elf"
SOCKET = "/run/phonewave-fingerprint/worker.sock"
ORDER = ["nothing"] * 3 if NO_FINGER else ["same"] * 10 if "--same" in sys.argv else ["other", "other", "other", "same", "same", "other", "same"]


def rec(child, what, timeout=10):
    """The next UFW1/UFF1 record must be the expected one."""
    line = child.until(lambda l: l.startswith(("UFW1", "UFF1")), timeout)[-1]
    if not line.startswith(what):
        raise RuntimeError(f"expected {what}, got {line.split()[:2]}")
    return line


def attempt(ui):
    """(code, named a finger, ms from light on to result)"""
    c = Child([WORKER, "verify", APP])
    try:
        rec(c, "UFW1 standby")
        if ui:
            while not ui.q.empty():
                ui.q.get()
            ui.send("spot 1")
            ui.until(lambda l: l == "down", 90)
        start = time.monotonic()
        c.send("activate")
        lit(1)
        try:
            rec(c, "UFW1 prepared")
            time.sleep(max(0, SETTLE - (time.monotonic() - start)))
            c.send("capture")
            rec(c, "UFW1 captured")
        finally:
            lit(0)
        sample = rec(c, "UFW1 sample").split()
        ms = (time.monotonic() - start) * 1000
        c.send("finish")
        rec(c, "UFW1 cleaned")
        result = rec(c, "UFF1 result").split()
        if result[2] != sample[2] or result[3] != sample[4]:
            raise RuntimeError("result differs from the sample")
        return int(sample[2]), sample[4] != "0", ms
    finally:
        if ui:
            ui.send("spot 0")
        c.stop()


if os.path.exists(SOCKET):
    sys.exit("a fingerprint worker is already running")
server = ui = None
results = []
try:
    server = Child([WORKER, "serve", APP])
    for _ in range(200):
        if os.path.exists(SOCKET):
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("the worker did not start")
    if not NO_FINGER:
        wl = {"XDG_RUNTIME_DIR": f"/run/user/{user.pw_uid}", "WAYLAND_DISPLAY": "wayland-1",
              "HOME": user.pw_dir, "PATH": "/usr/bin"}
        ui = Child([B + "fpspot/fp-spot"], env=wl, user=user.pw_uid, group=user.pw_gid, extra_groups=[])
        ui.until(lambda l: l.startswith("ready"), 10)
    log("ready")
    for who in ORDER:
        if ui:
            ui.send(f"other {int(who == 'other')}")
        code, named, ms = attempt(ui)
        match = code == 0 and named
        results.append((who, match, code, ms))
        log(f"{who}: {'MATCH' if match else 'no match'} (code {code}), {ms:.0f} ms")
        if ui:
            ui.send(f"mark {1 if match else 2}")
            try:
                ui.until(lambda l: l == "up", 20)
            except TimeoutError:
                pass
            time.sleep(0.8)
            ui.send("mark 0")
except (RuntimeError, TimeoutError) as e:
    print("STOPPED:", e)
finally:
    try:
        lit(0)
    except OSError:
        pass
    if server:
        server.p.terminate()
    for c in (ui, server):
        if c:
            c.stop()
    while server and not server.q.empty():
        line = server.q.get()
        if line and not line.startswith("storage"):
            print("  worker:", re.sub(r"(fid|id)=\d+", r"\1=(hidden)", line))
good = [m == (w == "same") for w, m, _, _ in results]
print(f"result: {sum(good)} of {len(ORDER)} as expected")
sys.exit(0 if len(good) == len(ORDER) and all(good) else 1)
