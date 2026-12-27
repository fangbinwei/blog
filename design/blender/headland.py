"""Western Reach. Full-scale Atlantic light station, in meters, rendered with Blender 5.3 Cycles.

From the project root, with Blender 5.3 and cwebp installed, run
blender -b --factory-startup --python design/blender/headland.py -- /tmp 2700 72 both
for phase in day night; do
    file=content/public/$phase-headland.webp
    cwebp -quiet -q 90 -m 6 -sharp_yuv /tmp/$phase-headland.png -o "$file"
    cwebp -quiet -crop 900 0 1800 900 -resize 480 240 -q 78 "$file" -o content/public/scenes/$phase-headland.webp
done
"""

import bpy
from math import cos, exp, hypot, pi, sin, tau
from mathutils import Vector, noise
from mathutils.kdtree import KDTree
from bpy_extras.object_utils import world_to_camera_view
from random import Random
import os
import sys

out, width, samples, mode = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(samples)
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = int(width), int(width) // 3
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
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
cam.lens = 36 * 234 / 210
cam.shift_y = 0.03
cam.clip_end = 40000
camera = obj("Camera", cam, (0, -234, 19))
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
scene.render.filter_size = 1.37
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.013
scene.cycles.adaptive_min_samples = 16
scene.cycles.sample_clamp_indirect = 8
scene.cycles.use_animated_seed = False
scene.cycles.seed = 43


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


lime = worn("Whitewash", "d6cfb9", "fffbed", "fffdf5", 0.72, 0.021, (1.61, 1.61, 0.68))
stone = worn("Limestone", "5a584d", "ab9f85", "ccbca1", 1.4, 0.058)
slate = worn(
    "Slate tiles", "1b2328", "31414a", "6b797e", 1.15, 0.032, (1, 1, 3.1), 0.53
)
iron = matte("Marine iron", "192124", 0.29, 0.49)
verdigris = worn("Bronze cupola", "152125", "364947", "617576", 1.45, 0.027, rough=0.39)
door = matte("Carriage red", "921c16", 0.42)
recess = matte("Recessed timber", "620e09", 0.65)
wood = worn("Timber", "292119", "54402c", "a58160", 1, 0.063)
bronze = matte("Bronze", "997314", 0.29, 0.75)
glass = matte("Glass", "172432", 0.125, 0.44)
fresnel = matte("Prisms", "688892", 0.095, 0.51)
pane = matte("Lantern panes", "46616a", 0.12)
surf(pane)["Transmission Weight"].default_value = 0.76
surf(pane)["IOR"].default_value = 1.14
surf(pane)["Alpha"].default_value = 0.18
tiles = [
    matte("Blue slate", c, 0.41)
    for c in ("22303c", "303d47", "3e4e57", "293840", "47545d")
]
lightbulbs = []
# The gallery stair and kitchen give off different amounts of light.
# Leave two windows unlit so the tower and outbuildings have quiet rooms.
windows = [glass]
for name in ("Gallery stair", "Hall", "Kitchen", "Study", "Porch"):
    window = glass.copy()
    window.name = name
    windows.append(window)


def entrance(x, y, z, a, width, porch=False):
    def at(u, v, height):
        return (x + u * cos(a) + v * sin(a), y + u * sin(a) - v * cos(a), z + height)

    for side in (-1, 1):
        box(
            at(side * (0.5 * width + 0.044), 0, 1.47),
            (0.16, 0.20, 2.97),
            iron,
            0.014,
            a,
        )
        for h, depth in ((0.70, 0.92), (1.82, 0.94)):
            box(
                at(side * 0.216 * width, 0.026, h),
                (0.307 * width, 0.042, depth),
                recess,
                0.015,
                a,
            )
    box(at(0, 0.04, 2.64), (width * 0.77, 0.069, 0.32), windows[5], 0.015, a)
    for u in (-0.21, 0.21):
        box(at(width * u, 0.08, 2.64), (0.066, 0.07, 0.36), iron, 0.01, a)
    box(at(0, 0.17, 0.035), (width + 0.38, 0.75, 0.17), stone, 0.02, a)
    box(at(-0.32 * width, 0.068, 1.23), (0.13, 0.15, 0.17), bronze, 0.03, a)
    if porch:
        box(at(0, 0.08, 3.07), (width + 0.60, 0.77, 0.13), lime, 0.02, a)
        box(at(0, 0.11, 3.18), (width + 0.71, 0.90, 0.09), slate, 0.02, a)
        for side in (-1, 1):
            box(at(side * 0.62 * width, 0.33, 1.53), (0.19, 0.15, 3.07), lime, 0.014, a)
            box(
                at(side * 0.62 * width, 0.33, 0.29), (0.26, 0.21, 0.59), stone, 0.017, a
            )
        box(at(0, 0.19, 3.57), (0.31, 0.26, 0.40), windows[5], 0.022, a)
        for h in (3.35, 3.81):
            box(at(0, 0.19, h), (0.34, 0.34, 0.09), iron, 0.014, a)


