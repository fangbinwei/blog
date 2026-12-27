"""Rebuild the close-up in the airship essay. Run via air_study.sh.

Start with the same camera and ship as the landing page. The stern occupies
652 × 430 pixels in the 2700 × 900 panorama. Rasterize it at three times the
linear resolution. Recompute the cloud field in a window wide enough for
the sunward shadow rays, retaining the random lattice of the full panorama.
"""

import math
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np

# This high-density cloud pass uses the same colour ramps as air.py.
X, Y, Wd, Ht = 1440, 396, 1170, 444
S = 3


def mist(seed, shape, scale, levels=7, rough=0.55):
    rng = np.random.default_rng(seed)
    # Keep the native 3D noise lattice, sample trilinear curves more finely.
    if len(shape) == 2:
        axes = [Y + (np.arange(S * Ht, dtype="f") + 0.5) / S - 0.5]
    else:
        axes = [
            np.arange(shape[0], dtype="f"),
            np.maximum(
                0, (np.arange(S * (Y + Ht - 900 + shape[1]), dtype="f") + 0.5) / S - 0.5
            ),
        ]
    axes.append(X + (np.arange(S * Wd, dtype="f") + 0.5) / S - 0.5)
    ans = np.zeros([len(q) for q in axes], dtype="f")
    for i in range(levels):
        dims = [max(2, int(np.ceil(n / stride)) + 1) for n, stride in zip(shape, scale)]
        c = rng.normal(0.0, rough**i, dims).astype(np.float32)
        for axis, values in enumerate(axes):
            x = values / scale[axis]
            j = np.floor(x).astype(int)
            f = x - j.astype("f")
            f = (f * f * (3 - 2 * f)).reshape((-1,) + (1,) * (len(shape) - axis - 1))
            if axis == len(axes) - 1 and len(axes) == 3:
                for start in range(0, shape[0], 6):
                    ivec = c[start : start + 6]
                    ans[start : start + 6] += (
                        ivec.take(j, axis=axis) * (1 - f)
                        + ivec.take(j + 1, axis=axis) * f
                    )
                c = None
            else:
                c = c.take(j, axis=axis) * (1 - f) + c.take(j + 1, axis=axis) * f
        if c is not None:
            ans += c
        scale = [max(1.0, stride / 2.03) for stride in scale]
    return ans


