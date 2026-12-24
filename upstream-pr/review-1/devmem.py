# Root only, and only while the TX macro is runtime-active (clocks on): devmem.py OFF [VALUE]
import mmap, os, struct, sys
BASE = 0x3220000
st = open('/sys/bus/platform/devices/3220000.codec/power/runtime_status').read().strip()
if st != 'active':
    sys.exit('TX macro is %s, refusing to touch MMIO' % st)
off = int(sys.argv[1], 16)
fd = os.open('/dev/mem', os.O_RDWR | os.O_SYNC)
m = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=BASE + (off & ~0xfff))
o = off & 0xfff
rd = lambda: struct.unpack('<I', m[o:o+4])[0]
print('0x%03x = 0x%08x' % (off, rd()))
if len(sys.argv) > 2:
    m[o:o+4] = struct.pack('<I', int(sys.argv[2], 16))
    print('0x%03x <- 0x%s, reads back 0x%08x' % (off, sys.argv[2], rd()))