def sash(x, y, z, a, w=1, h=1.8, mould=True, room=0):
    def b(u, v, z0, sz, m):
        box(
            (x + u * cos(a) + v * sin(a), y + u * sin(a) - v * cos(a), z + z0),
            sz,
            m,
            0.012,
            a,
        )

    if mould:
        b(0, 0.0, 0, (w + 0.37, 0.25, h + 0.35), stone)
        b(0, 0.15, 0.5 * h + 0.11, (w + 0.55, 0.30, 0.18), lime)
        b(0, 0.15, -0.5 * h - 0.11, (w + 0.45, 0.39, 0.18), lime)
    b(0, 0.105, 0, (w + 0.12, 0.14, h + 0.12), iron)
    b(0, 0.185, 0, (w, 0.04, h), windows[room])
    if not mould:
        b(0, 0.17, -0.5 * h - 0.06, (w + 0.26, 0.38, 0.12), stone)
        b(0, 0.11, 0.5 * h + 0.10, (w + 0.26, 0.31, 0.11), lime)

    for u in (-0.5, 0, 0.5):
        b(u * w, 0.221, 0, (0.049, 0.055, h), lime)
    for i in range(5):
        b(0, 0.22, (i / 4 - 0.5) * h, (w, 0.05, 0.049), lime)


def station(x, y, z):
    # Masonry plinth, tapered tower, stone corbels, gallery and lens.
    def turn(levels, m, edge=0.025, n=80):
        return rings((x, y, z), levels, m, n, edge)

    def band(b, t, r, m):
        turn([(b, r), (t, r)], m)

    turn([(-1.2, 4.67), (0.60, 4.67), (0.78, 4.25), (1.67, 4.19), (1.82, 3.89)], stone)
    turn([(1.79, 3.95), (10.5, 3.27), (19.83, 2.61), (20.48, 2.61)], lime)
    for k in range(4):
        band(0.24 + k * 0.396, 0.28 + k * 0.396, 4.26 if k > 1 else 4.7, stone)
    for a in (-0.24, 1.25):
        for h, room in ((5.6, 2), (10.72, 0), (15.84, 1)):
            r = 4.027 - 0.073 * h
            sash(x + r * sin(a), y - r * cos(a), z + h, a, 0.83, 1.71, room=room)
    a = -0.24
    box(
        (x + 3.95 * sin(a), y - 3.95 * cos(a), z + 1.6),
        (1.98, 0.84, 3.5),
        stone,
        0.032,
        a,
    )
    box(
        (x + 4.39 * sin(a), y - 4.39 * cos(a), z + 1.42),
        (1.46, 0.14, 2.81),
        door,
        0.018,
        a,
    )
    box(
        (x + 4.11 * sin(a), y - 4.11 * cos(a), z + 3.28),
        (2.52, 1.31, 0.25),
        lime,
        0.032,
        a,
    )
    entrance(x + 4.46 * sin(a), y - 4.46 * cos(a), z, a, 1.46)
    for i in range(5):
        box(
            (
                x + (4.61 + i * 0.33) * sin(a),
                y - (4.61 + i * 0.33) * cos(a),
                z - 0.13 * i,
            ),
            (2.1, 0.42, 0.23),
            stone,
            0.024,
            a,
        )
    band(19.05, 19.32, 2.83, stone)
    for j in range(18):
        a = tau * j / 18
        rod(
            (x + 2.54 * sin(a), y - 2.54 * cos(a), z + 19.31),
            (x + 3.31 * sin(a), y - 3.31 * cos(a), z + 20.65),
            0.148,
            iron,
        )
    turn([(20.32, 2.77), (20.65, 3.61), (20.94, 3.61), (21.11, 3.45)], iron)
    band(21.11, 22.23, 2.25, iron)
    for j in range(32):
        a = tau * j / 32

        def p(a, h, r):
            return x + r * sin(a), y - r * cos(a), z + h

        rod(p(a, 21.02, 3.42), p(a, 22.45, 3.42), 0.045, iron)
        for h in (21.29, 21.83, 22.45):
            rod(
                p(a, h, 3.42),
                p(a + tau / 32, h, 3.42),
                0.054 if h > 22 else 0.026,
                iron,
            )
        if not j % 2:
            rod(p(a, 22.13, 2.16), p(a, 25, 2.16), 0.079, iron)
            rod(p(a, 22.18, 2.16), p(a + tau / 16, 24.96, 2.16), 0.027, iron)
    band(22.06, 22.25, 2.38, iron)
    turn([(22.20, 2.15), (24.98, 2.15)], pane, 0, 16)
    for i in range(16):
        h = 22.3 + 0.16 * i
        r = 1.36 - 0.28 * abs(i / 7.5 - 1) ** 2
        turn([(h, r - 0.10), (h + 0.065, r), (h + 0.145, r - 0.12)], fresnel, 0.01, 48)
    band(23.51, 23.60, 2.22, iron)
    band(24.94, 25.38, 2.48, iron)
    turn(
        [
            (25.35, 2.69),
            (25.53, 2.71),
            (25.79, 2.27),
            (26.47, 1.72),
            (26.99, 0.82),
            (27.06, 0.24),
        ],
        verdigris,
    )
    for j in range(16):
        a = j * tau / 16
        rod(p(a, 25.5, 2.63), p(a, 26.55, 1.66), 0.046, iron)
    band(26.96, 27.47, 0.26, iron)
    orb((x, y, z + 27.45), (0.33, 0.33, 0.38), bronze)
    band(27.38, 28.64, 0.052, iron)
    lightbulbs.append((light("POINT", (x - 1.95, y - 2.27, z + 23.5), 1.54), 430))
    lightbulbs.append((light("POINT", (x - 1.46, y - 5.2, z + 2.96), 0.91), 213))


