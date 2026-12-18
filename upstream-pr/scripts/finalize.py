#!/usr/bin/env python3
"""Build the single PR branch `spacewar-pr` from `spacewar-haptics-glyph`.

Run inside the linux-perpetua worktree. Cherry-picks every commit on top of
origin/perpetua/v7.3 and, by subject, fixes up the ones the user's answers
of 2026-12-18 change:
  - the three new bindings get the maintainer address and Link: trailers
  - the fdt-handoff node names the stock trees (reconstructed)
  - the AW21018 driver is authored by notrealOS
  - drivers and device-tree commits link the references they were built from
"""
import re
import subprocess
import sys

BASE = "origin/perpetua/v7.3"
SRC = "spacewar-haptics-glyph"
DST = "spacewar-pr"
EMAIL = "Arun Khanchandani <arunk140@gmail.com>"
NR = "https://github.com/notrealOS/NotrealOS/blob/041259584082c7db7a36adb8fba31e15d2b7edd3"
NOS = "https://github.com/NothingOSS/android_kernel_msm-5.4_nothing_sm7325"
ARCHIVE = "https://github.com/spike0en/Spacewar_Archive"
NOTREAL_AUTHOR = "notrealOS <53965041+notrealdotmp4@users.noreply.github.com>"

LINKS = {
    "dt-bindings: input: touchscreen: document the FocalTech FT3680": [
        NOS + "/tree/sm7325/s/drivers/input/touchscreen/focaltech_touch"],
    "Input: add FocalTech FT3680 SPI touchscreen driver": [
        NOS + "/tree/sm7325/s/drivers/input/touchscreen/focaltech_touch"],
    "dt-bindings: misc: document the Goodix G3S fingerprint platform control": [
        NOS, ARCHIVE],
    "arm64: dts: qcom: sm7325-nothing-spacewar: boot arguments and fdt-handoff": [
        ARCHIVE],
    "arm64: dts: qcom: sm7325-nothing-spacewar: FocalTech FT3680 touchscreen": [
        ARCHIVE],
    "dt-bindings: leds: document the Awinic AW21018": [
        NR + "/spacewar-fixes/kernel/drivers/leds-aw21018/leds-aw21018.c", NOS],
    "leds: add Awinic AW21018 driver": [
        NR + "/spacewar-fixes/kernel/drivers/leds-aw21018/leds-aw21018.c", NOS],
    "Input: qcom-spmi-haptics - accept FF_RUMBLE, cap FIFO drive voltage": [
        NR + "/system/haptics/pm8350b-haptics.c"],
    "arm64: dts: qcom: sm7325-nothing-spacewar: haptics and Glyph lights": [
        NR + "/spacewar-fixes/kernel/0001-arm64-dts-qcom-sm7325-nothing-spacewar-notrealOS.patch",
        ARCHIVE],
}

HANDOFF_SUBJECT = "arm64: dts: qcom: sm7325-nothing-spacewar: boot arguments and fdt-handoff"
HANDOFF_NOTE = """
The stock tree is reconstructed, as this phone has run only Linux for a
while: for its SoC (socinfo id 475, 0x1db) the bootloader picks the
"Yupik SoC" base tree from vendor_boot and applies the "Yupik QRD"
dtbo overlay. Both models are listed, as either may end up at the root;
the bootloader's own boot arguments cannot be read back once the
handoff has run, so none are matched.
"""
AW_SUBJECT = "leds: add Awinic AW21018 driver"
AW_BODY = """leds: add Awinic AW21018 driver

An 18-channel, 12-bit PWM LED driver on I2C. The Nothing Phone (1)
drives its Glyph lights with it.

Written by notrealOS for their Nothing Phone (1) port, after Nothing's
downstream leds_aw210xx.c; taken unchanged apart from a line in the
header naming where it comes from, with Kconfig, Makefile and
MAINTAINERS entries.
"""


def git(*args, **kw):
    return subprocess.run(["git", *args], check=True, text=True,
                          capture_output=True, **kw).stdout


def with_links(msg, links):
    """Adds Link: trailers before the last paragraph's trailers."""
    paras = msg.rstrip("\n").split("\n\n")
    last = paras[-1].split("\n")
    if all(re.match(r"^[A-Z][A-Za-z-]+: ", l) for l in last):
        body, tail = paras[:-1], last
    else:
        body, tail = paras, []
    new = ["Link: " + u for u in links if "Link: " + u not in tail]
    return "\n\n".join(body) + "\n\n" + "\n".join(new + tail) + "\n"


def edit_file(path, old, new):
    s = open(path).read()
    if new in s:
        return False
    if s.count(old) != 1:
        sys.exit(f"{path}: expected one {old!r}")
    open(path, "w").write(s.replace(old, new))
    return True


def main():
    commits = git("rev-list", "--reverse", f"{BASE}..{SRC}").split()
    git("checkout", "-q", "-B", DST, BASE)
    for c in commits:
        git("cherry-pick", "--allow-empty", c)
        subject = git("log", "-1", "--format=%s").strip()
        msg = git("log", "-1", "--format=%B")
        changed = False
        for path in ["Documentation/devicetree/bindings/input/touchscreen/focaltech,ft3680.yaml",
                     "Documentation/devicetree/bindings/leds/awinic,aw21018.yaml",
                     "Documentation/devicetree/bindings/misc/goodix,g3s.yaml"]:
            try:
                in_commit = path in git("show", "--name-only", "--format=", "HEAD").split()
            except subprocess.CalledProcessError:
                in_commit = False
            if in_commit:
                changed |= edit_file(path, "Arun Khanchandani <TODO-email>", EMAIL)
                git("add", path)
        if subject == HANDOFF_SUBJECT:
            dts = "arch/arm64/boot/dts/qcom/sm7325-nothing-spacewar.dts"
            changed |= edit_file(dts, '\t\t\tstock-compatible = "qcom,yupik";\n',
                                 '\t\t\tstock-compatible = "qcom,yupik";\n'
                                 '\t\t\tstock-model = "Qualcomm Technologies, Inc. Yupik QRD",\n'
                                 '\t\t\t\t      "Qualcomm Technologies, Inc. Yupik SoC";\n')
            git("add", dts)
            if "reconstructed" not in msg:
                parts = msg.rstrip("\n").split("\n\n")
                msg = "\n\n".join(parts[:-1]) + "\n" + HANDOFF_NOTE + "\n" + parts[-1] + "\n"
        if subject == AW_SUBJECT:
            trailers = msg.rstrip("\n").split("\n\n")[-1]
            msg = AW_BODY + "\n" + trailers + "\n"
        if subject in LINKS:
            msg = with_links(msg, LINKS[subject])
        args = ["commit", "-q", "--amend", "--allow-empty", "-F", "-"]
        if subject == AW_SUBJECT:
            args += ["--author", NOTREAL_AUTHOR]
        subprocess.run(["git", *args], input=msg, text=True, check=True)
    print(git("log", "--oneline", f"{BASE}..{DST}"))


if __name__ == "__main__":
    main()
