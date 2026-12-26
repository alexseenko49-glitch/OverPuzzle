#!/bin/bash
# Проверка на эмуляторе: установить, запустить, сделать ход.
adb install -r OverPuzzle.apk || exit 1
adb logcat -c
adb shell am start -n "$(adb shell cmd package resolve-activity --brief com.overpuzzle.game | tail -1 | tr -d '\r')" --ez test true
for i in $(seq 80); do adb logcat -d -s OverPuzzleTest:V AndroidRuntime:E > android.log; grep -q RESULT android.log && break; sleep 3; done
adb exec-out screencap -p > android.png
tail -30 android.log
grep -q 'RESULT "Board 2"' android.log