def house(x, y, z, a, L, D, H):
    def p(u, v, h):
        return x + u * cos(a) - v * sin(a), y + v * cos(a) + u * sin(a), z + h

    box(p(0, 0, H * 0.5 - 0.64), (L, D, H + 1.28), lime, 0.035, a)
    box(p(0, 0, -0.18), (L + 0.21, D + 0.19, 0.91), stone, 0.031, a)
    for s in (-1, 1):
        vert = [
            p(s * 0.5 * L, v, h)
            for v, h in [(-D * 0.5, H - 0.08), (D * 0.5, H - 0.08), (0, H + D * 0.4)]
        ]
        mesh("Gable", vert, [(0, 1, 2) if s == 1 else (2, 1, 0)], lime, (0, 0, 0))
        panel = box(
            p(0, D * 0.25 * s, H + D * 0.20),
            (L + 0.53, D * 0.64 + 0.53, 0.22),
            slate,
            0.025,
            a,
        )
        panel.rotation_euler.x = -s * 0.675
        rod(
            p(-L * 0.5 - 0.25, (D * 0.5 + 0.23) * s, H - 0.12),
            p(L * 0.5 + 0.25, (D * 0.5 + 0.23) * s, H - 0.12),
            0.093,
            iron,
        )
        # Staggered slate courses. Build the tiles in one mesh per roof side.
        # A separate seed keeps this extra geometry from moving the terrain.
        weather = Random(round(x * 123))
        verts, faces, ids = [], [], []
        half = 0.5 * L + 0.25
        for row in range(18):
            start = -half - 0.21 * (row % 2)
            while start < half:
                end = min(start + 0.409, half)
                v = (D * 0.5 + 0.32) * row / 18
                w = (D * 0.5 + 0.32) * (row + 1) / 18
                offset = H + 0.4 * D + 0.156 + weather.uniform(0.003, 0.019)
                face = len(verts)
                for u, vv, lift in (
                    (max(start, -half), v, 0),
                    (end - 0.008, v, 0),
                    (end - 0.008, w, 0.024),
                    (max(start, -half), w, 0.024),
                ):
                    verts.append(p(u, s * vv, offset - 0.8 * vv + lift))
                faces.append(tuple(range(face, face + 4))[::s])
                ids.append(weather.randrange(len(tiles)))
                start += 0.409
        roof = mesh("Fitted slate", verts, faces, tiles[0], (0, 0, 0))
        for m in tiles[1:]:
            roof.data.materials.append(m)
        roof.data.polygons.foreach_set("material_index", ids)
        for i in range(1, 18):
            v = (D * 0.5 + 0.31) * i / 18
            rod(
                p(-L * 0.5 - 0.12, v * s, H + 0.4 * D + 0.147 - 0.80 * v),
                p(L * 0.5 + 0.12, v * s, H + 0.4 * D + 0.147 - 0.80 * v),
                0.014,
                slate,
                6,
            )
        if L > 8:
            box(
                p(s * (L * 0.5 - 0.67), 0, H + D * 0.34),
                (0.86, 1, 3.42),
                lime,
                0.028,
                a,
            )
            box(
                p(s * (L * 0.5 - 0.67), 0, H + D * 0.34 + 1.7),
                (1, 1.22, 0.22),
                stone,
                0.028,
                a,
            )
            for b in (-0.27, 0.27):
                cyl(p(s * (L * 0.5 - 0.67), b, H + D * 0.34 + 2), 0.162, 0.51, door, 16)
    rod(
        p(-0.5 * L - 0.26, 0, H + D * 0.4 + 0.07),
        p(0.5 * L + 0.26, 0, H + D * 0.4 + 0.07),
        0.153,
        slate,
    )
    for side in (-1, 1):
        u = side * (L * 0.5 - 0.21)
        v = -0.5 * D
        box(p(u, v - 0.10, H * 0.5), (0.126, 0.125, H), iron, 0.023, a)
        box(p(u, v - 0.17, H - 0.25), (0.218, 0.35, 0.37), iron, 0.036, a)
    rooms = [3, 3, None, 2, 4] if L > 8 else ([4, 2] if x < 75 else [1, 0])
    for i, room in enumerate(rooms):
        u = (i - 2) * L * 0.194 if L > 8 else (i - 0.5) * L * 0.54
        if room is None:
            box(p(u, -D / 2 - 0.12, 1.4), (1.61, 0.27, 2.98), door, 0.02, a)
            entrance(*p(u, -D / 2 - 0.26, 0), a, 1.61, True)
        else:
            sash(*p(u, -D * 0.5, H * 0.54), a, 1.15, H * 0.5, False, room)
            lightbulbs.append(
                (
                    light("POINT", p(u, -D * 0.5 - 0.56, H * 0.54), 0.77),
                    [0, 8, 35, 48, 17][room],
                )
            )
    sash(*p(-L * 0.5, 0, H + 0.68), a - pi / 2, 0.78, 1, False)


station(60.9, 0, 17.55)
house(67.32, -0.07, 17.4, -0.08, 6.2, 4.63, 3.48)
house(76.76, -1.93, 17.55, -0.184, 14.9, 7.4, 4.21)
house(87.91, 0.37, 16.91, 0.06, 6.8, 5.51, 3.08)
lightbulbs.append((light("POINT", (75.96, -7.77, 20.87), 1.24), 290))
lightbulbs.append((light("POINT", (62.92, -7.97, 18.65), 1.15), 143))


# Shoreline profile, shale cliff and curved path are attached to a common terrain.
def n2(x, y):
    return noise.noise((x, y, 2.221))


def rough(x, y, k=4):
    return noise.fractal((x, y, 33.65), 0.81, 2.07, k)


