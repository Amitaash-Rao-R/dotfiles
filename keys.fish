# The standard shortcuts. Updates replace this file.
# To change or add one, write it in my-keys.fish: that file is yours and wins over this one.
# After a change press Super+Shift+R.
#
#   key  KEYS  "What it does"  '<openbox action/>'     a window action
#   run  KEYS  "What it does"  'command'               start something
#
# W = Super, A = Alt, C = Ctrl, S = Shift.   Example: W-S-q = Super+Shift+q
# Super+/ shows this list on screen.

# ---- apps
run W-Return       "Terminal"                    "$terminal"
run W-d            "App launcher"                "rofi -show drun"
run A-space        "App launcher"                "rofi -show drun"
run W-e            "Files"                       "$files"
run W-S-w          "Browser"                     "$browser"
run W-w            "Wi-Fi networks"              "$bin/wifi-menu.fish"
run W-b            "Bluetooth"                   "blueman-manager"
run W-grave        "Drop-down terminal"          "$bin/snap.py dropdown $terminal"
run W-v            "Clipboard history"           "$bin/clipboard.py pick"
run W-a            "Calendar"                    "$bin/month.py"
run W-x            "Control center"              "$bin/control.fish"
run W-S-a          "Stay awake on / off"         "$bin/awake.py toggle"
run W-S-m          "Next power mode"             "$bin/power-mode.py next"
run W-S-f          "Fan: automatic / full speed" "$bin/power-mode.py fan"
run W-S-p          "Color picker"                "$bin/pick-color.py"
run W-p            "Screens: panel"              "$bin/screens.py panel"
run W-slash        "This shortcut list"          "$bin/shortcuts.fish"

# ---- windows
key W-q            "Close window"                '<action name="Close"/>'
key A-F4           "Close window"                '<action name="Close"/>'
key W-f            "Fullscreen"                  '<action name="ToggleFullscreen"/>'
key W-m            "Maximize / restore"          '<action name="ToggleMaximize"/>'
key W-n            "Minimize"                    '<action name="Iconify"/>'
run W-Left         "Snap left"                   "$bin/snap.py key left"
run W-Right        "Snap right"                  "$bin/snap.py key right"
run W-Up           "Maximize / snap up"          "$bin/snap.py key up"
run W-Down         "Restore / minimize"          "$bin/snap.py key down"
run W-S-Left       "Move to left screen"         "$bin/snap.py screen left"
run W-S-Right      "Move to right screen"        "$bin/snap.py screen right"
key A-Tab          "Next window"                 '<action name="NextWindow"><bar>no</bar><raise>yes</raise><finalactions><action name="Focus"/><action name="Raise"/><action name="Unshade"/></finalactions></action>'
key A-S-Tab        "Previous window"             '<action name="PreviousWindow"><bar>no</bar><raise>yes</raise><finalactions><action name="Focus"/><action name="Raise"/><action name="Unshade"/></finalactions></action>'
key W-S-d          "Show desktop"                '<action name="ToggleShowDesktop"/>'

# ---- workspaces
key W-Tab          "Previous workspace"          '<action name="GoToDesktop"><to>last</to></action>'
# the last one is the other screen (HDMI, DisplayPort) while one is plugged in; the others bring you back from it
set back "<action name=\"Execute\"><command>"(xml "sh -c 'test -e \${XDG_RUNTIME_DIR:-/tmp}/dotfiles-screens && exec $bin/screens.py home'")"</command></action>"
for i in (seq (math $workspaces - 1))
    key W-$i       "Go to workspace $i"          "<action name=\"GoToDesktop\"><to>$i</to></action>$back"
    key W-S-$i     "Send window to workspace $i" "<action name=\"SendToDesktop\"><to>$i</to><follow>no</follow></action>"
end
run W-$workspaces   "Go to workspace $workspaces / other screen"  "$bin/screens.py go"
run W-S-$workspaces "Send window to workspace $workspaces / other screen"  "$bin/screens.py send"

# ---- look
run W-t            "Next wallpaper"              "$bin/wallpaper.fish next"
run W-S-r          "Apply changed settings"      "$bin/../apply.fish --notify"

# ---- notifications
run W-c            "Dismiss notification"        "dunstctl close"
run W-S-c          "Dismiss all notifications"   "dunstctl close-all"

# ---- screenshots (saved in Pictures/Screenshots and copied)
run Print          "Screenshot: area"            "$bin/screenshot.fish area"
run W-S-s          "Screenshot: area"            "$bin/screenshot.fish area"
run S-Print        "Screenshot: whole screen"    "$bin/screenshot.fish screen"

# ---- session
run W-C-l          "Lock screen"                 "$bin/lock.fish"
run W-Escape       "Power menu"                  "$bin/power.fish"

# ---- laptop keys
run XF86AudioRaiseVolume   "Volume up"           "$bin/osd.fish volume up"
run XF86AudioLowerVolume   "Volume down"         "$bin/osd.fish volume down"
run XF86AudioMute          "Mute"                "$bin/osd.fish volume mute"
run XF86AudioMicMute       "Mute microphone"     "$bin/osd.fish mic mute"
run XF86MonBrightnessUp    "Brighter"            "$bin/osd.fish light up"
run XF86MonBrightnessDown  "Dimmer"              "$bin/osd.fish light down"
run Caps_Lock              "Caps Lock"           "$bin/locks.py caps"
run Num_Lock               "Num Lock"            "$bin/locks.py num"
# the laptop switches the touchpad by itself (Fn+F11); these only show it
run XF86TouchpadOff        "Touchpad is off"     "$bin/osd.fish touchpad off"
run XF86TouchpadOn         "Touchpad is on"      "$bin/osd.fish touchpad on"
run XF86AudioPlay          "Play / pause"        "playerctl play-pause"
run XF86AudioNext          "Next track"          "playerctl next"
run XF86AudioPrev          "Previous track"      "playerctl previous"
