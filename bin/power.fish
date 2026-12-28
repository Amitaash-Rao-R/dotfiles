#!/usr/bin/env -S fish --no-config
set bin (path dirname (path resolve (status filename)))
set pick (printf '%s\n' Lock Sleep "Log out" Restart "Shut down" | rofi -dmenu -i -p Power -theme-str 'window { width: 320px; } listview { lines: 5; }')
switch "$pick"
    case Lock;        $bin/lock.fish
    case Sleep;       pgrep -x xss-lock >/dev/null; or begin; $bin/lock.fish & ; sleep 1; end; systemctl suspend
    case "Log out";   openbox --exit
    case Restart;     systemctl reboot
    case "Shut down"; systemctl poweroff
end
