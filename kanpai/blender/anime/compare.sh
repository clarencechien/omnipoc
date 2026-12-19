#!/bin/sh
# Usage: sh compare.sh previous.mp4 current.mp4 side-by-side.mp4
set -eu
font=${FONT:-/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc}
ffmpeg -v error -y -i "$1" -i "$2" -filter_complex_threads 2 -filter_complex "
[0:v]scale=960:540:flags=lanczos,pad=968:616:0:76:0x161826,
drawtext=fontfile=$font:fontcolor=0xeeece7:text='01    前版':fontsize=29:x=24:y=21[left];
[1:v]scale=960:540:flags=lanczos,pad=960:616:0:76:0x161826,
drawtext=fontfile=$font:fontcolor=0xffce80:text='02    本版':fontsize=29:x=24:y=21[right];
[left][right]hstack=inputs=2:shortest=1[v]" -map '[v]' -map 1:a:0 -c:v libx264 \
    -preset veryfast -crf 16 -pix_fmt yuv420p -c:a copy -movflags +faststart "$3"
