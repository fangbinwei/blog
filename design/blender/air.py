"""The Wayfarer. A ribbed fabric airship over an illuminated sea of cloud.

From the repository root using Blender 5.3 and cwebp:
    mkdir -p /tmp/sola-air content/public
    blender -b --factory-startup -t 9 --python design/blender/air.py -- /tmp/sola-air 2700 32 both
    for p in day night; do
      cwebp -q 93 -m 6 /tmp/sola-air/$p-air.png -o content/public/$p-air.webp
    done
The sky is built at runtime with Blender's bundled NumPy, including a
volume integration pass for the clouds. No external models or bitmaps.
Run design/blender/air_motion.sh to rebuild the three moving details.
Run design/blender/air_flags.sh to rebuild the two fluttering pennants.
"""

from math import pi, tau, sin, cos, exp
from random import Random
import os
import sys
import bpy
import numpy as np
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view

out, width, samples, version = sys.argv[sys.argv.index("--") + 1 :]
W = int(width)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(samples)
s.cycles.max_bounces = 4
s.cycles.use_denoising = True
s.cycles.device = "CPU"
s.render.resolution_x, s.render.resolution_y = W, W // 3
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.view_settings.view_transform = "Standard"
R = Random(221)
rand = R.uniform
states = []
moving_parts = {}
PROPELLER_FRAMES = 96
DETAIL_FRAMES = 24


def switch(socket, a, b):
    states.append((socket, a, b))


def rgba(code):
    return tuple((int(code[j : j + 2], 16) / 255) ** 2.2 for j in (0, 2, 4)) + (1.0,)


# Cloud volumes. The length unit is the camera's vertical field at each
# successive bank. Build turbulent 3D water density, integrate sun extinction
# along oblique rays, then accumulate radiance back-to-front over the haze.
def mist(seed, shape, scale, levels=7, rough=0.55):
    rng = np.random.default_rng(seed)
    ans = np.zeros(shape, dtype=np.float32)
    for i in range(levels):
        dims = [max(2, int(np.ceil(n / stride)) + 1) for n, stride in zip(shape, scale)]
        c = rng.normal(0.0, rough**i, dims).astype(np.float32)
        for axis in range(len(shape)):
            n = shape[axis]
            x = np.arange(n, dtype="f") / scale[axis]
            j = np.floor(x).astype(int)
            f = x - j.astype("f")
            f = (f * f * (3 - 2 * f)).reshape((-1,) + (1,) * (len(shape) - axis - 1))
            c = c.take(j, axis=axis) * (1 - f) + c.take(j + 1, axis=axis) * f
        ans += c
        scale = [max(1.0, stride / 2.03) for stride in scale]
    return ans


def gradient(y, colors):
    a = np.array(
        [(v, *[int(c[j : j + 2], 16) / 255.0 for j in (0, 2, 4)]) for v, c in colors]
    )
    return np.stack([np.interp(y, a[:, 0], channel) for channel in a.T[1:]], -1).astype(
        "f"
    )


def clouds(w):
    h = w // 3
    x = np.arange(w, dtype="f")[None, :] / w
    y = np.arange(h, dtype="f")[:, None] / h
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
    stars = np.random.default_rng(36).uniform(size=(h, w))
    star = (
        np.clip((stars - 0.9995) * 2000, 0, 1)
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
            ((y[z0:] - base + swell) / (size * 0.54))[None, :, :] - k**2 * 2.4 - 0.35
        )
        np.clip(field * 1.16, 0, 1, out=field)
        rho = (field**2) * (2.7 - 1.7 * field) * (47 / depth)
        del field
        # Sunlight falls obliquely from upper left. An opposing soft sky lobe
        # opens the shadows, preserving cool transmitted light at the base.
        extinction = np.zeros((m, w), dtype="f")
        alpha = np.zeros_like(extinction)
        sunlit = np.zeros_like(alpha)
        indirect = np.zeros_like(alpha)
        rise = max(1, round(h * 0.0038))
        drift = max(1, round(h * 0.007))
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
            canvas[z0:] += alpha[..., None] * (over - canvas[z0:])
    for canvas in [day, night]:
        canvas += np.random.default_rng(65).normal(0, 0.002, (h, w, 1))
    return day, night


def sky_image(canvas):
    h, w = canvas.shape[:2]
    image = bpy.data.images.new(
        "Atmosphere", width=w, height=h, alpha=False, float_buffer=True
    )
    four = np.ones((h, w, 4), dtype="f")
    four[:, :, :3] = np.maximum(canvas[::-1], 0) ** 2.2
    image.pixels.foreach_set(four.ravel())
    image.update()
    return image


def obj(name, data, pos=(0, 0, 0), parent=None):
    item = bpy.data.objects.new(name, data)
    s.collection.objects.link(item)
    item.location = pos
    item.parent = parent
    return item


def rotor(name, parent, centre, axis, start, bounds):
    """Move only the blade objects under a common pivot in their parent's space."""
    if version != "motion":
        return
    parts = list(s.collection.objects)[start:]
    pivot = obj(name, None, centre, parent)
    for part in parts:
        part.parent = pivot
        part.location -= centre

    def turn(phase):
        # Four identical blades repeat after a quarter turn.
        pivot.rotation_euler[axis] = (pi / 2) * phase

    moving_parts[name] = (turn, bounds)