def edge(y):
    return (
        46.7
        - 0.17 * y
        + 0.016 * y * y
        + 2.53 * sin(0.237 * y)
        - 0.267 * max(-y - 28, 0) ** 1.54
        - 0.18 * max(-y - 54, 0)
        + 3.34 * n2(5.8, y * 0.194)
    )


def path(y):
    return 64.3 - 0.16 * y + 3.2 * sin(y * 0.22) - 0.54 * max(-y - 46, 0)


def ground(x, y):
    dx = x - edge(y)
    rem = 17.5 - 0.13 * max(0, -y - 7) - 0.18 * max(0, -y - 51) - 0.047 * max(0, y - 6)
    q = min(1, hypot(max(0, 56 - x), max(0, abs(y) - 5)) / 5)
    d = abs(x - path(y))
    w = min(1, max(0, (dx - 3) / 9))
    rem += (
        q
        * (
            rough(x * 0.084, y * 0.063) * 2.1
            + 0.32 * rough(x * 0.43, y * 0.35)
            + 0.07 * rough(x * 1.33, y * 1.23)
        )
        * (1 - 0.46 * min(1, max(0, 1.4 - d)))
    )
    return rem - 1.18 * (1 - w) - max(0, -dx) * 2.75


def grid(name, width, height, point, material, smooth=False):
    verts = [
        point(i / width, j / height)
        for j in range(height + 1)
        for i in range(width + 1)
    ]
    f = [
        (a, a + 1, a + width + 2, a + width + 1)
        for j in range(height)
        for a in range(j * (width + 1), j * (width + 1) + width)
    ]
    return mesh(name, verts, f, material, (0, 0, 0), 0, smooth)


moss = worn("Bracken", "1c2612", "696024", "bdb64e", 0.65, 0.19, (0.93, 1.47, 0.81))
pathmat = worn("Footpath", "534432", "ad8554", "ffcf91", 1.63, 0.076)
basalt = [
    worn("Granite", c1, c2, c3, 1.08, 0.14, (0.77, 0.81, 2.45), 0.76)
    for c1, c2, c3 in [
        ("0f151b", "394043", "aa9372"),
        ("232528", "544d46", "a6927c"),
        ("19242b", "434747", "796f61"),
        ("151b1c", "373637", "776650"),
    ]
]


# Mineral bands run across the facets of neighbouring rocks, dipping east.
# The tidal line darkens and polishes the granite only at wave height.
for rock in basalt:
    surface = surf(rock)
    substrate = surface["Base Color"].links[0].from_socket
    dip = node(rock, "VectorMath")
    dip.operation = "DOT_PRODUCT"
    dip.inputs[1].default_value = (-0.26, 0.15, 1.0)
    xyz = coord(rock)
    link(rock, xyz, dip.inputs[0])
    p = calc(rock, "ADD", dip.outputs["Value"], texture(rock, xyz, 0.33, 5))
    grain = texture(rock, p, 1.15, 5, 0.68)
    seams = ramp(rock, grain, [(0.31, 0.57), (0.49, 0.95), (0.64, 1.32)])
    height = node(rock, "SeparateXYZ")
    link(rock, xyz, height.inputs[0])
    tidal = calc(rock, "MULTIPLY", 0.32, height.outputs[2])
    wet = ramp(
        rock, calc(rock, "ADD", tidal, texture(rock, xyz, 0.9)), [(0.59, 1), (0.99, 0)]
    )
    streaks = mixed(rock, 1, substrate, seams, "MULTIPLY")
    link(
        rock,
        mixed(rock, wet, streaks, rgba("a4adbe"), "MULTIPLY"),
        surface["Base Color"],
    )
    link(
        rock,
        calc(rock, "SUBTRACT", 0.76, calc(rock, "MULTIPLY", 0.47, wet)),
        surface["Roughness"],
    )


def floorpoint(u, v):
    x, y = 24 + u * 92, v * 134 - 102
    return x, y, ground(x, y)


floor = grid("Cape", 305, 454, floorpoint, moss)
for m in basalt + [pathmat]:
    floor.data.materials.append(m)
for f in floor.data.polygons:
    x, y, z = f.center
    if x - edge(y) < rr(0.08, 1.34):
        f.material_index = rng.randrange(1, 5)
    elif abs(path(y) - x) < rr(0.86, 1.38) and y < -4.6:
        f.material_index = 5

# Coarse chipped wedges with a consistent geological dip. Vertex perturbations and
# truncation of the three faces break up the silhouettes, rather than a smooth skin.
rocks_v, rocks_f, rock_ids = [], [], []


def crag(x, y, z, w, d, h, model=0):
    mat = rng.randrange(len(basalt))
    a = rr(-0.15, 1.34)
    angle = -0.34 + rr(-0.42, 0.28)
    g = rr(-0.29, 0.16)
    count = 8
    first = len(rocks_v)
    layers = (
        [(-0.61, 0.86), (-0.28, 1), (0.24, 0.96), (0.43, 0.81), (0.504, 0.62)]
        if model == 0
        else [(-0.5, 0.73), (0.21, 1), (0.5, 0.65)]
    )
    crinkles = [rr(0.72, 1.24) for k in range(count)]
    for lv, (zz, r) in enumerate(layers):
        for k in range(count):
            t = k * tau / count + pi / 8 + rr(-0.14, 0.14)
            u = cos(t) * crinkles[k] * r * rr(0.41, 0.57) * w
            v = sin(t) * crinkles[k] * r * rr(0.41, 0.57) * d
            ww = h * (zz + rr(-0.057, 0.057)) + g * v
            uu = u * cos(angle) + ww * sin(angle)
            p = x + uu * cos(a) - v * sin(a)
            q = y + uu * sin(a) + v * cos(a)
            b = z + ww * cos(angle) - u * sin(angle)
            if not model:
                b += min(w, h) * 0.213 * rough(p * 0.82, q * 0.85, 2)
            rocks_v.append((p, q, b))
            if lv:
                i = first + lv * count
                j = (k + 1) % count
                rocks_f.extend(
                    [
                        (i + k - count, i + j - count, i + k),
                        (i + j - count, i + j, i + k),
                    ]
                )
                rock_ids.extend((mat, mat if rr(0, 1) > 0.03 else rng.randrange(4)))
    rocks_f.append(tuple(range(len(rocks_v) - count, len(rocks_v))))
    rock_ids.append(mat)


