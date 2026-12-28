#!/usr/bin/env -S fish --no-config
# screenshot.fish area | screen
set dir $HOME/Pictures/Screenshots
mkdir -p $dir
set f $dir/(date +%Y-%m-%d_%H-%M-%S).png
sleep 0.2
if test "$argv[1]" = area
    scrot -s -f $f; or exit
else
    scrot $f; or exit
end
test -f $f; or exit
set what "Screenshot saved"
type -q xclip; and xclip -selection clipboard -t image/png -i $f; and set what "Screenshot saved and copied"
notify-send $what (path basename $f)
