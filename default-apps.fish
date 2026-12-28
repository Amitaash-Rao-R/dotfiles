#!/usr/bin/env fish
# Sets which app opens music, documents and text. Run it once after installing them; it only touches these file types.
# You can still pick another app for a type in Thunar (right click > Open With > Set Default), and this won't change it back by itself.
function use -a app what
    # the names of the launcher files differ a little between versions, so use the first one that exists
    for id in (string split , -- $app)
        for dir in $HOME/.local/share/applications /usr/local/share/applications /usr/share/applications
            test -f $dir/$id.desktop; or continue
            xdg-mime default $id.desktop $argv[3..]
            echo "$what: "(string match -r '(?<=^Name=).*' < $dir/$id.desktop)[1]
            return
        end
    end
    echo "$what: not changed, the app is not installed"
end
use org.gnome.Rhythmbox3,rhythmbox Music \
    audio/mpeg audio/mp3 audio/x-mp3 audio/flac audio/x-flac audio/ogg audio/x-vorbis+ogg audio/x-opus+ogg audio/opus audio/mp4 audio/x-m4a \
    audio/aac audio/wav audio/x-wav audio/vnd.wave audio/x-ms-wma
use mpv Videos \
    video/mp4 video/x-matroska video/webm video/quicktime video/x-msvideo video/mpeg video/x-flv video/x-ms-wmv video/ogg video/3gpp video/mp2t video/x-m4v
# gThumb was rewritten for version 4, so look its launcher up instead of trusting one name
set pictures (path basename /usr/share/applications/*.desktop | string match -rgi '^(.*gthumb)\.desktop$')[1]
use (test -n "$pictures"; and echo $pictures; or echo org.gnome.gThumb) Pictures \
    image/png image/jpeg image/gif image/webp image/bmp image/x-bmp image/tiff image/svg+xml image/heif image/heic image/avif image/jxl image/x-ico image/x-tga
use atril "PDF and e-books" \
    application/pdf application/epub+zip application/postscript image/vnd.djvu application/vnd.comicbook+zip application/x-cbz application/vnd.comicbook-rar application/x-cbr
use org.xfce.mousepad,mousepad Text \
    text/plain text/markdown text/csv text/x-python text/x-csrc text/x-chdr text/x-log application/json application/toml application/x-shellscript application/x-fishscript application/xml text/xml
use libreoffice-writer "Word documents" \
    application/vnd.openxmlformats-officedocument.wordprocessingml.document application/msword application/vnd.oasis.opendocument.text application/rtf text/rtf
use libreoffice-calc "Spreadsheets" \
    application/vnd.openxmlformats-officedocument.spreadsheetml.sheet application/vnd.ms-excel application/vnd.oasis.opendocument.spreadsheet
use libreoffice-impress "Presentations" \
    application/vnd.openxmlformats-officedocument.presentationml.presentation application/vnd.ms-powerpoint application/vnd.oasis.opendocument.presentation
