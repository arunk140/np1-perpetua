# As a user in the input group: python3 rumble.py  -> uploads and plays three FF_RUMBLE effects
import os, glob, struct, fcntl, time
dev = None
for d in glob.glob('/sys/class/input/event*'):
    if 'haptic' in open(d + '/device/name').read().lower():
        dev = '/dev/input/' + os.path.basename(d); ff = open(d + '/device/capabilities/ff').read().split()
print('device', dev, 'ff caps', ff)
bits = int(''.join(x.rjust(16, '0') for x in ff), 16)
print('FF_RUMBLE advertised:', bool(bits >> 0x50 & 1), ' FF_PERIODIC:', bool(bits >> 0x51 & 1))
fd = os.open(dev, os.O_RDWR)
EVIOCSFF = 0x40304580
for name, strong, weak in (('equal', 0xC000, 0xC000), ('strong only', 0xC000, 0), ('weak only', 0, 0xC000)):
    eff = bytearray(struct.pack('<HhHHHHH2x', 0x50, -1, 0, 0, 0, 400, 0) + struct.pack('<HH', strong, weak) + bytes(28))
    fcntl.ioctl(fd, EVIOCSFF, eff, True)
    eid = struct.unpack_from('<h', eff, 2)[0]
    os.write(fd, struct.pack('<qqHHi', 0, 0, 0x15, eid, 1))
    print('played', name, 'id', eid); time.sleep(1.2)
    fcntl.ioctl(fd, 0x40044581, eid)  # EVIOCRMFF
