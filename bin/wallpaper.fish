#!/usr/bin/env -S fish --no-config
# wallpaper.fish next | restore
set root (path dirname (path dirname (path resolve (status filename))))
source $root/settings.fish
set state $root/.wallpaper
set pics (path filter -f -- $wallpapers/* | string match -ri '.*\.(?:jpe?g|png|webp)$')
if test (count $pics) -eq 0
    type -q xsetroot; and xsetroot -solid "#$panel"
    test "$argv[1]" = next; and notify-send "No wallpapers yet" "Put pictures in $wallpapers"
    exit
end
set now (cat $state 2>/dev/null)
set i (contains -i -- "$now" $pics; or echo 0)
if test "$argv[1]" = next -o $i -eq 0
    set i (math $i % (count $pics) + 1)
end
echo $pics[$i] > $state
feh --no-fehbg --bg-fill $pics[$i]
$root/bin/lock.fish picture &   # the lock screen uses the same picture
disown 2>/dev/null
