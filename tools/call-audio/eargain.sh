#!/bin/sh
# Run as root: eargain.sh TDMSPKG(0-15, higher is quieter, stock 6) [INPLEV 0|1]
# Earpiece (top) amp only, 0x34 on i2c-2. Until the next reboot.
g=${1:-6}; l=${2:-0}
v=$(( (0x0180 & ~0x03c0) | (g << 6) )); i2ctransfer -f -y 2 w3@0x34 0x5f $(( v >> 8 )) $(( v & 0xff ))
if [ "$l" = 1 ]; then i2ctransfer -f -y 2 w3@0x34 0x02 0x06 0x38; else i2ctransfer -f -y 2 w3@0x34 0x02 0x06 0x28; fi
echo "earpiece: TDMSPKG=$g INPLEV=$l  reg5f=$(i2ctransfer -f -y 2 w1@0x34 0x5f r2) reg02=$(i2ctransfer -f -y 2 w1@0x34 0x02 r2)"
