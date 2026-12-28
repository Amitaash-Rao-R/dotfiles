#!/usr/bin/env -S fish --no-config
# Runs the bar, and starts it again if it ever crashes. Ends together with Openbox (logging out).
set bin (path dirname (path resolve (status filename)))
set session (pgrep -n -u (id -u) -x openbox)
for try in (seq 5)
    set began (date +%s)
    tint2 >/dev/null 2>&1
    # its small helpers do not always notice that it is gone
    pkill -f "$bin/bar-"; pkill -f "$bin/power-mode.py\$"
    sleep 1
    test -n "$session"; and kill -0 $session 2>/dev/null; or exit
    # five crashes in a row means something is really wrong, but crashes far apart do not count
    if test (math (date +%s) - $began) -gt 60; exec $bin/run-bar.fish; end
end
notify-send -u critical "The bar keeps crashing" "Press Super+Shift+R to try again"
