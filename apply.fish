#!/usr/bin/env fish
# Builds the real config files from settings.fish, keys.fish and templates/.
# Safe to run again and again. Files that were there before are kept in backup/.

set -g root (path dirname (path resolve (status filename)))
set -g bin $root/bin
set -g cfg $HOME/.config
set -g list $root/.installed
for f in settings keys
    test -f $root/my-$f.fish; and continue
    printf '%s\n' "# Your own $f. Updates never touch this file, and it wins over $f.fish." "# Copy a line from $f.fish here and change it, then press Super+Shift+R." > $root/my-$f.fish
end
# ---- look for mistakes first: then nothing is changed at all
function wrong
    echo "Nothing was changed."; printf '  %s\n' $argv
    contains -- --notify $flags; and notify-send -u critical "Settings not applied" "$(string join \n -- $argv)"
    exit 1
end
set -g flags $argv
for f in my-settings my-keys
    set -l said (fish --no-config -n $root/$f.fish 2>&1); or wrong "$f.fish has a mistake: "(string replace -r '.*\.fish ' '' -- $said[1])
end
source $root/settings.fish
set -g bad
for n in bg panel border hover text dim quiet accent on_accent title outline outline_off ring warn folder folder_back btn_min btn_max btn_close btn_icon
    string match -qr '^[0-9a-fA-F]{6}$' -- "$$n"; or set -a bad "$n: \"$$n\" is not a color. Use 6 characters, like bccfa3"
end
for n in size_ui size_big size_term size_title gap border_w grip workspaces popup_top bar_height bar_names bar_icon bar_task_w lock_after repeat_delay repeat_speed
    string match -qr '^\d+(\.\d+)?$' -- "$$n"; or set -a bad "$n: \"$$n\" is not a number"
end
for n in edge_lock tap_to_click natural_scroll
    contains -- "$$n" yes no; or set -a bad "$n: \"$$n\" should be yes or no"
end
contains -- "$buttons" left right; or set -a bad "buttons: \"$buttons\" should be left or right"
test (count $bad) -gt 0; and wrong $bad

function xml; string replace -a '&' '&amp;' -- $argv[1] | string replace -a '<' '&lt;' | string replace -a '>' '&gt;'; end

