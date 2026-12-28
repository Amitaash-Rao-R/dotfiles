#!/usr/bin/env -S fish --no-config
# Locks the screen. "lock.fish picture" makes the background for it ahead of time, so locking itself is instant.
set root (path dirname (path dirname (path resolve (status filename))))
source $root/settings.fish
set shot $root/.lock.png
if test "$argv[1]" = picture
    set size (xrandr 2>/dev/null | string match -rg '^\S+ connected (?:primary )?(\d+x\d+)\+0\+0')[1]
    test -n "$size"; or exit
    rm -f $shot
    $root/bin/backdrop.py $shot $size $bg $text $font (cat $root/.wallpaper 2>/dev/null; or echo none)[1] Locked "Type your password and press Enter" 2>/dev/null
    exit 0
end
if type -q i3lock
    # -n: stay until unlocked   -e: Enter alone is not a wrong try   -f: show how many tries were wrong
    test -s $shot; and exec i3lock -n -e -f -c $bg -i $shot
    exec i3lock -n -e -f -c $bg
end
exec slock
