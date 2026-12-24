#!/bin/sh
# Root: wait for the panel to go off, set a level while off, read it back when it is on again.
b=/sys/class/backlight/ae94000.dsi.0; e=$(ls /sys/class/drm/card*-DSI-1/enabled); o=/var/tmp/bloff.log
{
  echo "start: $(cat $e) brightness=$(cat $b/brightness)"
  for i in $(seq 1 600); do [ "$(cat $e)" = disabled ] && break; sleep 0.2; done
  echo "screen: $(cat $e)"; sleep 1
  echo 800 > $b/brightness; echo "write 800 while off: exit $?"
  echo "while off: brightness=$(cat $b/brightness) actual=$(cat $b/actual_brightness 2>&1)"
  for i in $(seq 1 600); do [ "$(cat $e)" = enabled ] && break; sleep 0.2; done
  sleep 1.5
  echo "screen: $(cat $e) brightness=$(cat $b/brightness) actual(read from panel)=$(cat $b/actual_brightness 2>&1)"
  echo 1638 > $b/brightness; echo "restored 1638: actual=$(cat $b/actual_brightness)"
  dmesg | grep -i -E "rm692e5|dsi.*(err|fail)" | tail -3
} > $o 2>&1
