#!/usr/bin/env fish
# Gives the login screen the same look. It belongs to the system, so this asks for your password.
#   login.fish            set it up (run again after changing colors or wallpaper)
#   login.fish --remove   put the old login screen back
set root (path dirname (path resolve (status filename)))
source $root/settings.fish
set conf /etc/lightdm/slick-greeter.conf
set theme /usr/share/themes/dotfiles-login
set pic /usr/share/backgrounds/dotfiles-login.png
set user_list /etc/lightdm/lightdm.conf.d/50-dotfiles.conf

if test "$argv[1]" = --remove
    sudo rm -rf $theme $pic $user_list
    if test -f $conf.before-dotfiles; sudo mv $conf.before-dotfiles $conf; else if grep -qs 'dotfiles/login.fish' $conf; sudo rm -f $conf; end
    echo "The login screen is back to how it was."
    exit
end
type -q slick-greeter; or test -x /usr/bin/slick-greeter -o -x /usr/sbin/slick-greeter; or begin; echo "slick-greeter is not installed, so nothing was changed."; exit 1; end

set tmp (mktemp -d)
for pair in login.conf:slick-greeter.conf login-gtk.css:gtk.css
    set p (string split : -- $pair)
    set out (cat $root/templates/$p[1] | string collect)
    for n in bg panel hover border text ring accent on_accent icons font size_ui clock
        set out (string replace -a "@$n@" "$$n" -- $out | string collect)
    end
    printf '%s\n' $out > $tmp/$p[2]
end
if grep -q '@[a-z_]*@' $tmp/slick-greeter.conf $tmp/gtk.css; echo "A setting is missing, so nothing was changed."; exit 1; end
set size (xrandr 2>/dev/null | string match -rg '^\S+ connected (?:primary )?(\d+x\d+)\+0\+0')[1]
test -n "$size"; or set size 1920x1080
# without the picture the login screen simply shows the plain color
$root/bin/backdrop.py $tmp/login.png $size $bg $text $font (cat $root/.wallpaper 2>/dev/null; or echo none)[1] 2>/dev/null

# the old file is kept once, and nothing else on the system is changed
if test -f $conf; and not grep -q 'dotfiles/login.fish' $conf; sudo cp $conf $conf.before-dotfiles; or exit 1; end
sudo install -Dm644 $tmp/gtk.css $theme/gtk-3.0/gtk.css; or exit 1
test -s $tmp/login.png; and sudo install -Dm644 $tmp/login.png $pic
sudo install -Dm644 $tmp/slick-greeter.conf $conf; or exit 1
# Debian hides the list of users, so you would have to type your name
if test -f /usr/share/lightdm/lightdm.conf.d/01_debian.conf
    begin; echo "[Seat:*]"; echo greeter-hide-users=false; end > $tmp/users.conf
    sudo install -Dm644 $tmp/users.conf $user_list; or exit 1
end
rm -r $tmp
echo "Done. You will see it the next time you log out."
