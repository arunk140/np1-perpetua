v4: voice calls.

With a SIM in, the phone registers, and mobile data and SMS work. Four new commits add call audio:

- `arm64: dts: qcom: kodiak: add the ADSP's voice services` (MVM, CVS, CVP; they bind only with `CONFIG_SND_SOC_QDSP6_Q6VOICE`, which only spacewar enables)
- `arm64: dts: qcom: sm7325-nothing-spacewar: add the voice call link`
- `ASoC: codecs: tfa987x: add an output switch` (on by default)
- `ASoC: codecs: tfa987x: add a total gain control` (TDMSPKG, inverted)

Tested on real calls: heard both ways on the earpiece and on speaker, including switching between them during a call.

Also rebased onto `perpetua/v7.3` 3fda974c9675 without conflicts. I booted this exact topic on the phone: UFS with ICE, suspend and a call all work.

`devices/config` and `devices/check` exit 0. `tfa987x.c` compiles with `W=1` and no warnings for aston, instantnoodle, ivan, lemonade and pong. The description is updated.

The call userspace (the UCM Voice Call verb and Phonewave's `callaudio`) is not part of this PR; the verb is in the project repo: https://github.com/arunk140/np1-perpetua/blob/main/device/spacewar/rootfs/usr/share/alsa/ucm2/Qualcomm/sm7325/Nothing-Phone-1/VoiceCall.conf
