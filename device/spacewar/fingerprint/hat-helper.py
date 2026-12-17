"""goodix-probe HAT_HELPER: PIN on stdin, challenge in argv, 69-byte token on stdout."""
import os, struct, subprocess, sys
pin = b""
while not pin.endswith(b"\n"):
    c = os.read(0, 1)
    if not c: break
    pin += c
pin = pin.strip()
d = open("/var/lib/qseecom-gatekeeper/enrollment", "rb").read()
assert d[:8] == b"NXGS1\0\0\0"
sid, n = struct.unpack_from("<QI", d, 8); handle = d[20:20 + n]
head = b"NXGK1\0\0\0" + struct.pack("<IIQQIIII", 3, 0, int(sys.argv[1]), sid, n, len(pin), 0, 0)
r = subprocess.run(["/usr/lib/phonewave-fingerprint/qseecom-gatekeeper-worker"], input=head + handle + pin, stdout=subprocess.PIPE, timeout=40)
if r.returncode or len(r.stdout) != 40 + 69: sys.exit(1)
sys.stdout.buffer.write(r.stdout[40:])
