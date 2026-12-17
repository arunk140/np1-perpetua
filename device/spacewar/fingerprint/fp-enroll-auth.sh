#!/bin/bash
set -u
cd /home/arun/build
systemctl is-active qseecom-secure-storage.service || exit 1
export STOCK_ENV=32 G3S_DETECT=1 HAT_HELPER="python3 -I /home/arun/build/hat-helper.py"
export G3S_STEPS="1000:10:284:k,1002:9:32,1002:0:28,1002:1:44,1002:2:728:2d4=1,1001:0:180:24=1,1000:0:288:@20=/data/vendor_de/0/fpdata,1000:2:40,1000:3:108:!,1000:4:28"
timeout 60 gfout-hat/goodix-probe --identify gfout/goodixfp64.elf 2>&1 | grep -vE '^[0-9a-f]{8} |^out sizes|transport=0 service=0$|^  0[0-9a-f]{3}:'
echo "probe exit ${PIPESTATUS[0]}"
journalctl -b -u qseecom-secure-storage --no-pager -o cat | tail -4
dmesg | tail -4
