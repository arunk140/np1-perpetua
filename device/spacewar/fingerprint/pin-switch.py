#!/usr/bin/env python3
"""Move Denial's lock PIN between phonewave's software provider and the TEE's
Gatekeeper, on the phone, as root. The PIN comes on stdin, never in argv.

  pin-switch.py status
  pin-switch.py check        PIN against the provider in use; changes nothing
  pin-switch.py to-hardware  the TEE must already hold the same PIN
  pin-switch.py undo         back to the saved software record (no PIN needed)

to-hardware proves the PIN to both providers first, saves Denial's record, and
arms a timer that undoes everything after three minutes unless the new setup
confirmed the PIN. The socket is enabled for the next boot only after that.
The record's handle is private: it stays on the phone, root's alone.
"""
import fcntl, json, os, pwd, shutil, struct, subprocess, sys

USER = "arun"
RECORD = f"/home/{USER}/.local/state/denial/lock-pin"
STATE = "/var/lib/spacewar-pin"
SAVED = STATE + "/lock-pin.software"
SELF = STATE + "/pin-switch.py"
ENROLLMENT = "/var/lib/qseecom-gatekeeper/enrollment"
WORKER = "/usr/lib/phonewave-fingerprint/qseecom-gatekeeper-worker"
DROPIN = "/usr/lib/systemd/system/qseecom-secure-storage.service.d/50-spacewar.conf"
HARD, SOFT = "/run/gatekeeper/worker.sock", "/run/gatekeeper/software.sock"
SOCKET, TIMER = "qseecom-gatekeeper.socket", "spacewar-pin-undo"
NATIVE_UID = 941003


class Stop(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Stop(why)


def run(*args, **kw):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, **kw)


def enrollment():
    data = open(ENROLLMENT, "rb").read()
    need(len(data) > 20 and data[:8] == b"NXGS1\0\0\0", "the TEE's enrollment file is not readable")
    sid, size = struct.unpack_from("<QI", data, 8)
    need(sid and size and len(data) == 20 + size, "the TEE's enrollment file has the wrong size")
    return sid, data[20:]


def load(path):
    record = json.load(open(path))
    need(record.get("version") == 2 and record.get("enabled", True), "Denial's record is not an enabled version 2 PIN")
    return record


def write(path, data, uid, gid):
    new = f"{path}.spacewar-new"
    if os.path.lexists(new):
        os.unlink(new)
    fd = os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        os.fchown(f.fileno(), uid, gid)
        f.flush()
        os.fsync(f.fileno())
    os.rename(new, path)
    d = os.open(os.path.dirname(path), os.O_RDONLY)
    os.fsync(d)
    os.close(d)


def put_record(data):
    """Replace Denial's record under the lock Denial takes for a change."""
    who = pwd.getpwnam(USER)
    fd = os.open(RECORD + ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        write(RECORD, data, who.pw_uid, who.pw_gid)
    finally:
        os.close(fd)


def denial_check(pin):
    """What Settings would be told: confirmed, wrong-pin, rate-limited or None."""
    r = run("runuser", "-u", USER, "--", "env", f"HOME=/home/{USER}", "deniald", "--lock-pin", input=b"check\n" + pin + b"\n")
    try:
        return json.loads(r.stdout.decode().strip().splitlines()[-1])["event"]
    except (ValueError, IndexError, KeyError):
        return None


def tee_check(pin):
    """The PIN against the TEE directly, beside the sockets Denial looks at."""
    sid, handle = enrollment()
    head = b"NXGK1\0\0\0" + struct.pack("<IIQQIIII", 3, 0, 1, sid, len(handle), len(pin), 0, 0)
    r = run("systemd-run", "--quiet", "--pipe", "--wait", "--collect", "-p", "Requires=qseecom-secure-storage.service",
            "-p", "After=qseecom-secure-storage.service", "-p", "LimitMEMLOCK=1M", "-p", "LimitCORE=0", WORKER,
            input=head + handle + pin)
    return len(r.stdout) == 40 + 69 and r.stdout[:8] == b"NXGR1\0\0\0" and r.stdout[8:12] == bytes(4)


def undo():
    need(os.path.exists(SAVED), "no saved software record")
    ok = run("systemctl", "disable", "--now", SOCKET).returncode == 0
    if os.path.lexists(HARD):
        os.unlink(HARD)
    put_record(open(SAVED, "rb").read())
    run("systemctl", "stop", TIMER + ".timer")
    print("back on the software PIN" + ("" if ok else "; systemctl reported an error, check the socket"))


def to_hardware(pin):
    need(os.path.exists(DROPIN), "install fingerprint-spacewar first")
    need(not os.path.lexists(HARD), "the hardware provider is already on")
    need(os.path.exists(SOFT), "the software provider is off: undo would not work")
    old = load(RECORD)
    need(old["length"] == len(pin), "that is not the lock PIN")
    sid, handle = enrollment()
    need(denial_check(pin) == "confirmed", "the software provider does not confirm this PIN")
    need(tee_check(pin), "the TEE does not confirm this PIN")
    os.makedirs(STATE, 0o700, exist_ok=True)
    os.chmod(STATE, 0o700)
    write(SAVED, open(RECORD, "rb").read(), 0, 0)
    if os.path.abspath(__file__) != SELF:
        shutil.copyfile(__file__, SELF)
    need(run("systemd-run", "--quiet", "--collect", f"--unit={TIMER}", "--on-active=180",
             "/usr/bin/python3", "-I", SELF, "undo").returncode == 0, "could not arm the undo timer")
    try:
        new = {"version": 2, "length": len(pin), "enabled": True,
               "gatekeeper": {"uid": NATIVE_UID, "secure_user_id": sid, "handle": list(handle)}}
        put_record(json.dumps(new, separators=(",", ":")).encode())
        need(run("systemctl", "start", SOCKET).returncode == 0 and os.path.exists(HARD), "the hardware socket did not start")
        got = denial_check(pin)
        need(got == "confirmed", f"Denial's check through the TEE answered {got}")
        need(run("systemctl", "enable", SOCKET).returncode == 0, "could not enable the socket")
    except BaseException:
        undo()
        raise
    run("systemctl", "stop", TIMER + ".timer")
    print("the lock PIN is checked by the secure hardware now")


def main():
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what not in ("status", "check", "to-hardware", "undo"):
        sys.exit(__doc__)
    need(os.geteuid() == 0, "run it as root")
    if what == "status":
        print("provider:", "hardware" if os.path.lexists(HARD) else "software" if os.path.lexists(SOFT) else "none")
        print("saved software record:", "yes" if os.path.exists(SAVED) else "no")
    elif what == "undo":
        undo()
    else:
        pin = sys.stdin.buffer.readline().strip()
        need(pin.isdigit(), "give the PIN on stdin")
        if what == "to-hardware":
            return to_hardware(pin)
        answer = denial_check(pin)
        print("Denial says:", answer)
        need(answer == "confirmed", "not confirmed")


if __name__ == "__main__":
    try:
        main()
    except Stop as why:
        sys.exit(f"pin-switch: {why}")
