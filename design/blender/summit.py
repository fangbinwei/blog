"""Alpine Dawn. Full-scale explorer and alpine valley, in meters, rendered with Blender 5.3 Cycles.

From the project root, with Blender 5.3 and cwebp installed, run
blender -b --factory-startup --python design/blender/summit.py -- /tmp 2700 72 both
for phase in day night; do
    cwebp -quiet -m 6 -sharp_yuv -q 89 /tmp/$phase-summit.png -o content/public/$phase-summit.webp
    cwebp -quiet -crop 900 0 1800 900 -resize 480 240 -q 78 content/public/$phase-summit.webp -o content/public/scenes/$phase-summit.webp
done
"""

import bpy
from math import sin, cos, tau, pi
from mathutils import Vector, noise
from math import exp
from bpy_extras.object_utils import world_to_camera_view
from random import Random
import os
import sys

out, width, samples, mode = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(samples)
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = int(width), int(width) // 3
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"
rng = Random(130)
rr = rng.uniform
pick = rng.choice


def obj(name, data, pos):
    item = bpy.data.objects.new(name, data)
    scene.collection.objects.link(item)
    item.location = pos
    return item


cam = bpy.data.cameras.new("Horizon")
cam.type = "PERSP"
cam.lens = 36 / 1.08
cam.shift_y = 0.00333333333
cam.clip_end = 40000
camera = obj("Camera", cam, (0, 0, 0))
camera.rotation_euler.x = pi / 2
scene.camera = camera


def rgb(col):
    return tuple((int(col[i : i + 2], 16) / 255) ** 2.2 for i in range(0, 6, 2))


def rgba(col):
    return (*rgb(col), 1)


