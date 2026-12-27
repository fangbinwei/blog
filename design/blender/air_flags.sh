#!/bin/sh
# Run ./design/blender/air_flags.sh with Blender 5.3, ffmpeg and cwebp.
# 160×52 per tile. Bow at (0,0), upper pennant at (80,0).
# Read across each row. Day fills rows 1–4 and night fills rows 5–8.
set -eu
cd "$(dirname "$0")/../.."
work=$(mktemp -d /tmp/sola-prop-flags-XXXXXX)
trap 'rm -rf "$work"' EXIT

blender=${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}
"$blender" -b --factory-startup --python-exit-code 1 -t 12 \
    --python design/blender/air.py -- "$work" 2700 32 flags

ffmpeg -v error -i "$work/bow-%02d.png" -i "$work/top-%02d.png" \
    -filter_complex '[0:v][1:v]hstack,tile=6x8:nb_frames=48[out]' \
    -map '[out]' -frames:v 1 "$work/atlas.png"
cwebp -quiet -q 82 -m 6 "$work/atlas.png" -o content/public/air-flags.webp
