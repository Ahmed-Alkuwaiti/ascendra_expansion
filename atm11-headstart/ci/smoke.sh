#!/usr/bin/env bash
# Boots a dedicated NeoForge 26.1.2 server with only this mod, waits for it to finish starting, stops it, and checks that
# the mod loaded and wrote its config. Run from atm11-headstart/ after `gradle build`.
set -u
mkdir -p run
echo "eula=true" > run/eula.txt
rm -f run/logs/latest.log
(
  for i in $(seq 1 900); do
    if grep -qE "Done \(|For help, type" run/logs/latest.log server_console.log 2>/dev/null; then
      sleep 5
      # open the bonus chest's loot table once, so a broken table shows up here
      echo "execute in minecraft:overworld positioned 0 200 0 run loot spawn ~ ~ ~ loot minecraft:chests/spawn_bonus_chest"
      sleep 5
      echo "stop"; break
    fi
    sleep 1
  done
  sleep 20
) | timeout 1500 gradle runServer --no-daemon --console=plain > server_console.log 2>&1
echo "server exited: $?"
fail=0
grep -q "Head Start loaded" run/logs/latest.log server_console.log || { echo "FAIL the mod did not load"; fail=1; }
grep -qE "Done \(" run/logs/latest.log server_console.log || { echo "FAIL the server did not finish starting"; fail=1; }
if grep -nE "atmheadstart|atm_headstart" run/logs/latest.log | grep -iE "exception|error"; then echo "FAIL errors mention the mod"; fail=1; fi
if [ -f run/config/atm_headstart-common.toml ]; then echo "==== generated config ===="; cat run/config/atm_headstart-common.toml; else echo "FAIL no config file"; fail=1; fi
echo "==== bonus chest loot ===="
grep -iE "Dropped|spawn_bonus_chest" run/logs/latest.log server_console.log | cut -c1-300 | head -10
grep -qiE "Dropped [0-9]+" run/logs/latest.log server_console.log || { echo "FAIL the bonus chest table did not roll"; fail=1; }
echo "==== log lines about the mod ===="
grep -iE "head ?start|atm_headstart" run/logs/latest.log | cut -c1-300 | head -20
[ $fail -eq 0 ] && echo "PASS the server started with Head Start and stopped cleanly"
exit $fail
