#!/bin/sh
# Restart the informational timer if it unexpectedly exits.
while true; do
  /usr/bin/python3 /usr/lib/family-time-guard/timer_linux.py
  code=$?
  [ "$code" -eq 10 ] && exit 0
  sleep 3
done
