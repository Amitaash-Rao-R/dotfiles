# Used by the bar scripts: prints an icon with the spaces around it that make all of them equally wide (see icon-widths.py).
set -g icon_list (cat (path dirname (path resolve (status filename)))/../.icons 2>/dev/null)
function icon -a symbol color
    set -l parts (string split \t -- (string match -- "$symbol*" $icon_list)[1])
    test -n "$color"; and set symbol "<span foreground=\"#$color\">$symbol</span>"
    echo "$parts[2]$symbol$parts[3]"
end