for j in range(94):
    y = -81 + j * 1.12
    ex = edge(y)
    for k in range(5):
        x = ex - 2.4 * k + rr(-0.74, 0.52)
        top = ground(ex + 0.09, y) - 2.9 * k + rr(-1.8, -0.04)
        if k > 2:
            top *= rr(0.63, 1.24)
        h = rr(4.65, 8.93)
        crag(x, y, top - h * 0.43, rr(3.14, 8.76), rr(3.23, 7.18), h)
        crag(x - 1, y - 0.67, top - h * 0.93, rr(3.67, 7.56), rr(3.02, 6.52), h)


# The large blocks need a finer mesh than the loose pebbles. Erode the
# subdivided faces in world space so strata continue across a fracture.
def outcrops(name):
    slab = mesh(name, rocks_v, rocks_f, basalt[0], (0, 0, 0))
    for m in basalt[1:]:
        slab.data.materials.append(m)
    slab.data.polygons.foreach_set("material_index", rock_ids)
    waterline.extend((x, y, 0) for x, y, z in rocks_v if -0.68 < z < 0.71)
    rocks_v.clear()
    rocks_f.clear()
    rock_ids.clear()
    return slab


waterline = []
cliff = outcrops("Fractured shale")
split = cliff.modifiers.new("Weathering grid", "SUBSURF")
split.subdivision_type = "SIMPLE"
split.levels = split.render_levels = 2
wear = cliff.modifiers.new("Softened corners", "SMOOTH")
wear.factor, wear.iterations = 0.61, 2
erosion = bpy.data.textures.new("Salt weathering", type="CLOUDS")
erosion.noise_scale = 0.64
erosion.noise_depth = 3
broken = cliff.modifiers.new("Fracture", "DISPLACE")
broken.texture = erosion
broken.strength = 0.72
broken.texture_coords = "GLOBAL"
for j in range(1070):
    y = rr(-69, 22)
    x = edge(y) - rr(8, 19)
    r = rr(0.25, 2.51)
    crag(x, y, rr(-0.63, 0.13), r * 1.93, r * 1.38, r * 1.15, 1)
for j in range(1660):
    x, y = rr(43, 95), rr(-91, -4)
    if x < edge(y) - 1 or abs(x - path(y)) < 1.3:
        continue
    r = rr(0.14, 1.26)
    crag(x, y, ground(x, y) - 0.17 * r, 1.67 * r, r * 1.2, r, 1)
# Offshore granite skerries, broken from the western edge.
for px, py, height, span in (
    (29.2, 5, 5.51, 3.74),
    (23.5, -7, 2.83, 2.22),
    (16.7, -9, 1.34, 1.52),
    (28, -18, 1.08, 1.51),
    (36.8, -19, 3.52, 2.66),
):
    for j in range(72):
        k = rr(0, 1)
        a = rr(0, tau)
        x = px + k * cos(a) * span * 1.68
        y = py + k * sin(a) * span
        r = rr(0.4, 1.44) * span * 0.65
        top = height * (1 - k) ** 1.9 * rr(0.68, 1.26)
        crag(x, y, top * 0.46 - r * 0.31, r * 1.4, r, max(top, 0.1) + r * 0.83, 1)
outcrops("Skerries")
shore = KDTree(len(waterline))
for i, p in enumerate(waterline):
    shore.insert(p, i)
shore.balance()

# Wind-swept wild grasses.
blades = [
    matte("Marram", c, 0.89)
    for c in (
        "69652d",
        "807533",
        "b6944b",
        "b3984a",
        "cda64f",
        "9d7d3f",
        "dabe75",
        "716936",
    )
]
vv, ff, ids = [], [], []
for i in range(34300):
    x, y = rr(43, 92), rr(-96, 9)
    if x < edge(y) + 0.18 or (abs(x - path(y)) < 1.04 and y < -5):
        continue
    if x > 56 and abs(y) < 5 and x < 86:
        continue
    z = ground(x, y)
    h = rr(0.19, 0.77) * (1 + 0.54 * n2(0.37 * x, 0.38 * y))
    col = max(0, min(7, int(3 + 5 * n2(0.51 * x, 0.41 * y) + rr(-2, 2))))
    for j in range(11):
        k = len(vv)
        u, v = x + rr(-0.18, 0.18), y + rr(-0.16, 0.16)
        tipu, tipv = rr(-0.14, 0.76) * h, rr(-0.5, 0.5) * h
        length = h * rr(0.6, 1.33)
        w = rr(0.013, 0.043)
        vv.extend(
            [
                (u - w, v, z - 0.13),
                (u + w, v, z - 0.13),
                (u + tipu * 0.36 + w * 0.55, v + tipv * 0.41, z + length * 0.57),
                (u + tipu * 0.36 - w * 0.55, v + tipv * 0.41, z + length * 0.57),
                (u + tipu, v + tipv, z + length),
            ]
        )
        ff.extend([(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)])
        ids.extend([col, col if j % 2 else pick([4, 6, 7])])