def close_clouds(w, gradient):
    h = w // 3
    x = (X + (np.arange(S * Wd, dtype="f")[None, :] + 0.5) / S - 0.5) / w
    y = (Y + (np.arange(S * Ht, dtype="f")[:, None] + 0.5) / S - 0.5) / h
    day = (
        gradient(
            y,
            [
                (0, "74bad4"),
                (0.20, "a4cfd9"),
                (0.43, "f5dcc2"),
                (0.64, "ffcb92"),
                (1, "bfa6aa"),
            ],
        )
        + 0 * x[..., None]
    )
    night = (
        gradient(
            y,
            [
                (0, "01071b"),
                (0.23, "061630"),
                (0.49, "123661"),
                (0.68, "356795"),
                (1, "11203f"),
            ],
        )
        + 0 * x[..., None]
    )
    high = mist(64, (h, w), [h * 0.016, h * 0.172], 6)
    aurora = np.exp(-(((x - 0.586) * 6.4) ** 2) - ((y - 0.455) * 3.8) ** 2)
    filament = np.clip(high - 0.52, 0, 2) * np.exp(-(((y - 0.19) * 5.6) ** 2))
    day += aurora[..., None] * np.array([0.096, 0.085, 0.014])
    day += filament[..., None] * 0.058
    night += aurora[..., None] * np.array([0.038, 0.047, 0.04])
    night += filament[..., None] * 0.008
    stars = np.random.default_rng(36).uniform(size=(Ht * S, Wd * S))
    star = (
        np.clip((stars - 0.99994) * 16667, 0, 1)
        * np.clip((0.52 - y) * 8, 0, 1)
        * np.clip(x * 1.7, 0, 1)
    )
    night += star[..., None] * 0.71
    for layer, (base, size, top) in enumerate(
        [
            (0.635, 0.047, 0.50),
            (0.733, 0.104, 0.515),
            (0.908, 0.158, 0.575),
        ]
    ):
        z0 = int(top * h)
        depth = max(24, round(h * 0.087))
        m = h - z0
        # A pressure inversion holds clouds below the near horizon.
        # Each layer occludes a different portion of the rising mountain ranges.
        k = np.linspace(-1, 1, depth, dtype="f")[:, None, None]
        swell = 0.10 * np.exp(-(((x - 1.025) * 9) ** 2)) - 0.135 * np.exp(
            -(((x - 0.19) * 3.8) ** 2)
        )
        field = mist(
            910 + layer,
            (depth, m, w),
            [depth * 0.34, h * size * 0.60, h * size * 0.94],
            7,
            0.56,
        )
        field += (
            ((y[S * (z0 - Y) :] - base + swell) / (size * 0.54))[None, :, :]
            - k**2 * 2.4
            - 0.35
        )
        np.clip(field * 1.16, 0, 1, out=field)
        rho = (field**2) * (2.7 - 1.7 * field) * (47 / depth)
        del field
        # Sunlight falls obliquely from upper left. An opposing soft sky lobe
        # opens the shadows, preserving cool transmitted light at the base.
        extinction = np.zeros((S * (Ht + Y - z0), S * Wd), dtype="f")
        alpha = np.zeros_like(extinction)
        sunlit = np.zeros_like(alpha)
        indirect = np.zeros_like(alpha)
        rise = S * max(1, round(h * 0.0038))
        drift = S * max(1, round(h * 0.007))
        for a in rho[::-1]:
            extinction = np.roll(extinction, (rise, drift), (0, 1))
            extinction[:rise] = 0
            extinction[:, :drift] = 0
            direct = np.exp(-extinction * 0.34 - a * 0.14)
            extinction += a
            opacity = 1 - np.exp(-a * 0.38)
            sunlit += (direct - sunlit) * opacity
            indirect += (np.exp(-extinction * 0.06) - indirect) * opacity
            alpha += (1 - alpha) * opacity
        del rho
        sunlit /= np.maximum(0.0001, alpha)
        indirect /= np.maximum(0.0001, alpha)
        depthfog = (0.70, 0.37, 0.04)[layer]
        highcol = gradient(
            sunlit,
            [
                (0, "817b8a"),
                (0.21, "c09f96"),
                (0.5, "efb88c"),
                (0.8, "ffdf9e"),
                (1, "fff8dc"),
            ],
        )
        highcol += indirect[..., None] * np.array([0.04, 0.06, 0.091])
        lowcol = gradient(
            sunlit, [(0, "0b122a"), (0.3, "284069"), (0.7, "5889af"), (1, "a6ceed")]
        )
        lowcol += indirect[..., None] * np.array([0.016, 0.024, 0.056])
        fog = depthfog + 0.33 * np.exp(-(((x - 0.08) * 2.5) ** 2))
        for canvas, layercol, haze in [
            (day, highcol, [1.0, 0.81, 0.66]),
            (night, lowcol, [0.14, 0.24, 0.41]),
        ]:
            over = layercol * (1 - fog[..., None]) + fog[..., None] * np.array(haze)
            canvas[S * (z0 - Y) :] += alpha[..., None] * (over - canvas[S * (z0 - Y) :])
    for canvas in [day, night]:
        canvas += np.random.default_rng(65).normal(0, 0.001, (S * Ht, S * Wd, 1))
    return day, night


