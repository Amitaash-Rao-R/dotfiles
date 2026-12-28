# Written by ~/dotfiles/apply.fish. Edit ~/dotfiles/templates/fish_title.fish instead.
# Gives terminal windows a readable name: "Terminal: Downloads" or "Terminal: htop"
function fish_title
    set -l cmd (string split -m1 ' ' -- $argv[1])[1]
    if test -n "$cmd"
        echo "Terminal: $cmd"
    else if test "$PWD" = "$HOME"
        echo "Terminal: Home"
    else
        echo "Terminal: "(path basename -- $PWD)
    end
end
