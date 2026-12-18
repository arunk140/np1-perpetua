# Modem

Brought up 2026-12-17 without a SIM (none available to test with).

Stack, as on every phonewave phone: **dmail** (phonewave's modem service, replaces ModemManager;
Denial's Calls/Messages talk to it), whose `modem-setup` starts `rmtfs` (**read-only**, `-r -P`: the
modem's EFS writes stay in memory, `modemst1/modemst2/fsg/fsc` never change) and `tqftpserv`, then
boots the `modem` remoteproc from `qcom/sm7325/nothing/spacewar/dsp/modem.mdt` (stock `modem_b`).

Phone-specific: `device/spacewar/tail/dmail/device.toml` (boot tail; `/etc/dmail/device.toml` overrides):
SM7325 IPA v4.11 endpoints `rx = 2` (AP_MODEM_TX), `tx = 16` (AP_MODEM_RX), in the order vili's working
SM8350 file uses. `rmtfs_mem` stays where upstream's DT put it (`0xf8500000`, 6 MiB).

`systemctl enable dmail` (the package ships it disabled). `arun` is in `dmail`.

## Without a SIM

`dmailctl status`: modem online, **both IMEIs valid**, SIM 1/2 empty, network searching (sees 404-92,
signal 95%). `dmailctl services` lists WDS, DMS, NAS, WMS, Voice, UIM, LOC, IMS, IMSA, PDC, DPM, WDA.

tqftpserv's "failed to open ota_firewall/ruleset" and "mcfg.tmp" are files the modem asks for before
it has written them; harmless.

## Not tested (needs a SIM)

Registration, calls, SMS, mobile data (`dmailctl data up APN`), VoLTE (`[ims]` in device.toml, not set).
Partition backups of the EFS: `vault/spacewar/backup/parts/{modemst1,modemst2,fsg,fsc,persist}.img`.

## GPS (2026-12-18)
- dmail drives the modem's GNSS engine over QMI LOC (`dmailctl location`, up to 15 min).
- Indoors, on boot-fp6: engine unlocks, time injected, session starts, 26 satellites predicted
  (orbit data present), **0 tracked** in 90 s; only the network's coarse position (±1090 km).
  Most likely just indoors. Stock dtbo has no GNSS/LNA node: the modem runs the antenna path.
- GeoClue is installed but inactive until a client asks; dmail feeds it through its NMEA socket.
- Next: run `dmailctl location` with the phone by a window or outside (Wi-Fi SSH).
