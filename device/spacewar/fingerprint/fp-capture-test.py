#!/usr/bin/env python3
"""First real finger capture (root). The screen must be on and unlocked.

Shows the spot, lights it while a finger is on it, and has the sensor app
capture and judge the image as stock does for an unlock: 1000:1 start,
1002:3 capture, 1001:2 judge, 1000:8 cancel. Nothing is enrolled, no PIN or
token is used, and the image never leaves the sensor app.
--no-finger stops after the first capture, which needs no touch.
"""
import fcntl, os, pwd, queue, re, struct, subprocess, sys, threading, time

B = "/home/arun/build/"
INIT = ("1002:9:32,1002:0:28,1002:1:44,1002:2:728:2d4=1,1001:0:180:24=1,"
        "1000:0:288:@20=/data/vendor_de/0/fpdata")
# authImage as onAuthDownEvt fills it: +0x24 = 1, +0x55 = 0x02000000
JUDGE = "1001:2:156:24=1:58=2"
SETTLE = 0.15
# A private copy of persist/goodix; the app reads and writes only there.
STORE = "/var/lib/goodix-test/"
user = pwd.getpwnam("arun")
start_time = time.monotonic()


def log(*a):
    print(f"[{time.monotonic() - start_time:6.2f}]", *a, flush=True)


class Child:
    """A process whose output lines arrive through a queue."""
    def __init__(self, args, **kw):
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, bufsize=1, **kw)
        self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            self.q.put(line.rstrip("\n"))
        self.q.put(None)

    def send(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()

    def until(self, test, timeout):
        """Lines up to the first that passes test; raises on timeout or exit."""
        end, seen = time.monotonic() + timeout, []
        while True:
            try:
                line = self.q.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                raise TimeoutError
            if line is None:
                raise RuntimeError("process ended: " + " / ".join(seen[-6:]))
            seen.append(line)
            if test(line):
                return seen

    def stop(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            self.p.wait(15)
        except subprocess.TimeoutExpired:
            self.p.terminate()


def steps(probe, spec, show=False):
    """Run steps; returns the status of the last one that ran."""
    probe.send(spec)
    out = probe.until(lambda l: l.startswith("DONE"), 20)
    rc = None
    for l in out:
        m = re.match(r"STEP (\S+) rc=(-?\d+)", l)
        if m:
            rc = int(m[2])
            log(" ", m[1], "status", rc)
        elif l.startswith("storage listener") and " command=0x20" not in l and " command=0 " not in l:
            log("    changes or removes", l.split("path=")[-1])
        elif l.startswith("storage") and "return=" not in l and not l.startswith("storage listener"):
            log("   ", l)
        elif show and re.match(r"  [0-9a-f]{4}:", l):
            log("   ", l.strip())
    if rc is None:
        raise RuntimeError("no reply: " + " / ".join(out[-6:]))
    return rc


light = os.open("/dev/fp_illumination", os.O_RDWR | os.O_CLOEXEC)


def lit(on):
    fcntl.ioctl(light, 0x40046101, struct.pack("=I", on))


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
