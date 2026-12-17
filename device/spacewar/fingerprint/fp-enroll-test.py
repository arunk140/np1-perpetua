#!/usr/bin/env python3
"""Test enrollment (root, TEE PIN on stdin, screen on and unlocked).

1. qseecom-secure-storage runs only while the PIN is turned into a token for
   the sensor app's challenge; then it stops and persist is unmounted.
2. The sensor app gets its private file store, starts up, and enrolls.
3. A fresh app instance loads the saved print and compares new touches.
The template stays in STORE, encrypted by the app. Prints no PIN, token, key,
finger id or reply contents. --start-only ends after the enroll start (no
touch, nothing saved). --compare-only uses the saved print: three touches with
fingers that are not enrolled, then two with the enrolled one. No PIN.
"""
import os, re, subprocess, sys, time
from fp_common import *

START_ONLY = "--start-only" in sys.argv
COMPARE_ONLY = "--compare-only" in sys.argv
pin = "" if COMPARE_ONLY else sys.stdin.readline().strip()
assert COMPARE_ONLY or len(pin) == 6 and pin.isdigit(), "PIN expected on stdin"
FATAL = {1058, 1059, 1142, 1182}
files = STORE + "files/"


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True)


def ask(probe, spec):
    """Steps with the reply bytes of the last one, which are never printed."""
    probe.send(spec)
    out = probe.until(lambda l: l.startswith("DONE"), 45)
    rc, data = None, {}
    for l in out:
        m = re.match(r"STEP (\S+) rc=(-?\d+)", l)
        if m:
            rc, name, data = int(m[2]), m[1], {}
            log(" ", name, "status", rc)
            continue
        m = re.match(r"  ([0-9a-f]{4}):((?: [0-9a-f]{2})+)  \|", l)
        if m:
            for k, b in enumerate(bytes.fromhex(m[2].replace(" ", ""))):
                data[int(m[1], 16) + k] = b
        elif "wrapped key:" in l or l.startswith(("no ", "storage GPFS", "register listener")):
            log("   ", l)
        elif l.startswith("storage listener") and not re.search(r"command=(0x20\w| ?0 )", l):
            log("    file change:", l.split("/")[-1].strip('"'))
    return rc, data


def u(data, at, size):
    return sum(data.get(at + k, 0) << 8 * k for k in range(size))


def need(result, what):
    if result[0]:
        raise RuntimeError(f"{what} failed: {result[0]}")
    return result[1]


def start(later):
    env = {"STOCK_ENV": "32", "G3S_DETECT": "1", "G3S_STDIN": "1", "PATH": "/usr/bin",
           "HAT_HELPER": "python3 -I " + B + "hat-helper.py",
           "FP_STORE": files, "FP_STORE_LOCK": STORE + "empty"}
    if later:
        env["FP_STORE_LATER"] = "1"
    return Child([B + "gfout-cap/goodix-probe", "--identify", B + "gfout/goodixfp64.elf"], env=env)


def storage_stop():
    sh("systemctl", "stop", "qseecom-secure-storage.service")
    sh("systemctl", "stop", "run-persist.mount")
    return sh("findmnt", "/run/persist").returncode != 0


def touch(ui, probe, mode, judge):
    """One touch: light, capture, light off, judge. (status, reply) or None."""
    while not ui.q.empty():
        ui.q.get()
    ui.send("spot 1")
    try:
        ui.until(lambda l: l == "down", 90)
    except TimeoutError:
        log("no touch for 90 s")
        return None
    if mode == 2:
        need(ask(probe, "1000:1:48"), "authenticate start")
    lit(1)
    try:
        time.sleep(SETTLE)
        got = ask(probe, f"1002:9:32,1002:3:40:20={mode}")
    finally:
        lit(0)
    if not got[0]:
        got = ask(probe, judge)
    if mode == 2:
        ask(probe, "1000:8:28")
    ui.send("spot 0")
    return got


def lifted(ui):
    """The finger leaves; an 'up' may already be queued."""
    try:
        ui.until(lambda l: l == "up", 20)
    except TimeoutError:
        pass
    time.sleep(0.15)


