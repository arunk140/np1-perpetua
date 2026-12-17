#!/usr/bin/env python3
"""pin-switch.py on a PC, with fake providers in a temporary folder."""
import importlib.util, json, os, pwd, struct, tempfile, types
here = os.path.dirname(os.path.abspath(__file__))
PIN = b"2468"


def case(name, fail=None, want_error=True):
    spec = importlib.util.spec_from_file_location("ps", here + "/pin-switch.py")
    ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)
    with tempfile.TemporaryDirectory() as d:
        ps.USER = pwd.getpwuid(os.getuid()).pw_name
        ps.RECORD, ps.STATE = d + "/lock-pin", d + "/state"
        ps.SAVED, ps.SELF = ps.STATE + "/saved", ps.STATE + "/self.py"
        ps.ENROLLMENT, ps.DROPIN, ps.HARD, ps.SOFT = (d + "/" + n for n in ("enrollment", "dropin", "hard", "soft"))
        ps.os = types.SimpleNamespace(**{k: getattr(os, k) for k in dir(os)})
        ps.os.fchown = lambda *a: None
        old = json.dumps({"version": 2, "length": 4, "enabled": True,
                          "gatekeeper": {"uid": 941003, "secure_user_id": 7, "handle": [1, 2]}}).encode()
        open(ps.RECORD, "wb").write(old)
        open(ps.ENROLLMENT, "wb").write(b"NXGS1\0\0\0" + struct.pack("<QI", 9, 3) + b"abc")
        open(ps.SOFT, "w").close()
        if fail != "package": open(ps.DROPIN, "w").close()
        log = []

        def run(*args, **kw):
            ok, out = True, b""
            log.append(" ".join(args[:3]))
            assert PIN.decode() not in " ".join(args), "PIN in argv"
            if args[0] == "systemctl" and args[1] == "start":
                if fail == "socket": ok = False
                else: open(ps.HARD, "w").close()
            elif args[0] == "systemctl" and args[1] == "disable":
                if os.path.exists(ps.HARD): os.unlink(ps.HARD)
            elif args[:2] == ("systemctl", "enable"): ok = fail != "enable"
            elif args[0] == "runuser":
                sid = json.load(open(ps.RECORD))["gatekeeper"]["secure_user_id"]
                hard = os.path.exists(ps.HARD)
                right = sid == (9 if hard else 7) and not (fail == "denial" and hard)
                if fail == "crash" and hard: raise KeyboardInterrupt
                out = json.dumps({"event": "confirmed" if right else "wrong-pin"}).encode()
            elif ps.WORKER in args:
                out = b"" if fail == "tee" else b"NXGR1\0\0\0" + bytes(101)
            elif args[0] == "systemd-run": ok = fail != "timer"
            return types.SimpleNamespace(returncode=0 if ok else 1, stdout=out)

        ps.run = run
        error = None
        try: ps.to_hardware(PIN if fail != "length" else b"12345")
        except (ps.Stop, KeyboardInterrupt) as e: error = e
        assert bool(error) == want_error, (name, error)
        record, hard = open(ps.RECORD, "rb").read(), os.path.exists(ps.HARD)
        if want_error:
            assert record == old and not hard, name + ": not undone"
        else:
            new = json.loads(record)
            assert hard and new["gatekeeper"] == {"uid": 941003, "secure_user_id": 9, "handle": list(b"abc")}
            assert "systemctl enable qseecom-gatekeeper.socket" in log and log[-1].startswith("systemctl stop")
            assert os.stat(ps.RECORD).st_mode & 0o777 == 0o600
            ps.undo()
            assert open(ps.RECORD, "rb").read() == old and not os.path.exists(ps.HARD)
    print("ok:", name)


case("switch, then undo", want_error=False)
for f in ("package", "length", "tee", "timer", "socket", "denial", "enable", "crash"):
    case("fails at " + f, f)