tussocks = mesh("Marram", vv, ff, blades[0], (0, 0, 0))
for m in blades[1:]:
    tussocks.data.materials.append(m)
tussocks.data.polygons.foreach_set("material_index", ids)
del vv, ff, ids

# Loose clusters of sea thrift and white yarrow along the exposed verge.
# Their little umbels follow the slope and lean with the marram.
petals = [matte("Yarrow", c, 0.86) for c in ("e9d799", "f4ebca", "ce8765", "cfada0")]
flowering = Random(2563)
scatter = flowering.uniform
vv, ff, ids = [], [], []
for group in range(430):
    y = scatter(-60, -6)
    x = scatter(45, 82)
    if x < edge(y) + 0.55 or abs(path(y) - x) < 1.24:
        continue
    petal = flowering.choice((0, 0, 1, 1, 1, 2, 3))
    for _ in range(flowering.randint(3, 13)):
        u, v = x + scatter(-0.69, 0.69), y + scatter(-0.66, 0.66)
        z = ground(u, v) - 0.026
        h = scatter(0.31, 0.64) * (1.0 + 0.38 * n2(0.37 * u, 0.38 * v))
        bend = scatter(0.09, 0.31)
        first = len(vv)
        vv.extend(((u - 0.014, v, z), (u + 0.014, v, z), (u + bend, v, z + h)))
        ff.append((first, first + 1, first + 2))
        ids.append(0)
        radius = scatter(0.032, 0.085)
        first = len(vv)
        vv.append((u + bend, v, z + h + radius * 0.68))
        for i in range(6):
            vv.append(
                (
                    u + bend + radius * cos(i * tau / 6),
                    v + radius * sin(i * tau / 6),
                    z + h + scatter(-0.014, 0.014),
                )
            )
        for i in range(6):
            ff.append((first, first + 1 + i, first + 1 + (i + 1) % 6))
            ids.append(1 + petal)
flowers = mesh("Sea thrift", vv, ff, blades[0], (0, 0, 0))
for m in petals:
    flowers.data.materials.append(m)
flowers.data.polygons.foreach_set("material_index", ids)
del vv, ff, ids

# Low, weathered stone fence and posts.
for j in range(18):
    x, y = 51.5 + j * 0.39, -5.65 + j * 0.068
    h = ground(x, y)
    box((x, y, h + 0.29), (0.58, 0.79, 0.87), stone, 0.037, 0.09)
    box((x, y, h + 0.74), (0.42, 0.83, 0.16), basalt[j % 4], 0.025, 0.11)
last = None
for i in range(37):
    y = -7.27 - 1.77 * i
    x = path(y) + 1.58
    z = ground(x, y)
    box((x, y, z + 0.51), (0.133, 0.14, 1.35), wood, 0.013, 0.06)
    p = Vector((x, y, z + 1.04))
    if last:
        for h in (0.01, -0.42):
            rod(last + Vector((0, 0, h)), p + Vector((0, 0, h)), 0.024, iron, 6)
    last = p


# A short wind sea crossing a longer, obliquely incident swell.
sea = matte("Sea", "144659", 0.12)
surf(sea)["IOR"].default_value = 1.333
wave = coord(sea, (0.78, 1.42, 0.87))
wind = texture(sea, wave, 1.12, 5, 0.58)
ripple = node(sea, "Bump")
ripple.inputs["Distance"].default_value = 0.046
ripple.inputs["Strength"].default_value = 0.52
link(sea, wind, ripple.inputs["Height"])
link(sea, ripple.outputs[0], surf(sea)["Normal"])
swell = texture(sea, coord(sea, (0.33, 0.65, 0.80)), 0.089, 5)
salt = texture(sea, wave, 0.72, 6, 0.68)
surfzone = node(sea, "Attribute")
surfzone.attribute_name = "Sea spray"
foam = calc(
    sea,
    "ADD",
    calc(sea, "MULTIPLY", surfzone.outputs["Fac"], 0.44),
    mixed(sea, 0.28, salt, wind),
)
foamline = ramp(sea, foam, [(0.635, 0), (0.725, 0.32), (0.81, 1)])
froth = ramp(sea, wind, [(0.29, 0.37), (0.49, 0.94), (0.55, 1)])
foamcolor = calc(sea, "MULTIPLY", foamline, froth)
deeps = ramp(sea, swell, [(0.32, "042034"), (0.51, "133d4f"), (0.70, "286266")])
link(sea, mixed(sea, foamcolor, deeps, rgba("d8f5f5")), surf(sea)["Base Color"])
link(
    sea,
    calc(sea, "ADD", 0.129, calc(sea, "MULTIPLY", foamcolor, 0.64)),
    surf(sea)["Roughness"],
)
# Distant ripples lose contrast in the humid marine boundary layer.
depth = node(sea, "CameraData").outputs["View Z Depth"]
distance = calc(sea, "DIVIDE", depth, 1300)
haze = ramp(sea, distance, [(0.154, 0.0), (0.285, 0.082), (0.521, 0.31), (1, 0.52)])
layer = node(sea, "MixShader")
marine_mist = node(sea, "Emission")
link(sea, haze, layer.inputs[0])
link(sea, sea.node_tree.nodes["Principled BSDF"].outputs[0], layer.inputs[1])
link(sea, marine_mist.outputs[0], layer.inputs[2])
link(sea, layer.outputs[0], sea.node_tree.nodes["Material Output"].inputs[0])
salt_haze = marine_mist.inputs["Color"]
spray = []


