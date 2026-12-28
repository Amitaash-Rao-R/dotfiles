#!/usr/bin/env fish
# Gets what is new on GitHub, puts in a dotfiles.tar.gz from ~/Downloads if there is one, and applies it.
# It never commits and never pushes: that is up to you, and it tells you how at the end.
set root (path dirname (path resolve (status filename)))
cd $root; or exit 1
function stop
    printf '%s\n' $argv
    exit 1
end
test -d .git; or stop "This folder is not connected to GitHub."

echo "Getting the newest version from GitHub ..."
set was (git rev-parse HEAD)
set kept (git stash list | count)
# edits you have not committed are put aside for a moment and come back
if not git pull -q --ff-only --autostash
    stop "" "That did not work, and nothing was changed. Without internet, just try again later." "Otherwise show the text above to Claude."
end
if test (git stash list | count) -gt $kept
    # they don't fit onto the newer version, so go back to exactly how it was
    git reset -q --hard $was; and git stash pop -q
    stop "" "You and another computer changed the same lines, so nothing was changed. Show this to Claude."
end

# browsers call a second download "dotfiles(1).tar.gz" or "dotfiles (1).tar.gz"
set files (path filter -f -- $HOME/Downloads/*.tar.gz | string match -r '.*/dotfiles ?(?:\(\d+\))?\.tar\.gz$')
if test (count $files) -gt 0
    set file (command ls -t -- $files)[1]
    set new (mktemp -d)
    tar -xzf $file -C $new; and test -f $new/dotfiles/apply.fish; or stop "$file is not complete. Download it again."
    set base (cat $new/dotfiles/.base 2>/dev/null; or echo none)
    # safe only when this folder is the version the download was made from, still the previous download, or this one
    if not git diff --quiet $base -- . ':!my-settings.fish' ':!my-keys.fish' 2>/dev/null
        # already unpacked by hand: nothing here differs from it
        set differs (diff -rq $new/dotfiles . | string match -r '^Files .*|^Only in '$new'.*' | string match -v '*: .base')
        if test (count $differs) -gt 0; and begin; not test -f .last; or not md5sum -c --quiet .last >/dev/null 2>&1; end
            rm -r $new
            stop "The download was not used: files here are newer than what it was made from, and it would undo that." "Tell Claude: \"the repo changed, make it again\"."
        end
    end
    for f in (git ls-files)
        test -e $new/dotfiles/$f; or string match -q 'my-*' $f; or rm -f -- $f
    end
    rm -f $new/dotfiles/.base
    cp -r $new/dotfiles/. $root/; or stop "The files could not be copied."
    # remember what came in the download, to notice later edits
    find $new/dotfiles -type f -printf '%P\0' | xargs -0 md5sum > .last
    rm -r $new; rm -f -- $files
    echo "Put in: "(path basename $file)
end

fish $root/apply.fish; or stop "Fix the mistake above, then run this again."
echo
if test -n "$(git status --porcelain)"
    echo "Changed, but not on GitHub yet:"
    git status --short
    echo "When you are happy with it:  cd $root; git add .; git commit -m \"Update\"; git push"
else if test "$(git rev-parse HEAD)" != "$(git rev-parse '@{u}')"
    echo "Committed, but not on GitHub yet. To send it:  cd $root; git push"
else
    echo "Everything is up to date."
end
