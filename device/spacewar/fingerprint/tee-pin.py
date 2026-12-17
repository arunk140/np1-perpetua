"""Enroll one TEE Gatekeeper PIN through phonewave's worker, then verify it.
PIN on stdin. Prints no PIN, handle or token. One attempt each, no retries."""
import os, struct, subprocess, sys
W = "/usr/lib/phonewave-fingerprint/qseecom-gatekeeper-worker"
STATE = "/var/lib/qseecom-gatekeeper"
pin = sys.stdin.readline().strip().encode()
assert len(pin) == 6 and pin.isdigit()
assert not os.path.exists(STATE + "/enrollment"), "a TEE PIN is already kept"
def run(*a): return subprocess.run(a, capture_output=True, text=True)
log = lambda: print(run("journalctl", "-b", "-u", "qseecom-secure-storage", "--no-pager", "-o", "cat").stdout, flush=True)
def call(op, challenge=0, sid=0, handle=b"", cur=b"", new=b""):
    head = b"NXGK1\0\0\0" + struct.pack("<IIQQIIII", op, 0, challenge, sid, len(handle), len(cur), len(new), 0)
    r = subprocess.run([W], input=head + handle + cur + new, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=40)
    print(r.stderr.decode(errors="replace").strip(), flush=True)
    if len(r.stdout) < 40: sys.exit(f"short reply, exit {r.returncode}")
    status, service, retry, uid = struct.unpack_from("<iiII", r.stdout, 8)
    sid, size = struct.unpack_from("<QI", r.stdout, 24)
    print(f"op {op}: status={status} service={service} retry_ms={retry} payload={size}", flush=True)
    return status, sid, r.stdout[40:]
r = run("systemctl", "start", "qseecom-secure-storage.service")
print("storage start rc", r.returncode, r.stderr.strip()); log()
if r.returncode: sys.exit("storage did not start; nothing enrolled")
print(run("findmnt", "/run/persist").stdout)
os.makedirs(STATE, mode=0o700, exist_ok=True)
status, sid, handle = call(1, new=pin)
if status: log(); sys.exit("enroll failed; not retried")
challenge = int.from_bytes(os.urandom(8), "little")
status, _, token = call(3, challenge=challenge, sid=sid, handle=handle, cur=pin)
log()
if status: sys.exit("verify failed; not retried")
print("token bytes", len(token), "version", token[0], "challenge ok", token[1:9] == struct.pack("<Q", challenge),
      "sid ok", token[9:17] == struct.pack("<Q", sid), "type", token[25:29].hex(), "mac nonzero", any(token[37:]))
