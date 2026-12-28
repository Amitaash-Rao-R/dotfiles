#!/usr/bin/env fish

# Mousepad goes back to its own colors and font
if string match -q "'forest'" -- (gsettings get org.xfce.mousepad.preferences.view color-scheme 2>/dev/null)
    for k in color-scheme use-default-monospace-font font-name; gsettings reset org.xfce.mousepad.preferences.view $k; end
end
# Takes away every config file apply.fish wrote and puts the old ones back.
set root (path dirname (path resolve (status filename)))
set list $root/.installed
test -f $list; or begin; echo "Nothing to remove."; exit; end
for f in (cat $list)
    # a folder in the list is one apply.fish made for icons
    if string match -q "$HOME/.local/share/icons/?*" -- $f; rm -rf -- $f; else; rm -f -- $f; end
    set b $root/backup/(string replace "$HOME/" '' -- $f)
    if test -f $b; cp $b $f; echo "Restored $f"; else; echo "Removed  $f"; end
    # remove the folder too, but only when it is empty
    set d (path dirname $f)
    while test $d != $HOME -a $d != $HOME/.config; and rmdir $d 2>/dev/null; set d (path dirname $d); end
end
pkill -f 'bin/awake.py'
pkill -f 'bin/screens.py'
$root/bin/thunar-terminal.py --undo
for k in prefer-dark-theme style-scheme; gsettings reset org.gnome.meld $k 2>/dev/null; end
rm -rf $list $root/.shortcuts $root/.icons $root/.lock.png $root/backup
echo
if test -d /usr/share/themes/dotfiles-login
    echo "The login screen is separate. To put it back too:  $root/login.fish --remove"
    echo
end
if test -f /etc/udev/rules.d/90-dotfiles-fan.rules
    echo "The fan permission is separate. To take it back too:  $root/fan.fish --remove"
    echo
end
type -q pacman; or exit
echo "Packages added for this setup. Remove the ones you don't use elsewhere:"
echo "  sudo pacman -Rs "(string join ' ' (for p in (string match -v -r '^(python|python-gobject|libpulse|xorg-xset)$' < $root/packages.txt); pacman -Q $p >/dev/null 2>&1; and echo $p; end))