def seapoint(u, v):
    dist = 139 / (1 - v * 0.989)
    y = dist - 234
    x = (u - 0.5) * 0.942 * dist
    # Scatter sea foam around the actual waterline, including the islets.
    limit = 0
    if -85 < y < 39 and 4 < x < 80:
        gap = shore.find((x, y, 0))[2]
        limit = exp(-gap / 4.31)
    local = rough(x * 0.36 + y * 0.17, y * 0.73, 4)
    curl = rough(x * 0.128 + y * 0.056, y * 0.25, 4)
    long_wave = rough(x * 0.044 + y * 0.055, y * 0.097, 5)
    chop = (
        0.055 * sin(0.49 * x + 0.61 * y + 1.7 * curl)
        + 0.042 * sin(-0.43 * x + 1.45 * y + 0.5 * long_wave)
        + 0.023 * sin(0.71 * x + 2.25 * y + 0.64 * local)
    )
    # Wind shadows calm patches of the surface between wave trains.
    windfield = rough(x * 0.018, 0.043 * y, 3)
    breaker = (0.88 + 0.46 * windfield) * (
        chop + 0.16 * curl + 0.12 * local
    ) + 0.46 * long_wave
    spray.append(
        min(1, limit * (0.71 + 0.63 * local + 1.04 * breaker) + 0.24 * breaker)
    )

    # Distant waves merge into bands of swell, with less visible chop.
    far = rough(118 * u, 268 * v, 3)
    far_wave = min(1, max(0, (dist - 270) / 420))
    return (
        x,
        y,
        breaker * (1 + limit) * min(1, 320 / dist)
        + far * far_wave * min(0.63, 0.00000028 * dist * dist),
    )


water = grid("Open Atlantic", 965, 634, seapoint, sea, True)
attr = water.data.attributes.new(name="Sea spray", type="FLOAT", domain="POINT")
attr.data.foreach_set("value", spray)

# Hazy peninsulas and distant sea stacks.
mist_layers = []


def silhouette(depth, left, right, high, peak, seed, k):
    m, col, pow_ = glow("Cape mist")
    # Differentiate the ridges where the mist thins with elevation.
    pos = coord(m, (1, 0.37, 0.72))
    elev = node(m, "SeparateXYZ")
    link(m, pos, elev.inputs[0])
    height = calc(m, "DIVIDE", elev.outputs[2], 0.72 * depth * high * 0.31)
    ridge = texture(m, pos, 0.044, 6, 0.77)
    folds = ramp(m, ridge, [(0.29, 0.47), (0.60, 1), (0.72, 1.45)])
    amount = calc(m, "MULTIPLY", height, 0.71)
    tint = node(m, "RGB")
    mist_layers.append((tint.outputs[0], k))
    lift = calc(
        m, "ADD", 0.86, calc(m, "MULTIPLY", calc(m, "SUBTRACT", 1, height), 0.38)
    )
    face = mixed(m, amount, tint.outputs[0], folds, "MULTIPLY")
    link(m, mixed(m, 1, face, lift, "MULTIPLY"), col)
    pts = []
    for i in range(801):
        u = left + (right - left) * i / 800
        d = depth * (1 + 0.109 * n2(u * 21, seed))
        gradient = (
            (u - left) / (peak - left) if u < peak else (right - u) / (right - peak)
        )
        height = (
            high * max(0, gradient) ** 0.57 * (0.84 + rough(u * 15, seed, 6) * 0.39)
            + 0.003
        )
        at = (u - 0.5) * d * 210 / 234
        pts.extend([(at, d - 234, -50), (at, d - 234, height * 70 * d / 234)])
    mesh(
        "Headland",
        pts,
        [(i, i + 2, i + 3, i + 1) for i in range(0, len(pts) - 2, 2)],
        m,
        (0, 0, 0),
    )


for i, row in enumerate(
    [
        (1550, 0.701, 1.16, 0.264, 0.979, 5.45, 0),
        (977, 0.735, 1.09, 0.189, 0.94, 6.76, 1),
        (670, 0.831, 1.03, 0.144, 0.984, 9.9, 2),
        (490, 0.875, 1.16, 0.12, 1.01, 1.906, 3),
        (2000, -0.11, 0.546, 0.115, 0.411, 2.531, 0),
        (1230, -0.05, 0.476, 0.078, 0.333, 8.305, 1),
        (974, -0.2, 0.402, 0.059, 0.241, 7.53, 2),
    ]
):
    silhouette(*row)