cam = bpy.data.cameras.new("Long lens")
cam.lens = 57.6
cam.clip_end = 10000
s.camera = obj("Skywatch", cam, (0, -160, 0))
s.camera.rotation_euler.x = pi / 2
ship = obj("Wayfarer", None, (27.5, 0, -0.16))
ship.rotation_euler = (0.136, 0.048, 0.34)


def mat(name, col, metal=0.0, rough=0.56):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = rgba(col)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    return m


def shader(m):
    return m.node_tree.nodes["Principled BSDF"].inputs


def link(m, source, target):
    m.node_tree.links.new(source, target)


def node(m, kind):
    return m.node_tree.nodes.new("ShaderNode" + kind)


def mesh(name, v, f, m, parent=ship, smooth=False, bevel=0):
    d = bpy.data.meshes.new(name)
    d.from_pydata(v, [], f)
    d.materials.append(m)
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    item = obj(name, d, parent=parent)
    if bevel:
        mod = item.modifiers.new("Roundover", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        item.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return item


def patch(name, fn, nx, ny, m, parent=ship, smooth=True):
    v = [fn(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    f = [
        (a, a + 1, a + nx + 2, a + nx + 1)
        for j in range(ny)
        for a in range(j * (nx + 1), j * (nx + 1) + nx)
    ]
    return mesh(name, v, f, m, parent, smooth)


sky = mat("Silver lining", "ffffff")
glow = node(sky, "Emission")
tex = node(sky, "TexImage")
link(sky, node(sky, "TexCoord").outputs["Window"], tex.inputs[0])
link(sky, tex.outputs[0], glow.inputs[0])
link(sky, glow.outputs[0], sky.node_tree.nodes["Material Output"].inputs[0])
sky.cycles.emission_sampling = "NONE"
plate = patch(
    "Cumulus", lambda u, v: ((u - 0.5) * 4200, 5000, (v - 0.5) * 1500), 1, 1, sky, None
)
plate.visible_shadow = False
plate.visible_diffuse = False
print("Building atmospheric volumes", flush=True)
skies = [sky_image(sky) for sky in clouds(W)]
print("Atmosphere ready", flush=True)
tex.extension = "EXTEND"


# The long cantilevered frame is made from ash battens and brass struts.
def beam(a, b, r, m, other=None, n=9):
    p, q = Vector(a), Vector(b)
    axis = (q - p).normalized()
    side = axis.orthogonal().normalized()
    up = axis.cross(side)
    verts = [
        p0 + (up * sin(i * tau / n) + side * cos(i * tau / n)) * size
        for p0, size in ((p, r), (q, other if other is not None else r))
        for i in range(n)
    ]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    faces.extend([tuple(reversed(range(n))), tuple(range(n, 2 * n))])
    return mesh("Turning", verts, faces, m, smooth=True)


def tube(points, r, m, closed=False):
    c = bpy.data.curves.new("Trim", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = r
    c.bevel_resolution = 1
    c.use_fill_caps = True
    line = c.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, v in zip(line.points, points):
        p.co = (*v, 1)
    line.use_cyclic_u = closed
    c.materials.append(m)
    return obj("Trim", c, parent=ship)


def hoop(x, y, z, r, size, m):
    tube(
        [(x + r * cos(t * tau / 48), y, z + r * sin(t * tau / 48)) for t in range(48)],
        size,
        m,
        True,
    )


def box(pos, dims, m, bevel=0.018):
    x, y, z = pos
    a, b, c = [v * 0.5 for v in dims]
    vs = [
        (x + i, y + j, z + k)
        for k in (-c, c)
        for i, j in ((-a, -b), (a, -b), (a, b), (-a, b))
    ]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7)] + [
        (i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)
    ]
    return mesh("Timber", vs, fs, m, bevel=bevel)


def age(name, lo, hi, scale, stretch, grain, rough=0.62, metal=0, plank=False):
    m = mat(name, hi, metal, rough)
    vec = node(m, "VectorMath")
    vec.operation = "MULTIPLY"
    link(m, node(m, "TexCoord").outputs["UV" if plank else "Object"], vec.inputs[0])
    vec.inputs[1].default_value = stretch
    n = node(m, "TexNoise")
    link(m, vec.outputs[0], n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6.0
    n.inputs["Roughness"].default_value = 0.68
    colors = node(m, "ValToRGB")
    colors.color_ramp.elements[0].position = 0.29
    colors.color_ramp.elements[0].color = rgba(lo)
    colors.color_ramp.elements[1].position = 0.71
    colors.color_ramp.elements[1].color = rgba(hi)
    link(m, n.outputs[0], colors.inputs[0])
    link(m, colors.outputs[0], shader(m)["Base Color"])
    bump = node(m, "Bump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = grain
    link(m, n.outputs[0], bump.inputs["Height"])
    link(m, bump.outputs[0], shader(m)["Normal"])
    if plank:
        n.inputs["Roughness"].default_value = 0.6
        n.inputs["Detail"].default_value = 4
        n.inputs["Distortion"].default_value = 0.15
        bump.inputs["Strength"].default_value = 0.28
        shader(m)["Coat Weight"].default_value = 0.15
        shader(m)["Coat Roughness"].default_value = 0.24
    return m


bronze = age("Aged brass", "69432a", "f9bc63", 3, (1, 1, 1), 0.013, 0.31, 0.68)
gold = mat("Gilding", "e7b875", 0.57, 0.26)
iron = mat("Gunmetal", "22282b", 0.54, 0.36)
pitch = mat("Tarred hemp", "382c25")
cord = mat("Hemp", "b59564")
teak = age("Teak", "2e1c18", "c8763e", 1.35, (0.55, 5, 12), 0.028)
ash = age("Oiled oak", "543125", "c99a61", 1.48, (0.29, 3, 10), 0.021)
copper = age("Copper", "532f1e", "ca5b35", 2, (0.4, 2, 3), 0.026, 0.43, 0.52)
blue = mat("Signal blue", "1c627c")
red = mat("Signal ochre", "bc4328")
steel = mat("Oxidised copper", "297172", 0.3, 0.47)
glass = mat("Lamp glass", "635a43", 0.22, 0.14)
switch(shader(glass)["Emission Color"], rgba("ffbb57"), rgba("ffab35"))
switch(shader(glass)["Emission Strength"], 0.38, 3.6)
window = mat("Salon interior", "345261", 0.37, 0.17)
switch(shader(window)["Emission Color"], rgba("ffd397"), rgba("ff9b3d"))
switch(shader(window)["Emission Strength"], 0.24, 2.7)
canvas = []
for i, (lo, hi) in enumerate(
    [
        ("b67d34", "ffe3a0"),
        ("ad6426", "f4bf74"),
        ("8d281e", "d86634"),
        ("214b51", "327e81"),
    ]
):
    m = age("Taut linen", lo, hi, 1.35, (0.62, 1.16, 1), 0.024, 0.89)
    # A cloth envelope glowing with transmitted interior light.
    shader(m)["Subsurface Weight"].default_value = 0.045
    local = node(m, "TexCoord").outputs["Object"]
    d = node(m, "VectorMath")
    d.operation = "DISTANCE"
    link(m, local, d.inputs[0])
    d.inputs[1].default_value = (-1, -4, 0.65)
    falloff = node(m, "MapRange")
    falloff.inputs["From Max"].default_value = 11.65
    falloff.inputs["To Min"].default_value = 1.22
    falloff.inputs["To Max"].default_value = 0.037
    falloff.interpolation_type = "SMOOTHSTEP"
    link(m, d.outputs[1], falloff.inputs["Value"])
    bs = shader(m)
    link(m, bs["Base Color"].links[0].from_socket, bs["Emission Color"])
    strength = node(m, "Math")
    strength.operation = "MULTIPLY"
    link(m, falloff.outputs[0], strength.inputs[0])
    switch(strength.inputs[1], 0.095, 1.43)
    amber = node(m, "MixRGB")
    amber.blend_type = "MULTIPLY"
    amber.inputs[0].default_value = 1
    link(m, bs["Base Color"].links[0].from_socket, amber.inputs[1])
    amber.inputs[2].default_value = (1, 0.376, 0.092, 1)
    link(m, amber.outputs[0], bs["Emission Color"])
    link(m, strength.outputs[0], bs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"
    canvas.append(m)

# Balloon longitudes are defined by the gore tension. The sag and panels
# depend on their position within individual sewn bays.


def bag(t, a, extra=0):
    x = -0.15 + 11.17 * sin(t)
    k = max(0, cos(t)) ** 1.24
    segment = (a / pi * 12) % 1
    bay = (x / 2.12) % 1
    pleat = 0.131 * sin(pi * segment) ** 0.77 + 0.074 * sin(pi * bay) ** 0.54
    pleat += 0.045 * sin(x * 19 + a * 6) * exp(-11 * min(bay, 1 - bay))
    r = k * (1 - 0.085 * sin(t)) * (5.18 + pleat) + extra
    return x, -r * cos(a), 4.52 + r * sin(a)


def tx(x):
    from math import asin

    return asin(max(-0.999999, min(0.999999, (x + 0.15) / 11.17)))


cuts = [
    -11.32,
    -9.4,
    -8.9,
    -7.68,
    -7.50,
    -5.80,
    -5.62,
    -4.24,
    -2.12,
    0,
    2.12,
    4.24,
    5.22,
    5.4,
    7.1,
    7.28,
    8.54,
    9.54,
    11.02,
]
for j, (a, b) in enumerate(zip(cuts, cuts[1:])):

    def panel(u, v):
        return bag(tx(a) * (1 - u) + tx(b) * u, v * tau)

    idx = (
        2
        if j in [0, 4, 13, 17]
        else 3
        if j in [1, 16]
        else 1
        if j in [3, 5, 12, 14]
        else 0
    )
    part = patch("Linen", panel, max(8, round((b - a) * 12)), 192, canvas[idx])
for i in range(24):
    a = tau * i / 24
    tube([bag(-1.548 + 3.096 * j / 144, a, 0.024) for j in range(145)], 0.019, cord)
for x in [
    -10.82,
    -9.37,
    -7.68,
    -5.62,
    -4.24,
    -2.12,
    0,
    2.12,
    4.24,
    5.22,
    7.28,
    9.54,
    10.69,
]:
    t = tx(x)
    thick = x in [-9.37, -7.68, -4.24, 0, 4.24, 7.28, 9.54]
    tube(
        [bag(t, tau * j / 192, 0.046) for j in range(192)],
        0.048 if thick else 0.019,
        pitch if thick else cord,
        True,
    )
    if thick:
        tube([bag(t, tau * j / 192, 0.081) for j in range(192)], 0.021, bronze, True)
        for k in (-3, -2, -1, 0, 1, 2, 3):
            a = k * pi / 12
            v = bag(t, a, 0.108)
            beam(v, (v[0], v[1] - 0.073, v[2]), 0.101, bronze, n=10)
for a in [0, -tau / 12, pi, pi + tau / 12]:
    tube([bag(-1.551 + 3.102 * j / 170, a, 0.087) for j in range(171)], 0.055, bronze)
beam((-11.55, 0, 4.52), (-11.12, 0, 4.52), 0.04, bronze, 0.48, n=24)
beam((10.65, 0, 4.52), (11.56, 0, 4.52), 0.62, bronze, 0.22, n=24)
beam((11.56, 0, 4.52), (13.77, 0, 4.52), 0.148, iron, 0.077)


# Elm planking curves around the bow, down to the copper keel.
def hull(u, v):
    x = -8.08 + 15.63 * u
    edge = -5.36 + 1.54 * exp(-u * 10) + 0.82 * exp(-(1 - u) * 9)
    z = edge - 3.63 * (sin(pi * u) ** 0.58) * (1 - v)
    w = 2.1 * sin(pi * u) ** 0.59 * (0.21 + 0.79 * sin(v * pi * 0.52) ** 0.64)
    return x, w, z


for sign in [-1, 1]:

    def plank(u, v):
        x, y, z = hull(u, v)
        return x, sign * y, z

    for i in range(14):
        patch(
            "Strake",
            lambda u, v: plank(u, (i + v * 0.967) / 14),
            100,
            3,
            (copper if i < 3 else (ash if i % 3 == 1 else teak)),
        )
    for h, r, material in [
        (1, 0.106, bronze),
        (0.87, 0.076, iron),
        (0.84, 0.034, gold),
        (0.24, 0.085, bronze),
        (0.02, 0.091, iron),
    ]:
        tube([plank(k / 112, h) for k in range(113)], r, material)
    for u in [0.078, 0.169, 0.299, 0.421, 0.57, 0.709, 0.835, 0.934]:
        tube([plank(u, j / 20) for j in range(21)], 0.046, bronze)
    for i in range(1, 20):
        x, y, z = plank(i / 20, 1)
        beam((x, y, z), (x, y, z + 0.7), 0.04, bronze)
    for h in [0.32, 0.7]:
        tube(
            [(x, y, z + h) for x, y, z in (plank(j / 128, 1) for j in range(129))],
            0.042,
            bronze,
        )
patch(
    "Deck",
    lambda u, v: (hull(u, 1)[0], hull(u, 1)[1] * (v * 2 - 1), hull(u, 1)[2]),
    112,
    2,
    ash,
)
beam((-10.76, 0, -2.91), (-5.71, 0, -4.95), 0.095, ash, 0.22)
beam((-10.87, 0, -2.865), (-10.53, 0, -3), 0.092, bronze, 0.135)

# Pilothouse and deckhouse.
box((2.63, 0, -4.41), (6.05, 3.15, 2.32), teak, 0.23)
for height, material in [(-5.12, bronze), (-3.33, bronze), (-3.24, steel)]:
    box((2.63, 0, height), (6.23, 3.28, 0.145), material, 0.066)
for side in [-1, 1]:
    for x in [0.564, 1.936, 3.33, 4.724]:
        a = (x, side * 1.51, -4.246)
        b = (x, side * 1.78, -4.246)
        beam(a, b, 0.51, window, n=48)
        hoop(x, b[1], a[2], 0.519, 0.089, bronze)
        hoop(x, b[1] + side * 0.06, a[2], 0.424, 0.033, gold)
        beam((x, b[1], a[2] - 0.39), (x, b[1], a[2] + 0.39), 0.023, iron)
        for i in range(8):
            t = i * tau / 8
            x1 = x + 0.52 * sin(t)
            z1 = a[2] + 0.52 * cos(t)
            beam((x1, b[1], z1), (x1, b[1] + side * 0.107, z1), 0.041, gold)
    for x in [-0.248, 1.25, 2.62, 4.02, 5.46]:
        beam((x, side * 1.56, -5.12), (x, side * 1.56, -3.42), 0.075, bronze)
    box((-0.431, side * 0.665, -4.19), (0.11, 1.13, 1.16), window, 0.042)
    for h in [-4.86, -3.55]:
        box((-0.514, side * 0.665, h), (0.095, 1.24, 0.073), gold)
    for y in [0.065, 0.655, 1.23]:
        beam((-0.527, y * side, -4.85), (-0.527, y * side, -3.48), 0.042, bronze)


def canopy(u, v):
    t = pi * v
    return (
        2.625 - (3.255 - 0.46 * sin(t)) * cos(pi * u),
        (-1.808 + 0.34 * sin(t)) * cos(t),
        -3.19 + 0.69 * sin(t),
    )


patch("Copper roof", canopy, 12, 32, copper)
for j in range(10):
    tube([canopy(j / 9, i / 32) for i in range(33)], 0.034, bronze)
for u in [0, 1]:
    patch(
        "Eave",
        lambda v, k: (
            canopy(u, v)[0],
            canopy(u, v)[1],
            -3.19 + k * (canopy(u, v)[2] + 3.19),
        ),
        32,
        2,
        copper,
    )
for x in [2.975, 3.22]:
    beam((x, -0.4, -2.74), (x, -0.4, -1.98), 0.104, bronze)
    beam((x, -0.4, -2.12), (x, -0.4, -1.95), 0.162, iron)
# Suspension with paired stays through brass clevises.
for side in [-1, 1]:
    for x, f in [
        (-9.37, 0.04),
        (-7.68, 0.14),
        (-4.24, 0.29),
        (0, 0.47),
        (4.24, 0.7),
        (7.28, 0.89),
        (9.54, 0.975),
    ]:
        u, v, w = hull(f, 1)
        attach = (u, v * side, w + 0.1)
        x1, y1, z1 = bag(tx(x), -0.28 * pi, 0.11)
        root = (x1, -side * y1, z1)
        swivel = ((x + u * 4) / 5, side * (v * 1.01 + 0.14), w + 1.16)
        beam(root, swivel, 0.043, pitch)
        beam(swivel, attach, 0.041, cord)
        hoop(*swivel, 0.109, 0.031, gold)
        a = (u - 0.21, side * v, w + 0.1)
        b = (u + 0.20, side * v, w + 0.1)
        for point in [a, b]:
            beam(point, swivel, 0.028, bronze)
        beam(attach, (u, side * v, w - 0.14), 0.105, bronze)
    for i in range(5):
        t = 0.7 + i * 0.048
        x, y, z = hull(t, 0.51)
        p = (x, side * y, z)
        q = (x, side * (y + 0.132), z)
        beam(p, q, 0.149, iron)
        hoop(*q, 0.149, 0.027, bronze)
    beam((-10.56, 0, -2.98), (-7.66, side * 0.5, -5.22), 0.036, iron)
    beam((-11.13, 0, 4.24), (-7.85, 0.27 * side, -4.04), 0.026, pitch)
    beam((10.66, 0, 3.7), (7.12, 0.47 * side, -4.55), 0.024, pitch)
    beam((8.99, 0, 2.22), (6.58, 0.53 * side, -4.53), 0.028, cord)
    # Copper pump tubes follow either gunwale.
    tube(
        [
            (1.03, side * 1.91, -5.36),
            (1.03, side * 2.28, -6.16),
            (1.34, side * 2.32, -6.42),
            (3.72, side * 2.17, -6.42),
            (4.29, side * 2.09, -6.15),
            (4.4, side * 1.84, -5.61),
        ],
        0.082,
        copper,
    )


# Distinctive upturned bow, signal pennants, sailcloth control surfaces.
def pennant(x, y, z, size, flag):
    beam((x, y, z), (x - 0.055 * size, y, z + size), 0.026 * size, bronze)
    beam(
        (x - 0.055 * size, y, z + size),
        (x - 0.055 * size, y, z + size * 1.022),
        size * 0.058,
        gold,
    )

    def silk(u, v, phase=0):
        # Counter the travelling wave at the luff, leaving the tips free.
        pin = (1 - u) ** 4
        side = sin(u * 7.5 - phase) + pin * sin(phase)
        lift = sin(9 * u + v - phase) + pin * (sin(v) - sin(v - phase))
        gust = 0.063 * u * sin(5 * u - phase) * sin(phase / 2) ** 2
        return (
            x + size * (u * (1.35 - 0.32 * sin(v * pi)) - 0.05),
            y + size * 0.15 * side,
            z + size * (0.975 - v * 0.393 - 0.21 * u + 0.056 * lift + gust),
        )

    cloth = patch("Silk", silk, 38, 10, flag)
    trim = tube([silk(k / 38, 0.08) for k in range(39)], 0.015 * size, cord)

    def flutter(fraction):
        phase = tau * fraction
        for k, vertex in enumerate(cloth.data.vertices):
            vertex.co = silk((k % 39) / 38, (k // 39) / 10, phase)
        cloth.data.update()
        for k, point in enumerate(trim.data.splines[0].points):
            point.co = (*silk(k / 38, 0.08, phase), 1)

    if version == "flags":
        if z < 0:
            moving_parts["bow"] = (flutter, (1816, 470, 80, 52))
        else:
            moving_parts["top"] = (flutter, (2096, 138, 80, 52))


pennant(-10.63, 0, -3.13, 1.74, blue)
pennant(-0.67, 0, 9.74, 1.63, blue)
for k, t in enumerate([-0.83, 0.0, 0.85]):

    def vane(u, v):
        lead = 9.48 + (1 - sin(pi * u)) * 0.16
        x = lead + 5.53 * u
        return (
            x,
            (-1.24 + 2.48 * v) * (0.15 + 0.88 * sin(pi * u)),
            4.52 + t * 2.6 + (v - 0.5) * (0.38 + 1.54 * sin(pi * u)) + 0.23 * u,
        )

    patch("Rudder", vane, 60, 8, copper)
    for j in [0, 1, 0.5]:
        tube([vane(i / 48, j) for i in range(49)], 0.043, bronze)
    for j in [0.18, 0.39, 0.62, 0.82]:
        beam(vane(j, 0), vane(j, 1), 0.032, iron)
    beam((10.55, 0, 4.52), vane(0.96, 0.5), 0.062, iron)
    beam((13.75, 0, 4.52), vane(0.37, 0.5), 0.051, bronze)

# Four twisted blades with brass edging. The propeller is pitched to clear
# the curved stern and its hub is supported by an external thrust bearing.
blade_wood = teak
if version == "motion":
    blade_wood = age(
        "Oiled blade",
        "2e1c18",
        "c8763e",
        1.35,
        (2.35, 10.5, 1),
        0.009,
        0.39,
        plank=True,
    )

engine_start = len(s.collection.objects)
shaft = Vector((9.33, 0, -5.91))
beam((5.68, 0, -5.91), shaft, 0.27, iron, 0.19, n=28)
beam((7.49, 0, -5.91), (8.15, 0, -5.91), 0.372, bronze, 0.291, n=24)
beam((9.13, 0, -5.91), (9.68, 0, -5.91), 0.461, bronze, 0.19, n=24)
propeller_start = len(s.collection.objects)
for j in range(4):
    ang = j * pi * 0.5 + 0.501
    axis = Vector((0, sin(ang), cos(ang)))
    tangent = Vector((0, cos(ang), -sin(ang)))

    def blade(u, v):
        chord = (v - 0.5) * (0.13 + 0.74 * sin(pi * u**1.53) ** 0.64)
        twist = 0.69 - 0.33 * u
        return (
            shaft
            + axis * (0.18 + 2.16 * u)
            + tangent * (chord * cos(twist) + u**2 * 0.409)
            + Vector((chord * sin(twist), 0, 0))
        )

    foil = patch("Propeller", blade, 36, 5, blade_wood)
    if version == "motion":
        # Use the same local wood grain on all four blades. Object-space
        # texture would jump at the seam between quarter-turn loops.
        uv = foil.data.uv_layers.new(name="Plank")
        for loop in foil.data.loops:
            row, col = divmod(loop.vertex_index, 37)
            u, v = col / 36, row / 5
            uv.data[loop.index].uv = (u, v * (0.6 + 0.4 * u) + 0.075 * sin(u * 5.3))
    for v in [0, 1]:
        tube([blade(i / 36, v) for i in range(37)], 0.023, gold)
    beam(blade(0.836, 0), blade(0.836, 1), 0.049, gold)
    beam(shaft, blade(0.23, 0.51), 0.115, bronze)

propeller_parts = list(s.collection.objects)[propeller_start:]
engine = set(list(s.collection.objects)[engine_start:])
rotor("prop", ship, shaft, 0, propeller_start, (2252, 548, 84, 144))

# Several miniature gas lanterns with separate light sources for spill.
lamps = []


def lantern(p, r):
    x, y, z = p
    lamps.append((x, y, z))
    for a, b, ra, rb, shade in [
        (-1.0, -0.81, 0.53, 0.76, bronze),
        (-0.81, 0.69, 0.558, 0.624, glass),
        (0.69, 1.27, 0.86, 0.23, bronze),
    ]:
        beam((x, y, z + r * a), (x, y, z + r * b), ra * r, shade, rb * r, n=12)
    for i in range(4):
        a = i * tau / 4.0
        u, v = x + 0.59 * r * sin(a), y + 0.59 * r * cos(a)
        beam((u, v, z - 0.94 * r), (u, v, z + 0.79 * r), r * 0.07, iron)


tube(
    [
        (5.49, -1.57, -3.27),
        (5.83, -1.57, -2.81),
        (6.39, -1.57, -2.81),
        (6.55, -1.57, -3.12),
    ],
    0.063,
    bronze,
)
lantern((6.55, -1.57, -3.47), 0.32)
tube([(-7.32, -0.539, -4.29), (-7.31, -0.661, -3.48)], 0.051, iron)
lantern((-7.31, -0.661, -3.24), 0.242)
lantern((-1.96, -1.99, -4.48), 0.215)
beam((-1.96, -1.99, -4.72), (-1.96, -1.99, -5.31), 0.048, bronze)

for j in range(3):
    x = -3.06 - j * 0.89
    y = -0.421 + j * 0.139
    beam((x, y, -5.42), (x, y, -4.39), 0.38, ash, 0.358, n=12)
    for z in [-4.98, -4.58]:
        beam((x, y, z), (x, y, z + 0.087), 0.403, iron)
for x, y, z in [(-3.14, -1.88, -6.86), (-2.38, -1.93, -6.62), (4.11, -1.73, -6.47)]:

    def sack(u, v):
        c = 0.363 * sin(v * pi) ** 0.46 * (1.3 - 0.83 * v)
        return x + c * cos(u * tau), y + c * sin(u * tau), z + (v - 0.5) * 1.21

    patch("Ballast", sack, 24, 22, canvas[1])
    beam((x, y, z + 0.52), (x, y, -5.14), 0.038, cord)
# Rock pinnacles partly hidden behind low cloud. The varied depth of the
# crags changes their exposure to blue aerial perspective.
sky_textures = [tex]


def fogged(m, top, depth, strength):
    mix = node(m, "MixShader")
    link(m, m.node_tree.nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    mist_node = node(m, "TexImage")
    mist_node.extension = "EXTEND"
    sky_textures.append(mist_node)
    link(m, node(m, "TexCoord").outputs["Window"], mist_node.inputs[0])
    haze = node(m, "Emission")
    link(m, mist_node.outputs[0], haze.inputs[0])
    link(m, haze.outputs[0], mix.inputs[2])
    m.cycles.emission_sampling = "NONE"

    world = node(m, "NewGeometry").outputs["Position"]
    axis = node(m, "SeparateXYZ")
    link(m, world, axis.inputs[0])
    f = node(m, "MapRange")
    f.inputs["From Min"].default_value = top - depth
    f.inputs["From Max"].default_value = top + 0.1
    f.inputs["To Min"].default_value = 1
    f.inputs["To Max"].default_value = strength
    f.interpolation_type = "SMOOTHSTEP"
    link(m, axis.outputs["Z"], f.inputs["Value"])
    link(m, f.outputs[0], mix.inputs[0])
    link(m, mix.outputs[0], m.node_tree.nodes["Material Output"].inputs[0])
    return m


def mountain(u, h, depth, scale, amount, mill=False):
    base = Vector(((u - 0.5) * depth / 1.6, depth - 160, depth * (0.5 - h) / 4.8))
    item = obj("Island", None, base)
    item.scale = (scale,) * 3
    rock = fogged(
        age("Basalt", "202b30", "62584a", 1.3, (2.6, 2.2, 0.81), 0.091),
        base.z,
        13 * scale,
        amount,
    )
    moss = fogged(
        age("Heather", "3b4c31", "6f853a", 3, (1, 1, 2), 0.081),
        base.z,
        18 * scale,
        amount,
    )
    evergreen = fogged(mat("Pine", "25352a"), base.z, 20 * scale, amount * 0.72)

    def mass(a, t):
        a *= tau
        r = 4.25 + (6.3 + 6 * sin(u * 370)) * t**0.76
        crag = noise.ridged_multi_fractal(
            (cos(a) * 2.7, sin(a) * 2.7, 2.77 * t + u * 42), 0.72, 2.3, 5, 0.98, 2.05
        )
        r *= 0.65 + 0.39 * crag
        return (
            r * cos(a) + t * (sin(u * 220) * 9),
            r * sin(a),
            -21 * t - 0.98 * crag - 0.47 * sin(7 * a + 8 * t),
        )

    patch("Cliff", mass, 160, 46, rock, item, False)

    def grass(a, t):
        x, y, z = mass(a, 0)
        return (
            x * t,
            y * t,
            z * t**3
            + 0.33 * sin(23 * a) * t * sin(t * 8)
            + 0.17 * noise.fractal((x * t, y * t, 4), 0.7, 2.1, 5),
        )

    patch("Heather", grass, 160, 16, moss, item, False)
    # Small trees grouped in windbreaks.
    cutoff = len(s.collection.objects)
    for i in range(39):
        x, y, z = grass(rand(0, 1), rand(0.64, 0.93))
        if mill and abs(x) < 1.68 and y < 0:
            continue
        beam(
            (x, y, z - 0.19),
            (x + 0.072, y, z + rand(0.5, 1.51)),
            rand(0.135, 0.33),
            evergreen,
            0.01,
        )
    if mill:
        wall = fogged(mat("Limewash", "e6cfa3"), base.z, 16 * scale, amount * 0.92)
        roof = fogged(mat("Mill roof", "652d1c"), base.z, 16 * scale, amount * 0.87)
        sail = fogged(mat("Mill sails", "795139"), base.z, 16 * scale, amount * 0.84)
        beam((0, 0, -0.05), (0, 0, 3.52), 1.14, wall, 0.77, n=16)
        beam((0, 0, 3.51), (0, 0, 4.84), 1.02, roof, 0.17, n=16)
        box((-1.94, 0.41, 0.65), (2.42, 1.77, 1.42), wall)
        box((-1.94, 0.41, 1.47), (2.77, 2.13, 0.32), roof)
        box((0, -1.11, 0.81), (0.46, 0.12, 0.81), glass)
        box((-1.82, -0.49, 0.796), (0.38, 0.12, 0.55), glass)
        hub = Vector((0, -1.28, 3.48))
        beam(hub, (0, 0, 3.48), 0.245, sail)
        sail_start = len(s.collection.objects)
        for i in range(4):
            angle = i * pi / 2 + (0.58 if u > 0.55 else 1.22)
            side = Vector((sin(angle), 0, cos(angle)))
            plane = Vector((cos(angle), 0, -sin(angle)))
            beam(hub, hub + side * 3.27, 0.11, sail, 0.091)
            patch(
                "Canvas sail",
                lambda a, b: (
                    hub + side * (0.98 + a * 2.29) + plane * (b * (0.54 + 0.15 * a))
                ),
                1,
                1,
                sail,
            )
    for ob in list(s.collection.objects)[cutoff:]:
        ob.parent = item
    if mill:
        if u > 0.55:
            rotor("near", item, hub, 1, sail_start, (1620, 520, 100, 100))
        else:
            rotor("far", item, hub, 1, sail_start, (1378, 580, 76, 76))


mountain(0.524, 0.717, 805, 1.47, 0.58, True)
mountain(0.584, 0.742, 660, 1.64, 0.54)
mountain(0.618, 0.679, 492, 1.37, 0.24, True)
mountain(0.65, 0.735, 507, 0.894, 0.58)
mountain(0.422, 0.768, 850, 1.2, 0.49)
mountain(0.962, 0.661, 745, 1.38, 0.57)
mountain(0.995, 0.629, 709, 1.65, 0.43)
mountain(1.019, 0.614, 619, 1.67, 0.48)

bpy.context.view_layer.update()
for point in [*lamps, (2.6, -1.79, -4.24), (-1, -4.4, 0.86)]:
    x, y, _ = world_to_camera_view(s, s.camera, ship.matrix_world @ Vector(point))
    print("Lamp", point, round(x, 5), round(1 - y, 5), flush=True)
world = bpy.data.worlds.new("Sky light")
s.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
switch(bg.inputs["Color"], rgba("c8daff"), rgba("6d93d5"))
switch(bg.inputs["Strength"], 0.61, 0.24)


def lamp(typ, pos, r, day, night, powers, parent=None):
    data = bpy.data.lights.new(typ, typ)
    switch(data, rgba(day)[:3], rgba(night)[:3])
    switch(data, powers[0], powers[1])
    item = obj(typ, data, pos, parent)
    if typ == "SUN":
        item.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        data.angle = r
    else:
        data.shadow_soft_size = r
    return item


lamp("SUN", (-2.9, 2.25, 1.47), 0.054, "ffab61", "76baff", (12.6, 2.68))
lamp("SUN", (-2.2, -3, 1.4), 0.29, "ffdba1", "8bbeff", (0.75, 0.72))
lamp("SUN", (2.2, 2.7, 1.35), 0.13, "b0d8ff", "5dbbff", (1.32, 0.89))

for p in lamps:
    lamp("POINT", p, 0.37, "ffb362", "ff8d40", (1.2, 79.0), ship)
lamp("POINT", (0, -3.5, -1.31), 1.62, "ffaf50", "ff8d32", (38.0, 754.0), ship)
lamp("POINT", (-1.87, -2.8, -4.33), 0.71, "ffb365", "ff9c38", (14.0, 122.0), ship)


def render_motion(night):
    """Native camera crops. Render the chosen atlas only."""
    if W != 2700:
        raise ValueError("The airship atlas requires the 2700 × 900 camera")
    s.render.use_persistent_data = True
    s.render.use_border = s.render.use_crop_to_border = True
    for name, (pose, bounds) in moving_parts.items():
        # Render the shaft, thrust bearing and blades as one RGBA element.
        # Keep reflections from the hull and sky, but don't repeat the
        # stationary lamp or rigging in every frame of the rotating part.
        transparent = name == "prop"
        frames = PROPELLER_FRAMES if transparent else DETAIL_FRAMES
        hidden = []
        if transparent:
            for item in ship.children_recursive:
                if item not in engine and item.type in {"MESH", "CURVE"}:
                    item.visible_camera = False
                    hidden.append(item)
        s.cycles.samples = 144 if transparent else int(samples)
        plate.visible_camera = not transparent
        s.render.film_transparent = transparent
        s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
        x, y, w, h = bounds
        # Blender crops from the bottom left and truncates to integer pixels.
        s.render.border_min_x = (x + 0.1) / W
        s.render.border_max_x = (x + w + 0.1) / W
        s.render.border_min_y = (900 - y - h + 0.1) / 900
        s.render.border_max_y = (900 - y + 0.1) / 900
        digits = len(str(frames * 2 - 1))
        for i in range(frames):
            pose(i / frames)
            index = frames * int(night) + i
            s.render.filepath = os.path.join(out, f"{name}-{index:0{digits}}.png")
            bpy.ops.render.render(write_still=True)
        pose(0)
        for item in hidden:
            item.visible_camera = True


for night in [False, True]:
    phase = "night" if night else "day"
    if version not in ["both", phase, "motion", "flags"]:
        continue
    for socket, day_value, night_value in states:
        value = night_value if night else day_value
        if isinstance(socket, bpy.types.Light):
            if isinstance(value, tuple):
                socket.color = value
            else:
                socket.energy = value
        else:
            socket.default_value = value
    for skytex in sky_textures:
        skytex.image = skies[int(night)]
    if version in ("motion", "flags"):
        render_motion(night)
        continue
    s.render.filepath = os.path.join(out, phase + "-air.png")
    bpy.ops.render.render(write_still=True)
