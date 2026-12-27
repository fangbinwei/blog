#!/bin/sh
# From the repository root: sh design/blender/air_study.sh
# Requires Blender 5.3, FFmpeg and cwebp. This never writes to content/public.
# Optionally, pass a directory of prior Blender PNGs to re-encode only.
set -eu
work=$(mktemp -d "${TMPDIR:-/tmp}/sola-study-XXXXXX")
echo "Output: $work"
if [ "$#" -eq 0 ]; then
    png="$work/png"
    mkdir "$png"
    blender=${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}
    "$blender" -b --factory-startup --python-exit-code 1 -t 16 \
        --python "$(dirname "$0")/air_study.py" -- "$png"
else
    png=$1
fi
for phase in day night; do
    cwebp -quiet -q 95 -sharp_yuv -m 6 -alpha_q 100 "$png/$phase-hull.png" -o "$work/$phase-hull.webp"
    cwebp -quiet -q 95 -sharp_yuv -m 6 "$png/$phase-sky-dense.png" -o "$work/$phase-sky.webp"
    # Fail on gaps rather than silently padding a partial atlas.
    i=0
    while [ "$i" -lt 96 ]; do
        test -s "$png/$phase-$(printf '%02d' "$i").png" || { echo "Missing $phase frame $i" >&2; exit 1; }
        i=$((i + 1))
    done
    ffmpeg -nostdin -loglevel error -start_number 0 -i "$png/$phase-%02d.png" \
        -vf 'format=rgba,tile=12x8:nb_frames=96' -frames:v 1 "$work/$phase-atlas.png"
    cwebp -quiet -q 94 -m 6 -alpha_q 100 -sharp_yuv -mt "$work/$phase-atlas.png" -o "$work/$phase-prop.webp"
done
echo "Review the six WebP files in $work before copying them to content/public/notes/air/."
