#!/bin/sh
# Run ./design/blender/air_motion.sh with Blender 5.3, ffmpeg and cwebp.
# Atlas 1944×1728, top-left origin, day above night in each block.
# Left: 16 columns × 12 rows of 84×144 RGBA propellers (96 per light).
# Right: 6 columns × 8 rows of 100×176 mill pairs (24 per light).
# Near mill starts at (1344,0), distant mill at (1344,100).
set -eu
cd "$(dirname "$0")/../.."
work=$(mktemp -d /tmp/sola-prop-XXXXXX)
trap 'rm -rf "$work"' EXIT

blender=${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}
# The mills match the 32-sample stills. air.py uses 144 for the propeller.
"$blender" -b --factory-startup --python-exit-code 1 -t 8 \
    --python design/blender/air.py -- "$work" 2700 32 motion

ffmpeg -v error -i "$work/prop-%03d.png" -i "$work/near-%02d.png" -i "$work/far-%02d.png" \
    -filter_complex '[0:v]format=rgba,tile=16x12:nb_frames=192[props];
        [1:v]format=rgba[n];[2:v]format=rgba[f];
        [n][f]xstack=inputs=2:layout=0_0|0_100:fill=black,tile=6x8:nb_frames=48[mills];
        [props][mills]xstack=inputs=2:layout=0_0|1344_0:fill=black[out]' \
    -map '[out]' -frames:v 1 "$work/atlas.png"
cwebp -quiet -q 81 -sharp_yuv -alpha_q 66 -m 6 "$work/atlas.png" -o content/public/air-motion.webp