# ---- shortcuts
set -g keys_xml
set -g keys_txt
set -g keys_seen
function key -a combo what action
    if contains -- (string lower -- $combo) $keys_seen
        test "$keys_from" = mine; and echo "my-keys.fish: $combo is used twice, so the second one was skipped."
        return
    end
    set -ga keys_seen (string lower -- $combo)
    set -ga keys_xml "  <keybind key=\"$combo\">$action</keybind>"
    set -l nice (string replace -r '^XF86(Audio|Mon)?' '' -- $combo | string replace W- 'Super + ' | string replace C- 'Ctrl + ' | string replace A- 'Alt + ' | string replace S- 'Shift + ' | string replace Return Enter | string replace slash / | string replace grave \` | string replace space Space)
    set -l last (string split ' + ' -- $nice)
    if test (string length -- $last[-1]) -eq 1; set last[-1] (string upper -- $last[-1]); end
    set -ga keys_txt (string join ' + ' -- $last)\t$what
end
set -g menu_keys Escape Control+g Control+bracketleft
function run -a combo what cmd
    # the shortcut that opens a menu also closes it
    if string match -qr 'rofi |/(wifi-menu|control|shortcuts|power)\.fish|clipboard\.py pick' -- "$cmd"
        set -ga menu_keys (string replace W- Super+ -- $combo | string replace C- Control+ | string replace A- Alt+ | string replace S- Shift+)
    end
    key $combo $what "<action name=\"Execute\"><command>"(xml "$cmd")"</command></action>"
end
function snap -a where
    set -l un '<action name="UnmaximizeFull"/>'
    switch $where
        case center;      echo $un'<action name="MoveResizeTo"><x>center</x><y>center</y><width>60%</width><height>70%</height></action>'
        case left;        echo $un'<action name="MoveResizeTo"><x>0</x><y>0</y><width>50%</width><height>100%</height></action>'
        case right;       echo $un'<action name="MoveResizeTo"><x>-0</x><y>0</y><width>50%</width><height>100%</height></action>'
        case topleft;     echo $un'<action name="MoveResizeTo"><x>0</x><y>0</y><width>50%</width><height>50%</height></action>'
        case topright;    echo $un'<action name="MoveResizeTo"><x>-0</x><y>0</y><width>50%</width><height>50%</height></action>'
        case bottomleft;  echo $un'<action name="MoveResizeTo"><x>0</x><y>-0</y><width>50%</width><height>50%</height></action>'
        case bottomright; echo $un'<action name="MoveResizeTo"><x>-0</x><y>-0</y><width>50%</width><height>50%</height></action>'
    end
end
set -g keys_from mine
source $root/my-keys.fish
set -g keys_from standard
source $root/keys.fish
printf '%s\n' $keys_txt > $root/.shortcuts

# ---- values worked out from the settings
set -g size_small (math $size_ui - 1)
set -g gtk_font "$font $size_ui"
set -g names_xml "<name>"(string join "</name><name>" (seq $workspaces))"</name>"
if test "$buttons" = left; set -g title_layout CIML; else; set -g title_layout LIMC; end
set -g task_h (math $bar_height - 10)
set -g task_pad (math -s0 "max(0, ($task_h - $bar_icon) / 2)")
set -g size_glyph (math $size_big + 6)
test "$edge_lock" = yes; and set -g edge_strength 10000; or set -g edge_strength 0
# the icons in the bar get equally wide boxes; 8 is only used when they can't be measured
set -l pads ($bin/icon-widths.py $size_big $size_glyph)
set -g pad_apps (test -n "$pads[1]"; and echo $pads[1]; or echo 8)
set -g pad_power (test -n "$pads[2]"; and echo $pads[2]; or echo 8)
set -g menu_keys (string join , $menu_keys)
# Qt apps: with qt6ct they get the exact colors, without it only a dark grey. The name qt5ct is understood by both versions.
set -g home $HOME
set -g qt_theme gtk3
if type -q qt6ct
    # an old Qt 5 without its own helper would come out light, so then everything stays on the simple way
    path is /usr/lib/libQt5Gui.so.5; and not type -q qt5ct; or set qt_theme qt5ct
end
set -g qt_extra ""; set -g qt_dir ""
set -g icon_theme $icons
test -f /usr/share/icons/$icons/index.theme; and set icon_theme dotfiles
set -g names home icon_theme qt_theme qt_extra qt_dir folder_back menu_keys pad_apps pad_power edge_strength task_h task_pad size_glyph title_layout size_title btn_min btn_max btn_close btn_icon names_xml bg panel border hover title outline outline_off grip text dim quiet icons accent on_accent ring warn font font_mono size_ui size_small size_big size_term gap border_w workspaces popup_top bar_height bar_names bar_task_w clock clock_tip terminal files browser bin gtk_font

set -g written
# ---- write one file: fill in @name@, back up what was there, remember it
function put -a from to
    set -l out (cat $root/templates/$from | string collect)
    if string match -q '*@keys@*' -- $out
        set out (string replace '@keys@' (string join \n -- $keys_xml | string collect) -- $out | string collect)
    end
    for n in $names
        set out (string replace -a "@$n@" "$$n" -- $out | string collect)
    end
    set -l missed (string match -r '@[a-z_]+@' -- $out)
    if test -n "$missed"; echo "$from: unknown setting $missed[1]"; exit 1; end
    mkdir -p (path dirname $to)
    if test -e $to; and not contains -- $to (cat $list 2>/dev/null)
        set -l b $root/backup/(string replace "$HOME/" '' -- $to)
        mkdir -p (path dirname $b); cp $to $b
        echo "Backed up the old $to"
    end
    contains -- $to (cat $list 2>/dev/null); or echo $to >> $list
    set -ga written $to
    printf '%s\n' $out > $to
end

put openbox-rc.xml      $cfg/openbox/rc.xml
put openbox-menu.xml    $cfg/openbox/menu.xml
put openbox-autostart   $cfg/openbox/autostart
put openbox-themerc     $HOME/.themes/dotfiles/openbox-3/themerc
for b in iconify max max_toggled close
    put button-$b.xbm   $HOME/.themes/dotfiles/openbox-3/$b.xbm
end
put tint2rc             $cfg/tint2/tint2rc
put rofi.rasi           $cfg/rofi/config.rasi
put dunstrc             $cfg/dunst/dunstrc
put alacritty.toml      $cfg/alacritty/alacritty.toml
put gtk.ini             $cfg/gtk-3.0/settings.ini
put gtk.ini             $cfg/gtk-4.0/settings.ini
put openbox-environment $cfg/openbox/environment
# Qt apps, if theme-all.fish installed the helper for them
for v in 5 6
    type -q qt"$v"ct; or continue
    set -g qt_extra (test $v = 6; and echo ", #ff$accent")
    set -g qt_dir $cfg/qt"$v"ct/qss
    put qt-check.xpm $qt_dir/check.xpm
    put qt"$v"ct.conf $cfg/qt"$v"ct/qt"$v"ct.conf
    put qt-colors.conf $cfg/qt"$v"ct/colors/forest.conf
    put qt-square.qss $cfg/qt"$v"ct/qss/square.qss
end
put portals.conf        $cfg/xdg-desktop-portal/portals.conf
put fish_title.fish     $cfg/fish/functions/fish_title.fish
put hidden.desktop      $cfg/autostart/nm-applet.desktop
put hidden.desktop      $cfg/autostart/pasystray.desktop
put gtk4.css            $cfg/gtk-4.0/gtk.css
put gtk3.css            $cfg/gtk-3.0/gtk.css
mkdir -p $wallpapers

put editor-colors.xml $HOME/.local/share/gtksourceview-4/styles/forest.xml

# ---- VirtualBox: dark machine windows
type -q VirtualBox; and put virtualbox.desktop $HOME/.local/share/applications/virtualbox.desktop

# ---- Firefox: colors go into the profile it is using
for ini in $cfg/mozilla/firefox/installs.ini $HOME/.mozilla/firefox/installs.ini
    test -f $ini; or continue
    for p in (string match -rg '^Default=(.+)' < $ini)
        string match -q '/*' -- $p; or set p (path dirname $ini)/$p
        test -d $p; or continue
        put firefox.css $p/chrome/userChrome.css
        # this switch makes Firefox read that file. If you had a user.js, its lines are kept.
        put firefox-user.js $p/user.js
        set -l b $root/backup/(string replace "$HOME/" '' -- $p/user.js)
        test -f $b; and cat $b >> $p/user.js
    end
end

# ---- files an older version wrote that are not needed any more
for f in (cat $list)
    contains -- $f $written; or string match -q "$HOME/.local/share/icons/*" -- $f; and continue
    rm -f -- $f; rmdir (path dirname $f) 2>/dev/null
    test -f $root/backup/(string replace "$HOME/" '' -- $f); and mkdir -p (path dirname $f); and cp $root/backup/(string replace "$HOME/" '' -- $f) $f
    string match -v -- $f (cat $list) > $list.new; mv $list.new $list
end
# the same for this folder itself: unpacking an update adds files but never takes old ones away
rm -f $root/templates/picom.conf $root/bin/calendar.py; rm -rf $root/bin/__pycache__

# ---- icons: a theme of its own, "dotfiles". It is the one from settings.fish (links to it, nothing is copied) with a few icons replaced.
# It needs its own name, because newer apps ignore changed icons in your home folder when the system has a theme with the same name.
function own_folder -a dir       # e.g. 22x22/panel: from one link to a real folder full of links, so single icons can be replaced
    rm -f $icon_dst/$dir; and mkdir -p $icon_dst/$dir; and ln -s $icon_src/$dir/* $icon_dst/$dir/
end
set -g icon_src /usr/share/icons/$icons
set -g icon_dst $HOME/.local/share/icons/dotfiles
# made again only when a color, the icon theme or this part changed
set -l made "1 $icons $text $folder $folder_back $on_accent $panel $quiet "(path mtime $icon_src $icon_src/index.theme $icon_src/icon-theme.cache 2>/dev/null | string join ' ')
if test $icon_theme = dotfiles; and test "$made" != "$(cat $icon_dst/.made 2>/dev/null)"
    test -d $icon_dst; or echo "Making the icons, this takes a few seconds the first time ..."
    rm -rf $icon_dst; and mkdir -p $icon_dst
    for d in (path filter -d -- $icon_src/*)
        set -l name (path basename $d)
        if string match -q '*@*' $name; and test -L $d
            cp -P $d $icon_dst/           # 22x22@2x is a link to 22x22
        else
            mkdir $icon_dst/$name; and ln -s $d/* $icon_dst/$name/
        end
    end
    sed -E "s/^Name=.*/Name=dotfiles/; s/^Inherits=.*/Inherits=$icons,hicolor/" $icon_src/index.theme > $icon_dst/index.theme
    # the "off" icons are almost invisible on a dark bar, so make brighter ones
    for dir in {16x16,22x22,24x24}/panel symbolic/status
        set found (path filter -f -- $icon_src/$dir/*.svg | string match -ri '.*/[^/]*(?:disabled|offline|-off|muted|disconnect|inactive|no-connection|unavailable|invisible|away|paused|blueman)[^/]*\.svg')
        test (count $found) -gt 0; or continue
        own_folder $dir
        cp -L --remove-destination $found $icon_dst/$dir/
        sed -E -i 's/opacity: ?0?\.[1-5][0-9]*/opacity:0.9/g; s/opacity="0?\.[1-5][0-9]*"/opacity="0.9"/g; s/#dfdfdf/#'$text'/g' $icon_dst/$dir/(path basename $found)
    end
    # folders in the green of settings.fish instead of blue
    for size in 22x22 24x24 32x32 48x48 64x64 96x96 128x128
        set blue_all $icon_src/$size/places/*.svg
        test (count $blue_all) -gt 0; or continue
        set real (path resolve -- $blue_all)
        set found
        for i in (seq (count $blue_all)); string match -q '*blue*' -- (path basename $real[$i]); and set -a found $blue_all[$i]; end
        test (count $found) -gt 0; or continue
        own_folder $size/places
        cp -P --remove-destination $found $icon_dst/$size/places/
        sed -E -i "s/#5294e2/#$folder/gI; s/#4877b1/#$folder_back/gI; s/#1d344f/#$on_accent/gI" (path filter -f -- $icon_dst/$size/places/*blue*.svg | path filter -v -l)
    end
    # the picture for songs without a cover
    if test -d $icon_dst/48x48/status
        own_folder 48x48/status
        put no-cover.svg $icon_dst/48x48/status/rhythmbox-missing-artwork.svg
    end
    # an index, so apps start as fast as with the original
    type -q gtk-update-icon-cache; and gtk-update-icon-cache -q -f -i $icon_dst 2>/dev/null
    echo $made > $icon_dst/.made
end
# older versions put changed icons in a folder with the name of the system's theme
set -l old_icons (string match "$HOME/.local/share/icons/*" < $list | string match -v "$icon_dst*")
if test (count $old_icons) -gt 0; rm -rf -- $old_icons; end
string match -v "$HOME/.local/share/icons/*" < $list > $list.new; mv $list.new $list
test -d $icon_dst; and echo $icon_dst >> $list

# ---- apps that keep their own settings
# Mousepad: only what you have not changed yourself
if contains color-scheme (gsettings list-keys org.xfce.mousepad.preferences.view 2>/dev/null)
    set -l pad org.xfce.mousepad.preferences.view
    if string match -q "'none'" -- (gsettings get $pad color-scheme)
        gsettings set $pad color-scheme forest
        gsettings set $pad use-default-monospace-font false
        gsettings set $pad font-name "$font_mono $size_term"
    end
end
$bin/thunar-terminal.py $terminal
if contains prefer-dark-theme (gsettings list-keys org.gnome.meld 2>/dev/null)
    gsettings set org.gnome.meld prefer-dark-theme true
    # its text colors too, unless you picked some yourself
    if string match -q "'classic'" -- (gsettings get org.gnome.meld style-scheme 2>/dev/null)
        gsettings set org.gnome.meld style-scheme oblivion
    end
end

for app in $terminal $files $browser
    type -q $app; or echo "Note: $app is not installed (see settings.fish)."
end

# ---- reload whatever is running
if set -q DISPLAY
    # the bar has its own speaker and Wi-Fi icons now
    pkill -x nm-applet; pkill -x pasystray
    pgrep -x openbox >/dev/null; and openbox --reconfigure 2>/dev/null
    $bin/snap.py desktops $workspaces
    $root/autostart.fish --services
    $bin/lock.fish picture
    if pgrep -x tint2 >/dev/null; pkill -USR1 -x tint2; end
    # a reload turns notifications back on, so remember if they were off; older versions of dunst can only be restarted
    if pgrep -x dunst >/dev/null
        set -l level (dunstctl get-pause-level 2>/dev/null)
        dunstctl reload >/dev/null 2>&1; or pkill -x dunst
        test "$level" -gt 0 2>/dev/null; and dunstctl set-pause-level $level
    end
    contains -- --notify $argv; and notify-send "Settings applied"
end
echo "Done: "(count (cat $list))" config files written. The list is in $list"