def render_sky(air, target):
    scene = air["s"]
    r = scene.render
    hidden = [
        ob
        for ob in scene.objects
        if ob not in (scene.camera, air["plate"]) and not ob.hide_render
    ]
    for ob in hidden:
        ob.hide_render = True
    scene.cycles.samples = 6
    scene.cycles.use_denoising = False
    r.resolution_x, r.resolution_y = S * Wd, S * Ht
    r.use_border = r.use_crop_to_border = True
    r.border_min_x = (S * (1950 - X) + 0.1) / (S * Wd)
    r.border_max_x = (S * (1950 - X + 652) + 0.1) / (S * Wd)
    r.border_min_y = (S * (Y + Ht - 832) + 0.1) / (S * Ht)
    r.border_max_y = (S * (Y + Ht - 402) + 0.1) / (S * Ht)
    texture = air["tex"]
    for phase, sky in zip(("day", "night"), close_clouds(2700, air["gradient"])):
        image = air["sky_image"](sky)
        texture.image = image
        r.filepath = str(target / f"{phase}-sky-dense.png")
        bpy.ops.render.render(write_still=True)
        texture.image = None
        bpy.data.images.remove(image)
    for ob in hidden:
        ob.hide_render = False


def render_craft(air, target):
    scene, ship = air["s"], air["ship"]
    r = scene.render
    r.resolution_x, r.resolution_y = (8100, 2700)
    r.use_border = r.use_crop_to_border = True
    r.use_persistent_data = True
    r.film_transparent = True
    r.image_settings.color_mode = "RGBA"
    r.filter_size = 1.49
    cycles = scene.cycles
    cycles.seed = 221
    cycles.use_animated_seed = False
    cycles.use_adaptive_sampling = True
    cycles.adaptive_min_samples = 24
    cycles.adaptive_threshold = 0.008
    cycles.sample_clamp_indirect = 5.0
    cycles.blur_glossy = 0.45
    cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    cycles.use_denoising = True
    pieces = air["propeller_parts"]
    centre = air["shaft"]
    pivot = air["obj"]("Spindle", None, centre, ship)
    # Match the local UV grain on all four blades across quarter turns.
    teak = air["age"](
        "Sawn & oiled teak",
        "2e1c18",
        "c8763e",
        1.35,
        (2.35, 10.5, 1),
        0.009,
        0.39,
        plank=True,
    )
    for part in pieces:
        part.parent = pivot
        part.location -= centre
        if part.name.startswith("Propeller"):
            uv = part.data.uv_layers.new(name="Plank")
            for loop in part.data.loops:
                row, col = divmod(loop.vertex_index, 37)
                u, v = col / 36, row / 5
                uv.data[loop.index].uv = (
                    u,
                    v * (0.6 + 0.4 * u) + 0.075 * math.sin(u * 5.3),
                )
            part.data.materials[0] = teak
    craft = set(ship.children_recursive)
    for ob in scene.objects:
        if ob.type not in ("LIGHT", "CAMERA") and ob not in craft:
            ob.visible_camera = False

    def region(x, y, w, h):
        r.border_min_x = (3 * x + 0.1) / 8100
        r.border_min_y = (3 * (900 - y - h) + 0.1) / 2700
        r.border_max_x = (3 * (x + w) + 0.1) / 8100
        r.border_max_y = (3 * (900 - y) + 0.1) / 2700

    def set_phase(night):
        for socket, a, b in air["states"]:
            value = b if night else a
            if isinstance(socket, bpy.types.Light):
                if isinstance(value, tuple):
                    socket.color = value
                else:
                    socket.energy = value
            else:
                socket.default_value = value
        for tex in air["sky_textures"]:
            tex.image = air["skies"][night]

    def shot(name):
        r.filepath = str(target / (name + ".png"))
        bpy.ops.render.render(write_still=True)

    region(1950, 402, 652, 430)
    cycles.samples = 112
    for ob in pieces:
        ob.hide_render = True
    for night, phase in enumerate(("day", "night")):
        set_phase(night)
        shot(phase + "-hull")
    # Retain the thrust bearing in this crop to make the seam invisible.
    for ob in pieces:
        ob.hide_render = False
    region(2244, 544, 96, 156)
    cycles.samples = 144
    cycles.adaptive_min_samples = 48
    for night, phase in enumerate(("day", "night")):
        set_phase(night)
        for frame in range(96):
            pivot.rotation_euler[0] = (math.pi / 2) * frame / 96
            shot(f"{phase}-{frame:02}")


target = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
sys.argv = [__file__, "--", str(target), "2700", "96", "layers"]
model = runpy.run_path(str(Path(__file__).with_name("air.py")))
render_sky(model, target)
render_craft(model, target)
