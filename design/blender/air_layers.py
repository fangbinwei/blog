"""Separate the Wayfarer from its cloud bank for the WebGL camera.

From the repository root, with Blender, FFmpeg and cwebp available:
    mkdir -p /tmp/sola-layers
    blender -b --factory-startup --python-exit-code 1 --python design/blender/air_layers.py -- /tmp/sola-layers
    ffmpeg -y -i /tmp/sola-layers/day.png -i /tmp/sola-layers/night.png -i /tmp/sola-layers/ship.png -filter_complex '[2]alphaextract,format=rgb24[mask];[0][1][mask]vstack=inputs=3' -frames:v 1 /tmp/sola-layers/layers.png
    cwebp -quiet -m 6 -q 94 /tmp/sola-layers/layers.png -o content/public/air-layers.webp
"""

import os
import runpy
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
sys.argv = [__file__, "--", out, "2700", "12", "layers"]
model = runpy.run_path(os.path.join(os.path.dirname(__file__), "air.py"))
scene = model["s"]
render = scene.render
# A border around the airborne hull, including the two pennants and rudders.
x, y, w, h = 1776, 96, 736, 656
render.use_border = render.use_crop_to_border = True
render.border_min_x = (x + 0.1) / 2700
render.border_max_x = (x + w + 0.1) / 2700
render.border_min_y = (900 - y - h + 0.1) / 900
render.border_max_y = (900 - y + 0.1) / 900


def capture(name):
    render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)


# The cloud plate is emissive and viewed through the original camera.
for ob in scene.objects:
    ob.hide_render = ob not in (scene.camera, model["plate"])
scene.cycles.samples = 2
scene.cycles.use_denoising = False
for index, phase in enumerate(("day", "night")):
    model["tex"].image = model["skies"][index]
    capture(phase)

# Render actual rigging coverage, keeping the fine ropes between the cabin
# and envelope. The browser gets the colour from the current panorama.
# The spinning propeller has its own transparent pass. Leave its hub in place.
craft = set(model["ship"].children_recursive).difference(model["propeller_parts"])
for ob in scene.objects:
    ob.hide_render = ob != scene.camera and ob not in craft
render.film_transparent = True
render.image_settings.color_mode = "RGBA"
scene.cycles.samples = 24
scene.cycles.max_bounces = 0
scene.view_layers[0].material_override = model["iron"]
capture("ship")