# Sky gradient, high thin cloud strata, dusk light on the water.
sky, skycolor, _ = glow("Sky")
p = coord(sky, (0.001, 0.001, 0.001))
split = node(sky, "SeparateXYZ")
link(sky, p, split.inputs[0])
elev = calc(sky, "MULTIPLY", split.outputs[2], 0.321)
skygrad = node(sky, "ValToRGB")
link(sky, elev, skygrad.inputs[0])
stops = skygrad.color_ramp.elements
stops[0].position = 0
stops[1].position = 0.71
stops.new(0.165)
bands = coord(sky, (0.26, 0.32, 2.23))
mist = texture(sky, bands, 0.0019, 7, 0.64)
fibre = texture(sky, bands, 0.0091, 5, 0.55)
masks = ramp(sky, mixed(sky, 0.21, mist, fibre), [(0.473, 0), (0.69, 0.65)])
cloudmix = node(sky, "MixRGB")
cloudamount = node(sky, "Value").outputs[0]
elevate = ramp(sky, elev, [(0.0, 0.07), (0.22, 0.93)])
link(
    sky,
    calc(sky, "MULTIPLY", cloudamount, calc(sky, "MULTIPLY", elevate, masks)),
    cloudmix.inputs[0],
)
link(sky, skygrad.outputs[0], cloudmix.inputs[1])
# The celestial disc itself is drawn on the web. Only its reflection can
# reach the eye through the water normal. Its azimuth matches orbit.x=.63.
glint_dir = node(sky, "VectorMath")
glint_dir.operation = "DISTANCE"
glint_dir.inputs[1].default_value = (1.801, 15.2, 0.785)
link(sky, p, glint_dir.inputs[0])
glint_size = ramp(
    sky, glint_dir.outputs["Value"], [(0, 1), (0.10, 0.53), (0.23, 0.086), (0.78, 0)]
)
reflection = node(sky, "LightPath").outputs["Is Glossy Ray"]
glint = node(sky, "RGB").outputs[0]
spark = calc(sky, "MULTIPLY", glint_size, reflection)
# Wide, low-contrast glow in the haze behind the sun and moon.
disc = calc(sky, "DIVIDE", glint_dir.outputs["Value"], 3.6)
aureole = ramp(sky, disc, [(0, 1), (0.18, 0.66), (0.49, 0.21), (1, 0)])
dust = node(sky, "RGB").outputs[0]
horizon = mixed(sky, aureole, cloudmix.outputs[0], dust, "ADD")
link(sky, mixed(sky, spark, horizon, glint, "ADD"), skycolor)
panel = mesh(
    "Sky",
    [
        (-13000, 15200, -200),
        (13000, 15200, -200),
        (13000, 15200, 12000),
        (-13000, 15200, 12000),
    ],
    [(0, 1, 2, 3)],
    sky,
    (0, 0, 0),
)
panel.visible_diffuse = panel.visible_shadow = False
sky.cycles.emission_sampling = "NONE"
world = bpy.data.worlds.new("Ambient light")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
key = light("SUN", (-3.5, 1.8, 1.27), 0.048)
fill = light("SUN", (-1, -3, 2), 0.34)
rim = light("SUN", (1, 3, 0.95), 0.096)
bpy.context.view_layer.update()
for h in (17.55, 41.06, 46.19):
    v = world_to_camera_view(scene, camera, Vector((60.9, 0, h)))
    print("CAMERA", v.x, 1 - v.y, flush=True)


def render(night):
    worldlight, background, main, ray, pink = (
        ("8db2ff", 0.355, 0.85, 0.20, 0.48)
        if night
        else ("aecced", 0.68, 7.55, 0.75, 0.77)
    )
    key.energy, key.color = main, rgb("8fb6ff" if night else "ffb660")
    fill.energy, fill.color = ray, rgb("84aaef" if night else "ffd29e")
    rim.energy, rim.color = pink, rgb("7eb9ff" if night else "ffe9cb")
    bg.inputs["Color"].default_value = rgba(worldlight)
    bg.inputs["Strength"].default_value = background
    skycolors = (
        ["8693b6", "364770", "172143"] if night else ["ffde9b", "ffac76", "317493"]
    )
    stops[1].position = 0.312 if night else 0.166
    for e, c in zip(stops, skycolors):
        e.color = rgba(c)
    salt_haze.default_value = rgba("28406b" if night else "d5b397")
    dust.default_value = (0.032, 0.031, 0.046, 1) if night else (0.297, 0.181, 0.071, 1)
    glint.default_value = (2.01, 2.72, 4.6, 1) if night else (12.2, 7.1, 3.2, 1)
    cloudamount.default_value = 0.62 if night else 0.81
    cloudmix.inputs[2].default_value = rgba("1e2b5b" if night else "f6dac1")
    sky.node_tree.nodes["Emission"].inputs[1].default_value = 0.74 if night else 2.72
    haze = (
        ["4c6288", "425675", "344867", "203754"]
        if night
        else ["ebb57c", "bc9883", "75797b", "455964"]
    )
    for c, k in mist_layers:
        c.default_value = tuple(
            ch * (0.68 if night else 1.49) for ch in rgb(haze[k])
        ) + (1,)
    for lamp, watts in lightbulbs:
        lamp.color = rgb("ff982f")
        lamp.energy = watts if night else 0
    for m, color, strength in [
        (windows[1], "ffad54", 0.66),
        (windows[2], "ff8c28", 1.87),
        (windows[3], "ffae53", 2.84),
        (windows[4], "ff8726", 0.82),
        (windows[5], "ffbf58", 3.14),
        (fresnel, "ffca7a", 10.9),
    ]:
        surf(m)["Emission Color"].default_value = rgba(color)
        surf(m)["Emission Strength"].default_value = strength if night else 0
        if not night and m != fresnel:
            surf(m)["Emission Color"].default_value = rgba("c2d6e9")
            surf(m)["Emission Strength"].default_value = 0.018
    path = ("night" if night else "day") + "-headland.png"
    scene.render.filepath = os.path.join(out, path)
    bpy.ops.render.render(write_still=True)


if mode in ("day", "both"):
    render(False)
if mode in ("night", "both"):
    render(True)