def matte(name, col, rough=0.66, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    surf = m.node_tree.nodes["Principled BSDF"]
    surf.inputs["Base Color"].default_value = rgba(col)
    surf.inputs["Roughness"].default_value = rough
    surf.inputs["Metallic"].default_value = metal
    return m


def glow(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    emission = nodes.new("ShaderNodeEmission")
    links.new(emission.outputs[0], nodes["Material Output"].inputs[0])
    return m, emission.inputs[0], emission.inputs[1]


def mesh(name, verts, faces, m, pos, bevel=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(m)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    item = obj(name, data, pos)
    if bevel:
        mod = item.modifiers.new("Soft edges", "BEVEL")
        mod.width, mod.segments = bevel, 3
        item.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return item


def box(pos, size, m, edge=0.025, rot=0):
    verts = [
        (x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)
        for z in (-1, 1)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [
        (i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)
    ]
    o = mesh("Block", verts, faces, m, pos, edge)
    o.rotation_euler.z = rot
    return o


def rings(pos, levels, m, n=32, edge=0.015, smooth=False, jitter=0):
    spokes = [rr(1 - jitter, 1 + jitter) for i in range(n)]
    verts = [
        (cos(tau * i / n) * r * spokes[i], sin(tau * i / n) * r * spokes[i], z)
        for z, r in levels
        for i in range(n)
    ]
    end = len(verts) - n
    faces = [list(reversed(range(n))), list(range(end, end + n))]
    for j in range(0, end, n):
        faces.extend(
            (j + i, j + (i + 1) % n, j + (i + 1) % n + n, j + n + i) for i in range(n)
        )
    return mesh("Turned", verts, faces, m, pos, edge, smooth)


def cyl(pos, r, h, m, n=32, edge=0.012):
    return rings(pos, [(-h / 2, r), (h / 2, r)], m, n, edge)


def orb(pos, scale, m, n=18):
    lev = [
        (sin(a) * scale[2], max(0.001, cos(a)))
        for a in [pi * (i / (n // 2) - 0.5) for i in range(n // 2 + 1)]
    ]
    o = rings(pos, lev, m, n, 0, True)
    o.scale = (*scale[:2], 1)
    return o


def rod(p, q, r, m, n=10):
    a, b = Vector(p), Vector(q)
    o = cyl((a + b) / 2, r, (b - a).length, m, n, 0)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


def light(kind, pos, size):
    data = bpy.data.lights.new(kind, kind)
    item = obj(kind, data, pos)
    if kind == "SUN":
        item.rotation_euler = Vector(pos).to_track_quat("Z", "Y").to_euler()
        data.angle = size
    else:
        data.shadow_soft_size = size
    return data


scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.cycles.max_bounces = 4
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.019
scene.cycles.seed = 219
scene.render.use_persistent_data = True


# Coordinate system in physical metres. Materials use two different octaves of grain.
def node(material, kind):
    return material.node_tree.nodes.new("ShaderNode" + kind)


def link(material, out, inp):
    material.node_tree.links.new(out, inp)


def texture(m, coord, scale, detail=5, rough=0.61):
    n = node(m, "TexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    link(m, coord, n.inputs[0])
    return n.outputs["Fac"]


def ramp(m, x, stops):
    n = node(m, "ValToRGB")
    elems = n.color_ramp.elements
    for i, (p, col) in enumerate(stops):
        e = elems[i] if i < 2 else elems.new(p)
        e.position = p
        e.color = rgba(col) if isinstance(col, str) else (*([col] * 3), 1)
    link(m, x, n.inputs["Fac"])
    return n.outputs[0]


def mixed(m, fac, first, second, blend="MIX"):
    n = node(m, "MixRGB")
    n.blend_type = blend
    for value, inp in zip([fac, first, second], n.inputs):
        if isinstance(value, (int, float, tuple)):
            inp.default_value = value
        else:
            link(m, value, inp)
    return n.outputs[0]


def calc(m, kind, a, b):
    op = node(m, "Math")
    op.operation = kind
    for i, c in enumerate((a, b)):
        if isinstance(c, (int, float)):
            op.inputs[i].default_value = c
        else:
            link(m, c, op.inputs[i])
    return op.outputs[0]


def coord(m, scale=(1, 1, 1)):
    n = node(m, "VectorMath")
    n.operation = "MULTIPLY"
    n.inputs[1].default_value = scale
    link(m, node(m, "NewGeometry").outputs["Position"], n.inputs[0])
    return n.outputs[0]


def surf(m):
    return m.node_tree.nodes["Principled BSDF"].inputs


def worn(name, dark, mid, pale, scale=0.75, grain=0.078, stretch=(1, 1, 1), rough=0.78):
    m = matte(name, mid, rough)
    stone = coord(m, stretch)
    v = texture(m, stone, scale, 7, 0.66)
    broad = ramp(m, v, [(0.33, dark), (0.52, mid), (0.645, pale)])
    fleck = texture(m, stone, scale * 7, 4)
    col = mixed(m, 0.46, broad, fleck, "MULTIPLY")
    link(m, col, surf(m)["Base Color"])
    b = node(m, "Bump")
    b.inputs["Distance"].default_value = grain
    b.inputs["Strength"].default_value = 0.69
    link(m, mixed(m, 0.4, v, fleck), b.inputs["Height"])
    link(m, b.outputs["Normal"], surf(m)["Normal"])
    return m


# The optical axis is horizontal and the head of the valley points northeast.
# All dimensions are in metres. 'u' is the horizontal field fraction.
def world(u, depth, z):
    return (u - 0.5) * 1.08 * depth, depth, z


def clamp(x, lo=0, hi=1):
    return min(max(x, lo), hi)


def ridge(x, y, n=5):
    return noise.ridged_multi_fractal((x, y, 7.243), 0.81, 2.18, n, 0.96, 1.88)


def fbm(x, y, n=4):
    return noise.fractal((x, y, 1.731), 0.79, 2.04, n)


def grid(name, nx, ny, positions, m, smooth=False):
    f = [
        (a, a + 1, a + nx + 2, a + nx + 1)
        for j in range(ny)
        for a in range(j * (nx + 1), j * (nx + 1) + nx)
    ]
    return mesh(name, positions, f, m, (0, 0, 0), 0, smooth)


def scalar(m, node_type, vector, key):
    part = node(m, node_type)
    link(m, vector, part.inputs[0])
    return part.outputs[key]


def mathmix(m, fac, a, b):
    s = calc(m, "SUBTRACT", b, a)
    return calc(m, "ADD", a, calc(m, "MULTIPLY", s, fac))


def dist(m, axis="Y"):
    return scalar(m, "SeparateXYZ", node(m, "NewGeometry").outputs["Position"], axis)


def vary(socket, day, night):
    states.append((socket, day, night))


def tint(m, day, night):
    n = node(m, "RGB").outputs[0]
    vary(n, rgba(day), rgba(night))
    return n


states = []


# Atmospheric attenuation increases with distance, and collects in the valleys.
# Mixing after scattering keeps hard geometric ridgelines at high elevations.
def atmosphere(m, fac, day, night, day_intensity, night_intensity):
    diffuse = m.node_tree.nodes["Principled BSDF"]
    fog = node(m, "Emission")
    vary(fog.inputs[0], rgba(day), rgba(night))
    vary(fog.inputs[1], day_intensity, night_intensity)
    blend = node(m, "MixShader")
    link(m, fac, blend.inputs[0])
    link(m, diffuse.outputs[0], blend.inputs[1])
    link(m, fog.outputs[0], blend.inputs[2])
    link(m, blend.outputs[0], m.node_tree.nodes["Material Output"].inputs[0])
    m.cycles.emission_sampling = "NONE"


mountain = worn("Schist", "192630", "51616a", "a89a8a", 0.039, 5.44, (0.88, 0.6, 1.54))
# Snow follows the shallower eddies and bowls in the craggy relief.
height = dist(mountain, "Z")
angle = scalar(
    mountain, "SeparateXYZ", node(mountain, "NewGeometry").outputs["Normal"], "Z"
)
snow = texture(mountain, coord(mountain, (1.4, 0.85, 0.67)), 0.018, 6, 0.59)
snowline = calc(mountain, "MULTIPLY", height, 0.00123)
cap = calc(mountain, "ADD", calc(mountain, "MULTIPLY", snow, 0.68), angle)
cap = calc(mountain, "ADD", snowline, cap)
cap = calc(mountain, "SUBTRACT", cap, 0.85)
fac = ramp(mountain, cap, [(0.482, 0), (0.75, 0.979)])
raw = surf(mountain)["Base Color"].links[0].from_socket
link(mountain, mixed(mountain, fac, raw, rgba("fff3e4")), surf(mountain)["Base Color"])
snowfog = calc(mountain, "MULTIPLY", calc(mountain, "ADD", height, 285), 0.00075)
low = ramp(mountain, snowfog, [(0.0, 0.88), (0.23, 0.49), (0.47, 0.18), (0.98, 0.064)])
atmosphere(mountain, low, "b5d1ea", "526ead", 1.15, 0.50)


def cone(u, c, w, p):
    t = max(0, 1 - abs(u - c) / w)
    return p * t**1.02


def alpine(name, base, nx, ny, peaks, seed):
    verts = []
    minima = [2] * nx
    for i in range(nx + 1):
        u = i / nx * 1.07 - 0.04
        summit = max(cone(u, *peak) for peak in peaks)
        high = (
            summit
            + 0.006
            + fbm(u * 27, seed + 17, 6) * 0.0088
            - 0.062 * clamp((0.42 - u) * 7)
        )
        # Wind erosion makes deep troughs between broken buttresses.
        tip = base * (1 + 0.017 * fbm(u * 4, seed + 5, 2))
        for j in range(ny + 1):
            v = (j / ny - 0.69) * 0.31
            y = tip + v * base
            ref = u + v * 0.14 + 0.008 * fbm(39 * u, v * 4 + seed, 3)
            a = ridge(29 * ref, 8 * v + seed, 7) - 1.08
            b = ridge(118 * ref, 56 * v + seed, 5) - 1.16
            c = fbm(86 * u, v * 99 + seed, 4)
            slope = abs(v) * (0.582 if v < 0 else 0.84)
            # Angular scree eroded along the exposed faces.
            fold = ridge(280 * ref, 79 * v + seed, 4) - 1.14
            z = base * (
                high - slope + 0.0106 * a + 0.0047 * b + 0.0024 * c + 0.0021 * fold
            )
            verts.append(world(u, y, z))
            if i < nx:
                minima[i] = min(minima[i], 0.51 - z / (0.36 * y))
    print(
        name,
        "skyline near saddle",
        [
            (round((i / nx) * 1.07 - 0.04, 3), round(minima[i], 3))
            for i in range(nx)
            if 0.596 < i / nx * 1.07 - 0.04 < 0.708 and i % 7 == 0
        ],
        flush=True,
    )
    # Surface is sampled in columns of constant viewing direction.
    vertices = [verts[i * (ny + 1) + j] for j in range(ny + 1) for i in range(nx + 1)]
    grid(name, nx, ny, vertices, mountain, True)


alpine(
    "High Alps",
    13700,
    2210,
    177,
    [
        (0.152, 0.08, 0.014),
        (0.352, 0.086, 0.008),
        (0.409, 0.097, 0.024),
        (0.445, 0.047, 0.025),
        (0.497, 0.067, 0.042),
        (0.536, 0.065, 0.028),
        (0.564, 0.080, 0.056),
        (0.592, 0.044, 0.021),
        (0.735, 0.072, 0.037),
        (0.774, 0.093, 0.051),
        (0.832, 0.083, 0.044),
        (0.876, 0.082, 0.070),
        (0.936, 0.085, 0.031),
    ],
    2.7,
)
alpine(
    "Near Alps",
    9270,
    2080,
    164,
    [
        (0.383, 0.063, 0.012),
        (0.497, 0.057, 0.023),
        (0.542, 0.059, 0.028),
        (0.591, 0.056, 0.036),
        (0.623, 0.037, 0.004),
        (0.727, 0.069, 0.036),
        (0.797, 0.064, 0.017),
        (0.842, 0.083, 0.032),
        (0.87, 0.069, 0.024),
        (0.919, 0.085, 0.047),
    ],
    8.6,
)


# River doubles back through a set of overlapping pine-covered shoulders.
def stream(v):
    return (
        0.555
        + v * 0.137
        + (0.052 - 0.041 * v) * sin(18 * v - 0.54)
        + 0.0021 * sin(37 * v)
    )


def width(v):
    return 0.0138 - 0.0113 * v


def elevation(u, v):
    # v rises from 0 at the lower frame to 1 under the far peaks.
    y = 304 / (0.36 * (0.50 - 0.428 * v))
    a = abs(u - stream(v))
    b = max(0, a - width(v))
    cover = clamp(b * 75)
    relief = fbm(u * 14, v * 8, 4)
    shoulder = max(
        0,
        0.46
        + 0.412 * sin(18.9 * v + (pi if u < stream(v) else 0) + 0.45)
        + 0.19 * relief,
    )
    # Open river bends lie in the flatter centre of the valley.
    inside = clamp((0.168 - a) / 0.094)
    fluvial = max(
        0, 0.42 + 0.30 * sin(15.8 * v + (pi if u < stream(v) else 0)) + 0.19 * relief
    )
    shoulder = (1 - inside) * shoulder + inside * fluvial
    slope = clamp(1 - exp(-b * 13)) * (1 - 0.23 * inside)
    rise = (0.019 + 0.092 * shoulder) * slope * (1 - 0.55 * v)
    near = clamp(1 - (u - 0.6) ** 2 * 1.73) * (1 - 0.20 * clamp((v - 0.74) / 0.24))
    z = (
        -309
        + y * (near * rise + cover * (relief * 0.007 + 0.0018 * fbm(69 * u, v * 22, 4)))
        + 4.3 * fbm(106 * u, v * 71, 3)
    )
    return world(u, y, z)


forests = worn(
    "Boreal forest", "071d21", "1b4633", "799454", 0.079, 2.13, (1.6, 1.6, 0.43)
)
air = calc(forests, "MULTIPLY", dist(forests), 0.000085)
score = texture(forests, coord(forests, (0.68, 0.4, 5.6)), 0.0018, 5)
mist = calc(forests, "MULTIPLY", calc(forests, "ADD", dist(forests, "Z"), 322), 0.0028)
fogfloor = ramp(forests, mist, [(0, 0.54), (0.18, 0.31), (0.37, 0.074), (0.9, 0.027)])
treefog = calc(
    forests,
    "ADD",
    calc(forests, "MULTIPLY", air, 0.74),
    calc(forests, "MULTIPLY", fogfloor, 0.66),
)
treefog = calc(
    forests,
    "ADD",
    treefog,
    calc(forests, "MULTIPLY", calc(forests, "SUBTRACT", score, 0.5), 0.26),
)
atmosphere(forests, treefog, "a9d0dc", "5474af", 1.13, 0.69)
nx, ny = 1440, 450
positions = [
    elevation(i / nx * 1.102 - 0.052, j / ny * 1.54 - 0.54)
    for j in range(ny + 1)
    for i in range(nx + 1)
]
grid("Pine valley", nx, ny, positions, forests, True)
# Clusters of spruce grow on adjacent shoulders. Saplings thin out along the
# gravel flood plain. Separate seeds keep the outcrop independent of the forest.
saplings = Random(409)
displace = saplings.uniform
plant_v, plant_f = [], []
tiers = (
    (0.06, 1.00, 0.53),
    (0.29, 0.88, 0.68),
    (0.48, 0.72, 0.86),
    (0.69, 0.46, 1.00),
)
for i in range(0, len(positions), 2):
    x, y, z = positions[i]
    if z < -300 or y > 7900 or z < -0.185 * y - 25:
        continue
    u = x / (1.08 * y) + 0.5
    v = (0.50 - 304 / (0.36 * y)) / 0.428
    if abs(u - stream(v)) < width(v) * 1.27:
        continue
    stand = fbm(x * 0.0037, y * 0.0044, 3) + 0.27 * fbm(x * 0.026, y * 0.022, 2)
    if saplings.random() > 0.49 + 0.95 * stand:
        continue
    x += displace(-0.001, 0.001) * y
    y += displace(-0.002, 0.002) * y
    h = displace(8.2, 18.6) * clamp(1.0 + 0.42 * stand, 0.49, 1.26)
    h *= clamp((z + 307) / 32, 0.52, 1.0)
    r = h * displace(0.141, 0.274)
    # Use the angular height at 2700 px wide to choose a stable canopy mesh.
    visible = tiers if h * 2500 / y > 8 else ((0.07, 1.0, 1.0),)
    for base, radius, tip in visible:
        k = len(plant_v)
        lean = displace(-0.12, 0.12) * r
        plant_v.append((x + lean, y, z + h * tip))
        rot = displace(0, tau)
        points = 8 if h * 2500 / y > 11 else 5
        for j in range(points):
            a = rot + tau * (j + displace(-0.12, 0.12)) / points
            length = radius * r * displace(0.86, 1.23) * (0.56 if j % 2 else 1.0)
            plant_v.append(
                (
                    x + length * cos(a),
                    y + length * sin(a),
                    z + h * (base + displace(-0.118, 0.048)),
                )
            )
            plant_f.append((k, k + j + 1, k + (j + 1) % points + 1))
mesh("Forest canopy", plant_v, plant_f, forests, (0, 0, 0))
del plant_v, plant_f, positions

water = matte("Meltwater", "30616a", 0.204)
flow = texture(water, coord(water, (0.18, 4.2, 1)), 0.077, 5, 0.59)
bank = node(water, "Attribute")
bank.attribute_name = "Watercourse"
bank_mix = scalar(water, "SeparateXYZ", bank.outputs["Color"], "X")
bump = node(water, "Bump")
bump.inputs["Distance"].default_value = 0.39
bump.inputs["Strength"].default_value = 0.38
link(water, flow, bump.inputs["Height"])
link(water, bump.outputs[0], surf(water)["Normal"])
# A belt of sun glitter between the cool reflections along either bank.
ripples = ramp(water, flow, [(0.23, 0.05), (0.45, 0.26), (0.53, 0.73), (0.61, 1.69)])
glint = calc(water, "MULTIPLY", ripples, bank_mix)
cold = tint(water, "1b323b", "315792")
warm = tint(water, "ffac46", "a1ccff")
link(
    water,
    mixed(water, 1, cold, mixed(water, 1, warm, glint, "MULTIPLY"), "ADD"),
    surf(water)["Emission Color"],
)
vary(surf(water)["Emission Strength"], 4.31, 0.92)
distance = calc(water, "MULTIPLY", dist(water), 0.000125)
halo = ramp(water, distance, [(0, 0.02), (0.49, 0.03), (0.92, 0.68), (1, 0.91)])
atmosphere(water, halo, "abcad1", "4973aa", 1.04, 0.57)


def meltwater(v, side):
    y = 304 / (0.36 * (0.50 - 0.428 * v))
    w = (
        width(v)
        * (
            1.21
            + 0.46 * fbm(v * 21, 1.88 if side > 0 else -1.88)
            + 0.16 * fbm(v * 122, 4.27)
        )
        * clamp((1 - v) * 7)
    )
    return world(stream(v) + side * w, y, -304)


nx, ny = 18, 1120
positions = []
values = []
for j in range(ny + 1):
    v = j / ny * 1.27 - 0.27
    for i in range(nx + 1):
        side = i / nx * 2 - 1
        x, y, z = meltwater(v, side)
        positions.append((x, y, z))
        fleck = fbm(x * 0.047, y * 0.009, 3)
        pool = exp(-((x / y - 0.142) ** 2) * 177)
        bank = clamp((1 - abs(side)) * 2.61 - 0.53 + fleck * 0.96)
        values.extend((bank * (0.12 + 0.88 * pool), 0, 0, 1))
streambed = grid("Meltwater ribbon", nx, ny, positions, water)
color = streambed.data.color_attributes.new(
    name="Watercourse", type="FLOAT_COLOR", domain="POINT"
)
color.data.foreach_set("color", values)
del positions, values
# Low gravel bars break the far margin on slower bends.
shingle = worn("River pebbles", "323931", "817858", "c8b888", 0.049, 0.56)
atmosphere(
    shingle,
    calc(shingle, "MULTIPLY", dist(shingle), 0.000163),
    "a9d0dc",
    "516fa7",
    1.19,
    0.72,
)
for pos, scale, side in (
    (0.193, 0.01, 0.72),
    (0.302, 0.009, -0.62),
    (0.616, 0.008, 0.64),
    (0.773, 0.012, -0.69),
):
    bars = []
    for j in range(45):
        f = j / 44 * 2 - 1
        v = pos + scale * f
        center = side + 0.073 * sin(f * 3.4 + 61 * pos)
        w = (1 - abs(f) ** 1.74) * (1 + fbm(19 * f, 9 * pos) * 0.26) * 0.23
        for n in range(-3, 4):
            x, y, z = meltwater(v, center + n / 3 * w)
            bars.append((x, y, z + 0.33 + (3 - abs(n)) * w * 2))
    grid("Shingle bar", 6, 44, bars, shingle)
rng.seed(1134)

# A few distant houses in clearings at blue hour.
village, lamp, glowpower = glow("Alpine village")
vary(glowpower, 1.08, 4.02)
vary(lamp, rgba("bccbad"), rgba("ffad4e"))
for t, s in ((0.265, 1), (0.496, -1), (0.654, 1), (0.774, -1)):
    for _ in range(rng.randrange(10, 21)):
        v = t + rr(-0.021, 0.019)
        x, y, z = elevation(stream(v) + s * (width(v) + rr(0.009, 0.024)), v)
        if z < -303:
            continue
        r = rr(0.97, 1.78)
        orb((x, y, z + 5.77), (r, r, r), village, 8)


# Clear morning sky with brushed cirrus at high altitude.
sky, skycolor, energy = glow("Above the pass")
vary(energy, 2.25, 0.49)
gradient = node(sky, "ValToRGB")
elev = calc(sky, "MULTIPLY", dist(sky, "Z"), 1 / 3550)
link(sky, elev, gradient.inputs[0])
stops = gradient.color_ramp.elements
stops[0].position = 0.015
stops[1].position = 0.943
stops.new(0.194)
stops.new(0.432)
for stop, day, night in zip(
    stops,
    ["fff6c8", "ffd49f", "6baad0", "247cad"],
    ["587fb2", "28467a", "112855", "09132d"],
):
    vary(stop, rgba(day), rgba(night))
v = coord(sky, (0.246, 0.3, 3.4))
strata = texture(sky, v, 0.0019, 7, 0.596)
plume = texture(sky, v, 0.0068, 5, 0.61)
density = ramp(sky, mixed(sky, 0.22, strata, plume), [(0.51, 0), (0.69, 0.94)])
bank = ramp(sky, elev, [(0.13, 0), (0.31, 1), (0.59, 0.27), (0.85, 0)])
cirrus = calc(sky, "MULTIPLY", density, bank)
layer = mixed(sky, cirrus, gradient.outputs[0], tint(sky, "ffe8cc", "123263"))
link(sky, layer, skycolor)
dome = mesh(
    "Sky",
    [
        (-17600, 21300, -5000),
        (17600, 21300, -5000),
        (17600, 21300, 10500),
        (-17600, 21300, 10500),
    ],
    [(0, 1, 2, 3)],
    sky,
    (0, 0, 0),
)
dome.visible_diffuse = dome.visible_shadow = False
sky.cycles.emission_sampling = "NONE"


# Foreground ledges under the traveler's boots, with oblique fractured beds.
granite = [
    worn("Granite", a, b, c, 2.14, 0.193, (0.87, 1, 1.67))
    for a, b, c in (
        ("101d20", "3b4a50", "b1a285"),
        ("1c2432", "465259", "aea28c"),
        ("112538", "394955", "837555"),
        ("10161b", "252f36", "7e7b6a"),
    )
]
turf = worn("Sedge beds", "202210", "504e24", "aea053", 2.91, 0.064)
fall = -2.585
anchor = world(0.79, 28, fall)
px, py, pz = anchor


def shelf(x, y):
    lateral = x - px
    gap = max(0, abs(y - py) - 0.49)
    drop = max(0, -lateral - 1.12)
    slip = clamp(max(abs(lateral) - 0.20, gap) * 1.68)
    base = (
        pz
        - 0.063
        - 0.26 * gap
        - 0.04 * gap**2
        - 2.49 * drop
        + 0.13 * max(0, lateral - 2.27)
    )
    return base + slip * (
        0.137 * fbm(x * 0.91, y * 0.76)
        + 0.133 * fbm(x * 2.1, y * 1.31)
        - 0.084 * abs(lateral)
    )


def block(x, y, z, w, d, h, angle, tilt, m, chip=True):
    # Irregular convex outlines and broken bevels.
    n = rng.randrange(6, 11)
    points = []
    polys = []
    spokes = [rr(0.69, 1.31) for _ in range(n)]
    for row, (elev, rad) in enumerate(
        [(-0.89, 0.67), (-0.56, 1.14), (-0.09, 1), (0, 0.7)]
    ):
        for k in range(n):
            theta = k * tau / n + rr(-0.13, 0.13)
            dx = cos(theta) * w * rr(0.48, 0.55) * rad * spokes[k]
            dy = sin(theta) * d * rr(0.48, 0.55) * rad * spokes[k]
            dz = h * (elev + rr(-0.048, 0.046) * (1 if chip else 0.07))
            sx = dx * cos(tilt) + dz * sin(tilt)
            points.append(
                (
                    cos(angle) * sx - dy * sin(angle),
                    sin(angle) * sx + dy * cos(angle),
                    dz * cos(tilt) - dx * sin(tilt),
                )
            )
            if row:
                j = row * n
                next_idx = (k + 1) % n
                polys.extend(
                    [
                        (j + k - n, j + next_idx - n, j + k),
                        (j + next_idx - n, j + next_idx, j + k),
                    ]
                )
    polys.append(tuple(range(3 * n, 4 * n)))
    return mesh(
        "Split slab",
        points,
        polys,
        m,
        (x, y, z),
        min(0.023, w * 0.019) if w > 0.54 else 0,
    )


floor = [
    (x, y, shelf(x, y) - 0.224)
    for j in range(121)
    for i in range(131)
    for x, y in [(4.2 + i * 0.092, 18.1 + j * 0.131)]
]
grid("The lookout", 130, 120, floor, turf)
for j in range(16):
    y = 22.7 + j * 0.57
    for i in range(12):
        x = 6.44 + i * 0.72 + rr(-0.22, 0.22)
        if abs(x - px) < 0.83 and abs(y - py) < 0.82:
            continue
        top = shelf(x, y) + rr(-0.34, 0.073)
        block(
            x,
            y,
            top,
            rr(1, 2.46),
            rr(1.28, 2.21),
            rr(1.4, 3.92),
            rr(-0.49, 1.31),
            rr(-0.53, 0.09),
            pick(granite),
        )
for j in range(152):
    x, y = rr(6, 12), rr(22.4, 28.7)
    if abs(x - px) < 0.57 and abs(y - py) < 0.65:
        continue
    scale = rr(0.126, 0.69)
    block(
        x,
        y,
        shelf(x, y) - rr(0.02, 0.33),
        scale * 1.93,
        scale * 1.62,
        scale * 1.39,
        rr(-0.68, 1.5),
        rr(-0.1, 0.32),
        pick(granite),
    )
block(px, py, pz, 2.23, 1.77, 3.47, 0.47, 0.008, granite[1], False)

# Seed heads and bowed tufts in the pockets between rocks.
sedges = [
    matte("Straw", c)
    for c in (
        "bf8721",
        "8f751e",
        "e7a92e",
        "c79127",
        "a07316",
        "686014",
        "59491e",
        "e1bb6e",
    )
]
vv, ff, ids = [], [], []
for _ in range(660):
    x, y = rr(7.06, 12.8), rr(22, 29)
    if abs(x - px) < 0.72 and abs(y - py) < 0.83:
        continue
    z = shelf(x, y) - 0.137
    scale = rr(0.087, 0.34)
    outer = rng.randrange(7)
    for i in range(38):
        h = scale * rr(0.68, 1.57)
        k = len(vv)
        a = rr(0, tau)
        sx, sy = cos(a) * h, sin(a) * h
        u, v = x + 0.22 * sx, y + 0.22 * sy
        dx, dy = (0.38 * h + sx * rr(0.31, 0.66)), sy * 0.62
        w = rr(0.0024, 0.0077)
        twist = rr(-0.68, 0.68)
        hook = rr(0.084, 0.42)
        for j in range(6):
            t = j / 5
            bend = t * t
            width_now = w * (1.0 - t**2.4)
            u_tip = u + dx * bend + h * twist * sin(t * pi) * 0.18
            v_tip = v + dy * t
            z_tip = z - 0.047 + h * (1.27 * t - hook * t**3)
            for side in (-1, 1):
                vv.append(
                    (
                        u_tip + side * width_now,
                        v_tip + side * width_now * (twist + t),
                        z_tip - side * width_now * bend,
                    )
                )
            if j:
                m = k + j * 2
                ff.append((m - 2, m - 1, m + 1, m))
                ids.append(outer if j < 5 else (i % 8 if i % 2 else 7))
        # Narrow golden seed heads, catching the low light.
        if i % 11 == 2 and h > 0.24:
            length = 0.057
            a = len(vv)
            vv.extend(
                [
                    (u_tip - w, v_tip, z_tip),
                    (u_tip + w, v_tip, z_tip),
                    (u_tip + w + dx * 0.17, v_tip + 0.15 * dy, z_tip + length),
                    (u_tip + dx * 0.17, v_tip + 0.15 * dy, z_tip + length),
                ]
            )
            ff.append((a, a + 1, a + 2, a + 3))
            ids.append(7)
grass = mesh("Sedge", vv, ff, sedges[0], (0, 0, 0))
for m in sedges[1:]:
    grass.data.materials.append(m)
grass.data.polygons.foreach_set("material_index", ids)
del vv, ff, ids


# Radial spruce whorls. Heavy branches droop, flatten and kick back up at the
# tips. Three ranks of finer shoots and fans of needles fill the living branch.
bark = worn("Spruce bark", "101012", "362a20", "725130", 4, 0.053)
needles = [
    matte("Spruce", a, 0.86)
    for a in ("0c2523", "15342e", "122e32", "234032", "335139", "405c34")
]
for material in needles:
    # Transmitted light through the thin needles catches new growth.
    leaf = material.node_tree.nodes["Principled BSDF"]
    through = node(material, "BsdfTranslucent")
    through.inputs[0].default_value = leaf.inputs["Base Color"].default_value
    film = node(material, "MixShader")
    film.inputs[0].default_value = 0.34
    link(material, leaf.outputs[0], film.inputs[1])
    link(material, through.outputs[0], film.inputs[2])
    veil = node(material, "MixShader")
    haze = node(material, "Emission")
    vary(haze.inputs[0], rgba("729b91"), rgba("244374"))
    depth = calc(material, "MULTIPLY", dist(material), 0.00061)
    link(material, depth, veil.inputs[0])
    link(material, film.outputs[0], veil.inputs[1])
    link(material, haze.outputs[0], veil.inputs[2])
    link(
        material, veil.outputs[0], material.node_tree.nodes["Material Output"].inputs[0]
    )
    material.cycles.emission_sampling = "NONE"


def fir(u, y, bottom, top, min_spread=0):
    x, y, z = world(u, y, (0.51 - bottom) * 0.36 * y)
    h = 0.36 * y * (bottom - top)
    levels = rng.randrange(24, 32)
    spread = max(rr(0.164, 0.225), min_spread)
    trunk = Vector((x, y, z))
    vertical = Vector((0, 0, 1))
    kink = Vector((rr(-0.076, 0.059), rr(-0.032, 0.032), 0))
    vv, ff, indices = [], [], []

    def tube(a, b, width):
        axis = (b - a).normalized()
        sideways = axis.orthogonal().normalized() * width
        uplift = axis.cross(sideways)
        k = len(vv)
        for at, r in ((a, 1.0), (b, 0.73)):
            vv.extend([at + r * dv for dv in (sideways, uplift, -sideways, -uplift)])
        ff.extend(
            (k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)
        )
        indices.extend([len(needles)] * 4)  # The bark slot follows all needle colours.

    def spray(p, axis, radius, colour):
        # Faceted sprays taper at their outermost buds.
        k = len(vv)
        up = axis.normalized()
        left = axis.orthogonal().normalized() * radius
        side = up.cross(left)
        mid = p + axis * 0.42
        vv.extend((p, mid + left, mid + side, mid - left, mid - side, p + axis))
        for j in range(4):
            i = k + 1 + j
            right = k + 1 + (j + 1) % 4
            ff.extend(((k, right, i), (k + 5, i, right)))
            indices.extend((colour, min(5, colour + (j % 2))))

    def stem(t):
        return trunk + vertical * (t * h) + kink * (t * (1.12 - t) * h)

    for j in range(17):
        v = j / 17
        tube(stem(v), stem((j + 1) / 17), h * (0.0102 * (1 - v) ** 0.83 + 0.00073))
    # Shorter shoots along the leader break up the regular whorls.
    for _ in range(81):
        t = rr(0.48, 1.0)
        start = stem(t)
        a = rr(0, tau)
        size = (1.13 - t) * h * rr(0.019, 0.078)
        direction = Vector((cos(a), sin(a), rr(-0.63, 1.14)))
        spray(start, direction * size, size * 0.23, 2)
    for j in range(levels):
        t = 1.0 - (1.0 - (j + rr(0.12, 0.96)) / levels) ** 1.11
        v = 0.071 + t * 0.919
        spokes = rng.randrange(4, 8)
        lobe = (0.016 + 0.984 * (1 - t) ** 0.71) * spread
        for spoke in range(spokes):
            start = stem(v + rr(-0.043, 0.043) * (1.0 - 0.57 * t))
            angle = j * 2.4 + (spoke + rr(-0.35, 0.35)) * tau / spokes
            direction = Vector((cos(angle), sin(angle), 0))
            side = Vector((-sin(angle), cos(angle), 0))
            length = h * lobe * rr(0.47, 1.28)
            slope = rr(-0.88, -0.023) + 0.83 * t**3
            bend = rr(-0.26, 0.26)
            old = rng.random() < (1 - t) ** 4 * 0.25
            colour = rng.randrange(0, 4)
            last = start
            sites = max(5, int(5 + 26 * length / h))
            for s in range(1, sites + 1):
                d = s / sites
                offset = sin(pi * d)
                branch = start + length * (
                    d * direction
                    + side * bend * offset
                    + vertical * (d * slope - 0.107 * offset + rr(-0.027, 0.027))
                )
                tube(last, branch, h * (0.0022 - 0.0016 * d))
                last = branch
                if old and s < sites - 1:
                    continue
                # Tips point skyward, the pendant sprays below retain older foliage.
                tw = (
                    rr(0.67, 1.22)
                    * h
                    * (0.0078 + 0.213 * length / h)
                    * (1.17 - d * 0.58)
                )
                for k in (-1, 0, 1):
                    lean = rr(-0.26, 0.65) + 0.62 * t**2
                    if k and t < 0.85:
                        lean -= rr(0.47, 1.27) * (1 - d * 0.39)
                    shoot = (
                        direction * rr(0.61, 1.03)
                        + side * k * rr(0.47, 1.26)
                        + vertical * lean
                    ) * tw
                    tip = branch + shoot
                    spray(branch, shoot, tw * 0.17, colour)
                    along = shoot.normalized()
                    normal = along.cross(vertical)
                    for a in (-1, 1):
                        begin = branch + shoot * rr(0.18, 0.66)
                        needle = tw * (
                            along * rr(0.41, 0.79)
                            + normal * a * rr(0.24, 0.57)
                            + vertical * rr(-0.3, 0.46)
                        )
                        spray(
                            begin,
                            needle,
                            tw * rr(0.052, 0.139),
                            min(4, colour + (s == sites)),
                        )
                    if k:
                        tail = tw * (
                            along * 0.38 - vertical * rr(0.59, 1.46) * (1 - 0.63 * t)
                        )
                        spray(branch + shoot * 0.62, tail, tw * 0.119, colour)
                    if d > 0.65:
                        spray(
                            tip,
                            tw * (along * 0.42 + vertical * rr(0.14, 0.47)),
                            tw * 0.083,
                            colour + 1,
                        )
    spray(stem(0.942), vertical * h * 0.072, 0.0032 * h, 3)
    # Short, asymmetrical buds taper the leader.
    for i in range(8):
        a = i * 2.39
        length = (9 - i) * h * 0.0019
        spray(
            stem(0.983 + i * 0.003),
            Vector((cos(a), sin(a), 0.88)) * length,
            0.0014 * h,
            3,
        )
    tree = mesh("Mountain spruce", vv, ff, needles[0], (0, 0, 0))
    for m in needles[1:] + [bark]:
        tree.data.materials.append(m)
    tree.data.polygons.foreach_set("material_index", indices)


# Keep the treeline stable when changing the sedges.
rng.seed(3356)
for specs in [
    (0.988, 46, 0.87, 0.303, 0.225),
    (0.953, 50, 0.914, 0.478),
    (0.909, 58, 0.912, 0.501),
    (0.891, 62, 0.92, 0.692),
    (0.921, 34, 0.86, 0.639),
    (0.975, 38, 0.808, 0.514),
    (0.716, 75, 1.13, 0.864),
    (0.693, 81, 1.1, 0.898),
    (0.665, 103, 1.14, 0.932),
    (0.842, 92, 1.12, 0.715),
    (0.864, 87, 1.04, 0.626),
]:
    fir(*specs)


# The traveler's body and clothing in local coordinates. Positive Y is forward.
coat = worn("Saffron shell", "dd7104", "ffb20a", "ffcf17", 9, 0.0036, rough=0.48)
trim = matte("Storm flap", "cf6804", 0.57)
seam = matte("Stitching", "856130")
trousers = worn("Canvas", "1b2930", "29363c", "35444a", 9, 0.004)
boots = worn("Boot leather", "27160e", "39241b", "795139", 26, 0.003, rough=0.54)
rubber = matte("Boot sole", "1a1814")
cuff = matte("Woolen cuffs", "484438")
bag = worn("Waxed canvas", "5c3718", "854a22", "a5652c", 13, 0.005)
leather = worn("Straps", "241509", "3b2310", "5e3515", 29, 0.003, rough=0.54)
webbing = matte("Webbing", "221e15")
brass = matte("Brass", "bc8b32", 0.26, 0.61)
portrait = 0.38


def loc(x, y, z):
    return Vector(
        (
            px + x * cos(portrait) - y * sin(portrait),
            py + y * cos(portrait) + x * sin(portrait),
            pz + z,
        )
    )


def seamline(a, b, r, m):
    return rod(loc(*a), loc(*b), r, m, 9)


def cloth(profiles, m, crease=0.0, n=32, wind=0.0):
    verts, faces = [], []
    for j, (x, y, z, w, d) in enumerate(profiles):
        for i in range(n):
            a = i * tau / n
            swelling = 1 + crease * (
                sin(7 * a + z * 1.89)
                + 0.61 * sin(11 * a - z * 4.15)
                + 0.31 * fbm(z * 33, a, 2)
            )
            edge = wind * max(0, 0.941 - z) ** 2
            xt = x + w * cos(a) * swelling + edge
            yt = y + d * sin(a) * swelling - edge * 0.26
            base = z + swelling * 0.0035 + edge * (0.7 * cos(a) + 0.38 * sin(3 * a))
            verts.append(loc(xt, yt, base))
            if j:
                k = j * n
                next_idx = (i + 1) % n
                faces.append((k + i - n, k + next_idx - n, k + next_idx, k + i))
    faces.extend(
        [tuple(range(n - 1, -1, -1)), tuple(range(len(verts) - n, len(verts)))]
    )
    return mesh("Tailoring", verts, faces, m, (0, 0, 0), 0, True)


for side in (-1, 1):
    x = 0.164 * side
    v = 0.051 if side == -1 else -0.073
    a = portrait - 0.147 * side
    # Walking boot with a lug sole, welt and a padded, tapered heel.
    for n in range(7):
        box(
            loc(x, v - 0.084 + n * 0.044, 0.008),
            (0.125, 0.029, 0.018),
            rubber,
            0.003,
            a,
        )
    box(loc(x, v + 0.049, 0.032), (0.137, 0.296, 0.038), rubber, 0.018, a)
    box(loc(x, v + 0.049, 0.052), (0.137, 0.29, 0.009), boots, 0.005, a)
    cloth(
        [
            (x, v + 0.052, 0.054, 0.085, 0.146),
            (x, v + 0.053, 0.079, 0.078, 0.148),
            (x, v + 0.054, 0.093, 0.076, 0.142),
            (x, v + 0.022, 0.116, 0.071, 0.114),
            (x, v + 0.006, 0.134, 0.069, 0.094),
            (x, v + 0.001, 0.163, 0.072, 0.085),
        ],
        boots,
        0.032,
    )
    for k in range(4):
        stride = 0.056 - k * 0.003
        for i in (-1, 1):
            orb(
                loc(x + i * stride, v + 0.085 - 0.008 * k, 0.106 + k * 0.021),
                (0.006,) * 3,
                brass,
                8,
            )
        seamline(
            (x - stride, v + 0.082 - 0.005 * k, 0.112 + k * 0.021),
            (x + stride, v + 0.077 - 0.005 * k, 0.123 + k * 0.021),
            0.004,
            leather,
        )
    cloth(
        [
            (x, v, 0.147, 0.076, 0.089),
            (x, v, 0.207, 0.077, 0.089),
            (x, v, 0.223, 0.056, 0.067),
        ],
        boots,
    )
    cloth(
        [
            (x, v, 0.188, 0.067, 0.079),
            (x, v, 0.231, 0.069, 0.078),
            (x, v, 0.249, 0.078, 0.083),
            (x, v, 0.29, 0.071, 0.075),
        ],
        cuff,
    )
    cloth(
        [
            (x, v, 0.256, 0.077, 0.087),
            (x, v, 0.294, 0.084, 0.093),
            (x - 0.004 * side, v - 0.007, 0.325, 0.078, 0.084),
            (x - 0.009 * side, v - 0.011, 0.39, 0.084, 0.085),
            (x - 0.018 * side, v + 0.013, 0.469, 0.085, 0.084),
            (x - 0.02 * side, v + 0.017, 0.513, 0.083, 0.091),
            (x - 0.018 * side, v + 0.028, 0.536, 0.079, 0.095),
            (x - 0.021 * side, v + 0.017, 0.56, 0.086, 0.089),
            (0.128 * side, v * 0.74, 0.613, 0.092, 0.094),
            (0.109 * side, v * 0.42, 0.74, 0.107, 0.115),
            (0.096 * side, 0.0, 0.86, 0.113, 0.12),
            (0.091 * side, 0.0, 0.99, 0.096, 0.112),
        ],
        trousers,
        0.061,
    )

# A lightweight wind-lifted shell over the hips and shoulders.
cloth(
    [
        (0, -0.015, 0.688, 0.27, 0.217),
        (0, -0.015, 0.708, 0.268, 0.211),
        (0, -0.022, 0.77, 0.261, 0.193),
        (0, -0.005, 0.88, 0.217, 0.164),
        (0, 0.01, 0.995, 0.201, 0.154),
        (0, 0.011, 1.01, 0.196, 0.159),
        (0, 0.014, 1.038, 0.205, 0.172),
        (0, 0.018, 1.11, 0.188, 0.143),
        (0, 0.023, 1.24, 0.204, 0.139),
        (0, 0.017, 1.38, 0.229, 0.146),
        (0, 0.012, 1.424, 0.216, 0.131),
        (0, 0.0, 1.496, 0.141, 0.136),
        (0, 0, 1.51, 0.119, 0.118),
    ],
    coat,
    0.055,
    40,
    1.32,
)
cloth(
    [(0, -0.011, 0.681, 0.271, 0.22), (0, -0.013, 0.696, 0.274, 0.217)],
    trim,
    0.037,
    40,
    1.33,
)
for s in (-1, 1):
    shift = 0.15 if s > 0 else -0.021
    cloth(
        [
            (0.285 * s, 0.08 + shift, 0.868, 0.054, 0.055),
            (0.286 * s, 0.08 + shift, 0.903, 0.061, 0.067),
            (0.288 * s, 0.043 + shift, 0.963, 0.077, 0.072),
            (0.293 * s, 0.017 + shift * 0.74, 1.034, 0.078, 0.076),
            (0.299 * s, -0.013 + shift * 0.46, 1.09, 0.074, 0.078),
            (0.292 * s, -0.032, 1.124, 0.063, 0.074),
            (0.284 * s, -0.021, 1.148, 0.074, 0.079),
            (0.273 * s, -0.008, 1.219, 0.081, 0.082),
            (0.239 * s, 0.007, 1.319, 0.083, 0.091),
            (0.204 * s, 0.00, 1.398, 0.094, 0.113),
            (0.19 * s, 0.0, 1.445, 0.08, 0.103),
            (0.185 * s, 0.0, 1.468, 0.047, 0.054),
        ],
        coat,
        0.057,
    )
    cloth(
        [
            (0.285 * s, 0.08 + shift, 0.852, 0.051, 0.052),
            (0.285 * s, 0.08 + shift, 0.88, 0.055, 0.056),
        ],
        trim,
    )
    orb(loc(0.284 * s, 0.093 + shift, 0.812), (0.043, 0.061, 0.068), rubber)
    orb(loc(0.266 * s, 0.147 + shift, 0.821), (0.018, 0.042, 0.034), boots)
    cloth(
        [
            (0.179 * s, -0.083, 1.01, 0.033, 0.041),
            (0.197 * s, -0.071, 1.26, 0.033, 0.045),
            (0.165 * s, -0.06, 1.425, 0.029, 0.05),
            (0.154 * s, 0.008, 1.466, 0.037, 0.057),
            (0.166 * s, 0.076, 1.412, 0.026, 0.047),
        ],
        leather,
    )

# Raised hood with a separate rim, folds and rain peak.
orb(loc(0, 0.054, 1.615), (0.113, 0.129, 0.134), webbing)
cloth(
    [
        (0, 0.014, 1.39, 0.15, 0.114),
        (0, 0.021, 1.437, 0.17, 0.162),
        (0, 0.02, 1.483, 0.164, 0.15),
        (0, 0.028, 1.511, 0.161, 0.155),
        (0, 0.017, 1.54, 0.141, 0.151),
        (0, -0.009, 1.561, 0.143, 0.148),
        (0, 0.004, 1.581, 0.134, 0.148),
        (0, 0.0, 1.652, 0.14, 0.157),
        (0, 0.009, 1.707, 0.128, 0.143),
        (0, 0.021, 1.747, 0.102, 0.124),
        (0, 0.021, 1.78, 0.069, 0.074),
        (0, 0.02, 1.794, 0.024, 0.034),
    ],
    coat,
    0.014,
)
# Storm peak and a taped centre seam running from the brow to the collar.
orb(loc(0.0, 0.144, 1.694), (0.099, 0.045, 0.012), trim)


def stitching(path, radius, surface):
    for a, b in zip(path, path[1:]):
        seamline(a, b, radius, surface)


stitching(
    [
        (0, 0.131, 1.71),
        (0, 0.077, 1.78),
        (0, 0, 1.796),
        (0, -0.061, 1.779),
        (0, -0.109, 1.749),
        (0, -0.138, 1.707),
        (0, -0.157, 1.652),
        (0, -0.147, 1.604),
        (0, -0.155, 1.56),
        (0, -0.139, 1.537),
    ],
    0.0031,
    trim,
)
cloth([(0, -0.006, 1.452, 0.179, 0.163), (0, -0.006, 1.47, 0.168, 0.165)], trim, 0.032)


# Two-tone day pack with visible yoke, roll-top, straps, brass buckles and an ice axe.
def pack(part, size, m, r=0.018):
    return box(loc(*part), size, m, r, portrait)


pack((0, -0.174, 1.192), (0.353, 0.205, 0.47), leather, 0.066)
pack((0, -0.215, 1.197), (0.328, 0.225, 0.431), bag, 0.064)
pack((0, -0.24, 1.017), (0.331, 0.208, 0.116), leather, 0.042)
pack((0, -0.256, 1.135), (0.296, 0.204, 0.166), bag, 0.037)
pack((0, -0.233, 1.357), (0.369, 0.236, 0.138), leather, 0.045)
pack((0, -0.295, 1.337), (0.351, 0.138, 0.129), bag, 0.033)
for s in (-1, 1):
    pack((s * 0.108, -0.364, 1.242), (0.029, 0.022, 0.255), leather, 0.006)
    pack((s * 0.108, -0.375, 1.238), (0.042, 0.011, 0.038), brass, 0.004)
    pack((s * 0.108, -0.382, 1.238), (0.023, 0.01, 0.018), leather, 0.002)
    pack((s * 0.176, -0.203, 1.112), (0.05, 0.099, 0.181), bag, 0.023)
    seamline((s * 0.155, -0.3, 1.081), (s * 0.165, -0.171, 1.069), 0.009, webbing)
# Reinforced edges, lash points and the dulled steel head of the axe.
steel = matte("Aged steel", "879293", 0.38, 0.67)
for side in (-1, 1):
    x = side * 0.149
    stitching(
        [
            (x, -0.353, 1.095),
            (x, -0.358, 1.173),
            (x * 0.86, -0.358, 1.213),
            (x * 0.11, -0.359, 1.213),
        ],
        0.003,
        leather,
    )
    pack((0.109 * side, -0.369, 1.167), (0.039, 0.013, 0.019), leather, 0.005)
    seamline(
        (side * 0.156, -0.313, 1.294), (side * 0.179, -0.204, 1.337), 0.009, webbing
    )
stitching(
    [
        (0.022, -0.312, 1.447),
        (0.088, -0.283, 1.481),
        (0.162, -0.266, 1.485),
        (0.217, -0.248, 1.463),
    ],
    0.013,
    steel,
)
pack((0.153, -0.275, 1.458), (0.041, 0.047, 0.047), webbing, 0.01)
seamline((0.153, -0.275, 1.479), (0.184, -0.225, 0.909), 0.011, webbing)

# A storm lantern hangs below one glove. Its localized spill catches the coat edge.
globe, lantern_color, lantern_strength = glow("Lantern")
vary(lantern_color, rgba("fdb756"), rgba("ffc45a"))
vary(lantern_strength, 0.78, 7.84)
for s in (-1, 1):
    seamline((-0.284, 0.07, 0.786), (-0.309, 0.073 + s * 0.062, 0.702), 0.006, rubber)
lantern = loc(-0.309, 0.073, 0.621)
rings(
    lantern,
    [(-0.092, 0.062), (-0.085, 0.068), (-0.066, 0.065), (-0.058, 0.045)],
    rubber,
    24,
    0.003,
)
rings(
    lantern,
    [(0.055, 0.047), (0.063, 0.073), (0.083, 0.044), (0.091, 0.043), (0.094, 0.03)],
    rubber,
    24,
    0.003,
)
rings(
    lantern,
    [(-0.066, 0.031), (-0.043, 0.051), (0.017, 0.046), (0.062, 0.038)],
    globe,
    24,
    0.003,
)
for z in (0.554, 0.686):
    cyl(loc(-0.309, 0.073, z), 0.069, 0.008, brass, 32, 0.002)
for s in (-1, 1):
    stitching(
        [
            (-0.309 + s * 0.043, 0.073, 0.552),
            (-0.309 + s * 0.064, 0.073, 0.593),
            (-0.309 + s * 0.061, 0.073, 0.684),
            (-0.309 + s * 0.044, 0.073, 0.702),
        ],
        0.005,
        leather,
    )
flame = light("POINT", loc(-0.348, 0.034, 0.634), 0.094)
flame.color = rgb("ff9812")
lantern_fill = light("POINT", loc(-0.474, -0.69, 1.86), 0.65)
lantern_fill.color = rgb("ffbc61")
bpy.context.view_layer.update()
for spot in (anchor, loc(-0.309, 0.073, 0.621), loc(0, 0, 1.795)):
    u, v, _ = world_to_camera_view(scene, camera, Vector(spot))
    print("Explorer", u, 1 - v, flush=True)

# Lighting and sky
worldlight = bpy.data.worlds.new("Ambient")
scene.world = worldlight
worldlight.use_nodes = True
bg = worldlight.node_tree.nodes["Background"]
vary(bg.inputs["Color"], rgba("b5d6ff"), rgba("779cfe"))
vary(bg.inputs["Strength"], 0.53, 0.211)
sun = light("SUN", (-3.1, 1.18, 1.04), 0.026)
fill = light("SUN", (-1.17, -3, 1.82), 0.21)
edge = light("SUN", (1.6, 2, 0.83), 0.072)
vary(sun, rgb("ffab51"), rgb("8bbaff"))
vary(fill, rgb("ffe1b9"), rgb("789cf4"))
vary(edge, rgb("ffe1b9"), rgb("84c4ff"))


def render(night):
    for entry, d, n in states:
        val = n if night else d
        if hasattr(entry, "default_value"):
            entry.default_value = val
        else:
            entry.color = val
    flame.energy = 3.46 if night else 0
    lantern_fill.energy = 17.22 if night else 0
    sun.energy = 1.57 if night else 11.91
    fill.energy = 0.131 if night else 0.36
    edge.energy = 0.56 if night else 0.83
    path = ("night" if night else "day") + "-summit.png"
    scene.render.filepath = os.path.join(out, path)
    bpy.ops.render.render(write_still=True)


if mode in ("day", "both"):
    render(False)
if mode in ("night", "both"):
    render(True)