def compare(ui, probe, order):
    """One touch per entry; the orange ring asks for a finger not enrolled."""
    results = []
    for who in order:
        ui.send(f"other {int(who.startswith('other'))}")
        got = touch(ui, probe, 2, JUDGE)
        if got is None:
            break
        status, data = got
        # As in stock onAuthDownEvt, the status alone decides (1008: no match).
        matched = status == 0
        if matched:
            log("  reply names a finger at +0x30:", u(data, 0x30, 4) != 0)
        results.append((who, status, matched))
        log(f"{who}: status {status}, matched {matched}")
        ui.send(f"mark {1 if matched else 2}")
        lifted(ui)
        time.sleep(0.6)
        ui.send("mark 0")
    ask(probe, "1002:8:28")
    print("\nresult")
    for who, status, matched in results:
        print(f"  {who:13} {'MATCH' if matched else 'no match'} ({status})")


ui = probe = None
try:
    if not START_ONLY:
        wl = {"XDG_RUNTIME_DIR": f"/run/user/{user.pw_uid}", "WAYLAND_DISPLAY": "wayland-1",
              "HOME": user.pw_dir, "PATH": "/usr/bin"}
        ui = Child([B + "fpspot/fp-spot"], env=wl, user=user.pw_uid, group=user.pw_gid, extra_groups=[])
        ui.until(lambda l: l.startswith("ready"), 10)
    if COMPARE_ONLY:
        probe = start(False)
        need(ask(probe, "1000:10:284:k"), "key step")
        need(ask(probe, INIT), "sensor start-up")
        compare(ui, probe, ("other finger",) * 3 + ("same finger",) * 2)
        sys.exit()
    r = sh("systemctl", "start", "qseecom-secure-storage.service")
    if r.returncode:
        raise RuntimeError("PIN storage did not start: " + r.stderr.strip())
    probe = start(True)
    need(ask(probe, "1000:10:284:k"), "key step")
    challenge = need(ask(probe, "1000:2:40"), "preEnroll")
    if not u(challenge, 0x20, 8):
        raise RuntimeError("no challenge")
    probe.send("token")
    probe.send(pin)
    pin = ""
    if probe.until(lambda l: l.startswith("DONE"), 45)[-1] != "DONE 0":
        raise RuntimeError("the PIN was not accepted or gave no token; not retried")
    log("token ready")
    if not storage_stop():
        raise RuntimeError("persist is still mounted")
    log("PIN storage stopped, persist unmounted")
    probe.send("store")
    if probe.until(lambda l: l.startswith("DONE"), 20)[-1] != "DONE 0":
        raise RuntimeError("the private file store did not start")
    need(ask(probe, INIT), "sensor start-up")
    need(ask(probe, "1000:3:108:!"), "enroll start")
    log("enrollment is authorized")
    if START_ONLY:
        need(ask(probe, "1000:4:28"), "postEnroll")
        sys.exit()
    last = total = finger = 0
    for n in range(1, 61):
        got = touch(ui, probe, 1, "1001:1:48")
        if got is None:
            break
        status, data = got
        left = u(data, 0x28, 2)
        if status in FATAL or (not status and left > 100):
            raise RuntimeError(f"enrollment ended: {status}, {left} left")
        if not status:
            total = total or left + 1
            last = left
            ui.send(f"bar {max(3, 100 * (total - left) // total)}")
        ui.send(f"mark {2 if status else 1}")
        log(f"touch {n}: " + (f"refused ({status})" if status else f"accepted, {left} left"))
        if not status and not left:
            finger = u(data, 0x20, 4)
            break
        lifted(ui)
        ui.send("mark 0")
    if not finger:
        ask(probe, "1000:8:28,1000:4:28")
        raise RuntimeError("enrollment not completed; nothing saved")
    where = ":".join(f"{0x20 + k:x}={finger >> 8 * k & 255:x}" for k in range(4))
    need(ask(probe, f"1000:9:36:{where}"), "save")
    need(ask(probe, "1000:4:28"), "postEnroll")
    log("saved")
    lifted(ui)
    ask(probe, "1002:8:28")
    probe.stop()

    log("fresh start, reading the saved print back")
    probe = start(False)
    ask(probe, "1000:10:284:k")
    need(ask(probe, INIT), "sensor start-up")
    listed = need(ask(probe, "1000:7:112"), "list")
    ident = finger.to_bytes(4, "little")
    blob = bytes(listed.get(k, 0) for k in range(112))
    log("saved print is listed:", ident in blob)
    ui.send("mark 0")
    ui.send("bar 0")
    compare(ui, probe, ("same finger",) * 2 + ("other finger",) * 2)
except RuntimeError as e:
    print("STOPPED:", e)
finally:
    try:
        lit(0)
    except OSError:
        pass
    for c in (probe, ui):
        if c:
            c.stop()
    log("PIN storage stopped and persist unmounted:", storage_stop())
