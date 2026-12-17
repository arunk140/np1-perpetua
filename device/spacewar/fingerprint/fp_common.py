"""Shared by the fingerprint tests: child processes, steps, the panel light."""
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
