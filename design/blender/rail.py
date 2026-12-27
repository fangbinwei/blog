"""Sea Line. Single unit coastal electric railcar, in meters, rendered with Blender 5.3 Cycles.

From the project root, with Blender 5.3 and cwebp installed, run
blender -b --factory-startup -t 9 --python design/blender/rail.py -- /tmp/sola-rail 2700 32 both
for phase in day night; do
    cwebp -quiet -q 92 /tmp/sola-rail/$phase-rail.png -o design/studies/$phase-rail.webp
done
"""

import bpy
from math import sin, cos, tau, pi
from mathutils import Vector, noise
from math import exp, atan2, sqrt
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
cam.lens = 36 / 0.78
cam.shift_y = 0.0367
cam.clip_end = 40000
camera = obj("Camera", cam, (0, 0, 11.72))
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
scene.cycles.adaptive_threshold = 0.04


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


# The railcar's local y axis points back along the centreline from its front.
states = []
lights = []


def vary(socket, day, night):
    states.append((socket, day, night))


def point(pos, tint, r, day, night):
    src = light("POINT", pos, r)
    src.color = rgb(tint)
    lights.append((src, day, night))


def lamp(name, tint, day, night):
    m, col, strength = glow(name)
    col.default_value = rgba(tint)
    vary(strength, day, night)
    return m


red = matte("Vermilion enamel", "ac261f", 0.38, 0.21)
cream = matte("Old ivory enamel", "ffe3ae", 0.34, 0.12)
milk = matte("Lining", "f8e1bd", 0.32, 0.18)
line = matte("Coach trim", "67241e", 0.47, 0.18)
steel = matte("Galvanised steel", "727975", 0.39, 0.69)
nickel = matte("Nickel", "cec9bd", 0.22, 0.82)
iron = matte("Iron", "262a2b", 0.51, 0.53)
seal = matte("Rubber", "0e1519", 0.68)
frame = matte("Window frames", "494948", 0.36, 0.44)
roof = worn("Patinated roof", "42433a", "696863", "b6ac93", 1.24, 0.024, rough=0.51)
seat = matte("Seat upholstery", "314744", 0.71)
glass = matte("Glass tint", "33657b", 0.12, 0.43)
surf(glass)["Alpha"].default_value = 0.46
surf(glass)["Coat Weight"].default_value = 0.54
vary(surf(glass)["Alpha"], 0.56, 0.15)
bulb = lamp("Headlamp", "ffce7b", 1.35, 16)
sidelight = lamp("Marker", "ffc964", 0.38, 6.5)
lampglass = lamp("Carriage", "ffae50", 0.01, 2.45)
panel = matte("Cab", "333c3a", 0.45)
surf(panel)["Emission Color"].default_value = rgba("ffa846")
vary(surf(panel)["Emission Strength"], 0, 1.76)
brass = matte("Brass", "ad8150", 0.24, 0.59)
wire = matte("Cable", "302e26", 0.73, 0.24)

origin = Vector((17.12, 68, 9.50))
heading = 0.263
length = 17.64


def rel(x, y, z):
    return origin + Vector(
        (x * cos(heading) - y * sin(heading), y * cos(heading) + x * sin(heading), z)
    )


def block(x, y, z, sx, sy, sz, m, edge=0.018):
    return box(rel(x, y, z), (sx, sy, sz), m, edge, heading)


def tube(a, b, r, m, n=10):
    return rod(rel(*a), rel(*b), r, m, n)


def cap(x, y, z, diameter, depth, m):
    tube((x, y, z), (x, y - depth, z), diameter / 2, m, 48)


def barrel():
    # Domed coach roof and the gutter on each side.
    path = [(-1.41, 3.68)]
    path.extend(
        [
            (1.432 * sin(t), 3.69 + 0.452 * cos(t))
            for t in [-pi / 2 + pi * i / 40 for i in range(41)]
        ]
    )
    path.append((1.41, 3.68))
    verts = [rel(x, y, z) for y in (-0.026, length + 0.026) for x, z in path]
    n = len(path)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend([(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)])
    mesh("Arched roof", verts, faces, roof, (0, 0, 0), 0.026)
    for x in (-1.408, 1.408):
        block(x, length / 2, 3.701, 0.044, length, 0.063, nickel)
    for y in (0.31, 4.02, 7.16, 10.55, 14.23, 17.37):
        for i in range(0, n - 2, 2):
            a, z = path[i]
            b, h = path[i + 2]
            tube((a, y, z + 0.009), (b, y, h + 0.009), 0.014, steel, 6)


barrel()
block(0, length / 2, 1.518, 2.81, length, 1.133, red, 0.103)
block(0, length / 2, 2.074, 2.812, length, 0.073, red, 0.025)
block(0, length / 2, 2.117, 2.811, length, 0.072, milk, 0.018)
block(0, length / 2, 3.512, 2.818, length, 0.374, cream, 0.082)
block(0, length / 2, 3.694, 2.847, length, 0.058, frame)
block(0, length / 2, 1.062, 2.823, length, 0.079, line)
block(0, length / 2, 1.106, 2.832, length, 0.035, steel)
block(0, length / 2, 3.335, 2.524, length - 0.5, 0.066, lampglass)
for x in (-1.408, 1.408):
    block(x, length / 2, 2.092, 0.016, length - 0.18, 0.041, brass)
    block(x, length / 2, 2.161, 0.05, length - 0.18, 0.027, nickel)


# Full interior behind translucent glazing. Hang straps, paired seating, warm fittings.
block(0.64, length / 2, 2.728, 0.108, length - 0.21, 1.24, panel)
for i in range(17):
    y = 1.23 + 0.94 * i
    block(-0.82, y, 2.193, 0.49, 0.094, 0.225, seat, 0.05)
    block(-0.82, y, 2.126, 0.49, 0.084, 0.089, steel)
    if i % 2:
        continue
    tube((-0.89, y, 2.162), (-0.89, y, 3.358), 0.022, nickel)
    tube((-0.53, y + 0.26, 3.31), (-0.53, y + 0.26, 3.035), 0.026, brass)
    tube((-0.53, y + 0.26, 3.035), (-0.53, y + 0.327, 2.97), 0.014, milk)
    tube((-0.53, y + 0.26, 3.035), (-0.53, y + 0.193, 2.97), 0.014, milk)
    tube((-0.53, y + 0.193, 2.97), (-0.53, y + 0.327, 2.97), 0.014, milk)
for y in (0.55, 3.71, 6.49, 8.79, 11.07, 13.57, 16.11):
    point(rel(-0.33, y, 3.09), "ffad43", 0.78, 0.91, 53)


def saloon_window(side, y, w, door=False):
    x = side * 1.401
    top = 3.272
    base = 2.243 if door else 2.179
    h = top - base
    z = 0.5 * (top + base)
    if door:
        block(x, y, 1.611, 0.037, w + 0.031, 1.04, line)
        block(x * 1.009, y, 1.62, 0.028, w - 0.025, 1.011, red)
        block(x, y, 2.136, 0.042, w, 0.201, cream)
        for s in (-1, 1):
            block(
                1.422 * side, y + s * w * 0.5, 2.25, 0.031, 0.032, 2.334, frame, 0.008
            )
        block(1.448 * side, y + 0.228, 1.91, 0.043, 0.079, 0.203, nickel)
    block(x, y, z, 0.024, w - 0.066, h, glass, 0.01)
    for sign in (-1, 1):
        block(x, y + w * 0.5 * sign, z, 0.124, 0.156, h + 0.206, cream, 0.039)
        block(x, y + w * 0.5 * sign, z, 0.123, 0.157, h + 0.106, cream, 0.025)
        block(
            1.431 * side, y + (w * 0.5 - 0.076) * sign, z, 0.042, 0.062, h + 0.018, seal
        )
        block(
            1.454 * side,
            y + (w * 0.5 - 0.103) * sign,
            z,
            0.016,
            0.023,
            h - 0.034,
            nickel,
            0.007,
        )
    for v in (base, top):
        block(1.422 * side, y, v, 0.056, w - 0.146, 0.064, seal)
        block(1.449 * side, y, v + 0.018, 0.018, w - 0.147, 0.025, nickel, 0.009)
    block(x, y, 3.343, 0.078, w, 0.106, cream)
    if not door:
        block(1.428 * side, y, 2.759, 0.031, w - 0.149, 0.046, frame)
        block(1.442 * side, y, 2.765, 0.017, w - 0.144, 0.019, nickel)
        block(x, y, 2.158, 0.085, w, 0.047, cream)
    for off in (-0.5, 0.5):
        block(x, y + off * w, 1.576, 0.014, 0.009, 0.921, line, 0.003)


for side in (-1, 1):
    block(side * 1.35, 0.107, 2.743, 0.126, 0.216, 1.308, cream, 0.046)
    block(side * 1.35, length - 0.107, 2.743, 0.126, 0.216, 1.306, cream, 0.046)
    saloon_window(side, 0.65, 0.98)
    saloon_window(side, 1.65, 1.02, True)
    saloon_window(side, length - 0.65, 0.98)
    saloon_window(side, length - 1.65, 1.02, True)
    for i in range(11):
        gap = (length - 4.32) / 11
        saloon_window(side, 2.16 + (i + 0.5) * gap, gap)
    for y in (1.65, length - 1.65):
        block(1.367 * side, y, 0.94, 0.268, 1.13, 0.112, iron)
        block(1.431 * side, y, 0.989, 0.22, 1.16, 0.034, nickel)
        block(1.415 * side, y, 3.488, 0.046, 0.338, 0.096, frame)
        block(1.44 * side, y, 3.49, 0.026, 0.296, 0.071, bulb)


# Split front winscreen, metal visor, wipers and brass lamp rims.
for s in (-1, 1):
    x = 0.638 * s
    block(1.284 * s, 0.019, 2.714, 0.228, 0.102, 1.345, cream, 0.043)
    block(x, 0.012, 2.73, 1.091, 0.033, 1.047, glass, 0.012)
    for f in (-1, 1):
        block(x + f * 0.539, -0.031, 2.739, 0.068, 0.072, 1.15, seal)
        block(x + f * 0.514, -0.066, 2.739, 0.027, 0.027, 1.079, nickel, 0.008)
        block(x, -0.028, 2.736 + f * 0.541, 1.098, 0.084, 0.069, seal)
        block(x, -0.073, 2.736 + f * 0.514, 1.059, 0.022, 0.021, nickel, 0.009)
    tube((x + 0.29 * s, -0.103, 2.19), (x - 0.164 * s, -0.103, 2.828), 0.017, iron)
    tube((x - 0.29 * s, -0.116, 2.53), (x - 0.076 * s, -0.116, 3.054), 0.019, seal)
    block(x, -0.096, 3.33, 1.172, 0.206, 0.036, steel)
    block(x, 0.268, 2.248, 0.827, 0.248, 0.218, iron)
    cap(0.965 * s, 0.01, 1.694, 0.315, 0.082, iron)
    cap(0.965 * s, -0.071, 1.694, 0.274, 0.033, nickel)
    cap(0.965 * s, -0.106, 1.694, 0.213, 0.036, sidelight)
    cap(0.966 * s, -0.14, 1.714, 0.073, 0.018, bulb)
    tube((s * 1.057, -0.146, 1.099), (s * 0.306, -0.146, 1.099), 0.036, steel)
    tube((s * 0.594, -0.012, 0.994), (s * 0.702, -0.212, 0.587), 0.038, seal)
    tube((s * 0.702, -0.212, 0.587), (s * 0.558, -0.241, 0.557), 0.038, seal)
block(0, 0.043, 2.711, 0.16, 0.128, 1.28, cream)
block(0, 0.13, 3.298, 2.48, 0.243, 0.102, cream)
block(0, 0.083, 2.148, 2.594, 0.212, 0.104, cream)
block(0, -0.008, 1.54, 0.027, 0.018, 0.938, line, 0.008)
block(0, 0.008, 2.084, 2.631, 0.054, 0.038, brass)
block(0, 0.081, 3.509, 0.69, 0.189, 0.238, frame, 0.032)
block(0, -0.021, 3.51, 0.603, 0.027, 0.171, milk)
block(0, 0.836, 3.97, 0.512, 1.63, 0.279, roof, 0.083)
cap(0, 0.604, 3.976, 0.574, 0.665, steel)
cap(0, -0.054, 3.976, 0.53, 0.117, nickel)
cap(0, -0.16, 3.976, 0.456, 0.034, seal)
cap(0, -0.19, 3.976, 0.396, 0.039, bulb)
block(0, -0.109, 0.799, 0.38, 0.482, 0.303, iron, 0.047)
block(0.046, -0.371, 0.794, 0.292, 0.174, 0.242, steel, 0.03)
block(-0.062, -0.408, 0.797, 0.186, 0.097, 0.202, iron)
block(0, length - 0.014, 2.703, 2.71, 0.081, 1.29, panel)


# Chassis, electrical cabinets, bogies and rolling stock.
block(0, length / 2, 0.972, 2.646, length, 0.21, iron)
for a in (2.62, length - 2.62):
    block(0, a, 0.594, 1.916, 3.282, 0.316, seal)
    for s in (-1, 1):
        block(0.916 * s, a, 0.533, 0.199, 3.322, 0.291, iron)
        block(0.992 * s, a, 0.458, 0.098, 2.385, 0.149, steel)
        for f in (-1, 1):
            y = a + f * 1.125
            tube((0.497 * s, y, 0.421), (0.635 * s, y, 0.421), 0.413, iron, 32)
            tube((0.508 * s, y, 0.421), (0.546 * s, y, 0.421), 0.435, steel, 32)
            tube((0.643 * s, y, 0.421), (1.11 * s, y, 0.421), 0.148, steel, 16)
            tube((1.112 * s, y, 0.421), (1.15 * s, y, 0.421), 0.072, iron, 16)
            tube((0.884 * s, y - 0.2, 0.811), (0.866 * s, y - 0.2, 0.524), 0.141, steel)
            for j in range(4):
                cyl(
                    rel(0.979 * s, y + 0.17, 0.517 + j * 0.056),
                    0.141,
                    0.036,
                    frame,
                    16,
                    0.01,
                )
for y, d in [(5.6, 1.55), (7.46, 1.83), (9.64, 2.221), (11.58, 1.37)]:
    block(-0.391, y, 0.648, 1.341, d, 0.593, iron, 0.062)
    block(-1.068, y, 0.632, 0.032, d - 0.065, 0.467, frame)
    for j in range(6):
        block(-1.093, y, 0.49 + j * 0.05, 0.027, d - 0.183, 0.028, seal, 0.009)
for y in (2.93, 6.01, 9.11, 15.9):
    block(0, y, 4.202, 0.982, 1.751, 0.18, steel, 0.072)
    for i in range(8):
        block(-0.493, y - 0.769 + i * 0.207, 4.189, 0.039, 0.074, 0.14, iron, 0.01)
# Diamond pantograph contacts the wire at 5.67 m.
for s in (-1, 1):
    for f in (-1, 1):
        tube(
            (0.353 * s, 12.65, 4.243),
            (0.353 * s, 12.65 + 1.222 * f, 4.932),
            0.037,
            iron,
        )
        tube(
            (0.353 * s, 12.65 + 1.222 * f, 4.932), (0.353 * s, 12.65, 5.62), 0.025, iron
        )
    tube((0.353 * s, 11.43, 4.934), (0.353 * s, 13.87, 4.934), 0.016, iron)
block(0, 12.65, 5.63, 1.647, 0.271, 0.073, iron)
for s in (-1, 1):
    tube((0.822 * s, 12.65, 5.64), (1.008 * s, 12.65, 5.42), 0.026, steel)

point(rel(0, -0.417, 3.974), "ffe3a6", 0.238, 0, 126)
point(rel(0, -3.76, 1.1), "ffb34c", 1.27, 0, 771)
point(rel(-0.19, -6.19, 0.73), "ffbf56", 1.21, 0, 182)
point(rel(-1.56, -1.51, 0.58), "ffbc46", 1.07, 0, 89)
point(rel(-1.741, -2, 3.1), "ffbf74", 1.94, 0, 133)


# Rail centreline. A straight chord carries the coach and joins two coastal bends.
sleeper = worn("Ties", "25201f", "4a3626", "84715d", 3.56, 0.037, (1, 3, 3))
rail = matte("Rail web", "6e4531", 0.58, 0.64)
wood = worn("Utility pole", "342d24", "5a4836", "877762", 2.66, 0.064, (2, 2, 0.24))
ceramic = matte("Ceramic insulator", "d4cbbd", 0.26)
galvanised = matte("Steel mast", "5b5c53", 0.56, 0.52)


def offset(t):
    if t < 0:
        return 0.009 * t * t
    if t > length:
        return 0.0101 * (t - length) ** 2
    return 0


def yaw(t):
    return heading - atan2(offset(t + 0.05) - offset(t - 0.05), 0.1)


def at(s, t, z):
    a = yaw(t)
    return rel(offset(t), t, z) + Vector((s * cos(a), s * sin(a), 0))


def boxat(s, t, z, sx, sy, sz, m, edge=0):
    return box(at(s, t, z), (sx, sy, sz), m, edge, yaw(t))


def strip(name, s, z, cross, m):
    pts = []
    fs = []
    n = len(cross)
    for j in range(222):
        t = j * 0.5 - 30
        for k, (dx, dz) in enumerate(cross):
            pts.append(at(s + dx, t, z + dz))
            if j:
                i = j * n
                nk = (k + 1) % n
                fs.append((i + k - n, i + nk - n, i + nk, i + k))
    return mesh(name, pts, fs, m, (0, 0, 0))


for s in (-0.556, 0.556):
    strip(
        "Rail web",
        s,
        0,
        [
            (-0.08, -0.154),
            (-0.08, -0.131),
            (-0.012, -0.11),
            (-0.011, -0.036),
            (0.011, -0.036),
            (0.012, -0.11),
            (0.08, -0.131),
            (0.08, -0.154),
        ],
        rail,
    )
    strip(
        "Polished rail",
        s,
        0,
        [
            (-0.039, -0.044),
            (-0.039, -0.012),
            (-0.03, 0),
            (0.03, 0),
            (0.039, -0.012),
            (0.039, -0.044),
        ],
        nickel,
    )
for j in range(134):
    t = j * 0.682 - 20
    boxat(0, t, -0.242, 2.275, 0.24, 0.18, sleeper, 0.024)
    for side in (-1, 1):
        boxat(0.556 * side, t, -0.16, 0.353, 0.193, 0.053, iron)
        if -16 < t < 32:
            for u in (-0.123, 0.123):
                cyl(at(side * 0.556 + u, t, -0.106), 0.037, 0.074, frame, 7, 0)


def pole(t):
    rod(at(3.21, t, -4.35), at(3.21, t, 7.71), 0.124, wood, 14)
    rod(at(3.21, t, -2.56), at(3.21, t, 0.68), 0.222, galvanised, 14)
    boxat(3.21, t, 7.17, 2.272, 0.154, 0.136, wood)
    boxat(1.624, t, 6.227, 3.852, 0.098, 0.095, galvanised)
    for ix in (-0.951, -0.452, 0.471, 0.931):
        rod(at(3.21 + ix, t, 7.09), at(3.21 + ix, t, 7.421), 0.028, iron, 8)
        for h in (7.28, 7.343):
            cyl(at(3.21 + ix, t, h), 0.068, 0.057, ceramic, 12, 0.009)
    rod(at(3.21, t, 7.053), at(0.017, t, 6.227), 0.031, galvanised)
    rod(at(3.21, t, 5.121), at(1.725, t, 6.209), 0.046, galvanised)
    rod(at(0, t, 6.185), at(0, t, 5.666), 0.021, galvanised)
    for h in (5.97, 6.03, 6.09):
        cyl(at(0, t, h), 0.078, 0.039, ceramic, 12, 0.005)
    for h in (5.13, 6.21, 7.16):
        cyl(at(3.21, t, h), 0.148, 0.104, iron, 12, 0.009)


poles = [-31, -6.1, 24.75, 46.23, 64.23, 83.28]
for t in poles:
    pole(t)
for a, b in zip(poles, poles[1:]):
    for s, h, drop, rad in [
        (2.261, 7.351, 0.76, 0.019),
        (3.62, 7.348, 0.596, 0.018),
        (4.14, 7.34, 0.64, 0.014),
        (0, 6.226, 0.296, 0.016),
        (0, 5.666, 0, 0.019),
    ]:
        last = None
        for j in range(26):
            t = a + (b - a) * j / 25
            p = at(s, t, h - drop * sin(pi * j / 25))
            if last is not None:
                rod(last, p, rad, wire, 7)
            if s == 0 and h > 6 and j % 4 == 0:
                rod(p, at(s, t, 5.666), 0.009, wire, 6)
            last = p

ballast = worn("Ballast", "352f27", "82776a", "a5aeaf", 6.11, 0.162)
strip(
    "Ballast",
    0,
    0,
    [(-2.13, -0.831), (-1.364, -0.342), (1.34, -0.342), (2.19, -0.891)],
    ballast,
)


# Mechanical train details, exposed cylinders, leaf springs and brake hoses.
for s in (-1, 1):
    block(0.998 * s, -0.038, 1.21, 0.122, 0.118, 0.281, iron)
    cap(0.998 * s, -0.091, 1.213, 0.084, 0.032, nickel)
    for i in range(4):
        tube(
            (s * (0.621 + i * 0.017), -0.137 - 0.041 * i, 1.016 - 0.103 * i),
            (s * (0.638 + i * 0.017), -0.178 - 0.041 * i, 0.913 - 0.103 * i),
            0.035,
            iron,
        )
    tube((s * 0.686, -0.303, 0.603), (s * 0.48, -0.358, 0.49), 0.038, seal)
    tube((s * 0.48, -0.358, 0.49), (s * 0.391, -0.307, 0.571), 0.039, seal)
    tube((s * 0.391, -0.307, 0.571), (s * 0.401, -0.229, 0.721), 0.037, iron)
    tube((s * 0.392, -0.288, 0.62), (s * 0.391, -0.254, 0.672), 0.05, brass)
    block(s * 0.309, -0.052, 0.873, 0.074, 0.232, 0.226, frame)
    for x in (0.31, 0.53, 1.17):
        cap(x * s, -0.036, 1.123, 0.048, 0.019, steel)
    for z in (1.156, 1.752, 2.051):
        for y in (1.351, 3.74, 7.54, 11.8, 16.34):
            tube((1.392 * s, y, z), (1.434 * s, y, z), 0.016, nickel)
    for a in (2.62, length - 2.62):
        for i in range(4):
            block(
                1.131 * s, a, 0.444 + i * 0.042, 0.159, 1.421 - 0.168 * i, 0.024, iron
            )
        for off in (-0.549, 0.549):
            tube((1.163 * s, a + off, 0.399), (1.163 * s, a + off, 0.762), 0.055, steel)
        for dy in (-1.125, 1.125):
            for j in range(6):
                h = 0.414 + 0.091 * sin(tau * j / 6)
                y = a + dy + 0.091 * cos(tau * j / 6)
                tube((1.112 * s, y, h), (1.144 * s, y, h), 0.017, nickel, 6)
    for y in (1.65, length - 1.65):
        tube((1.384 * s, y - 0.41, 0.922), (1.42 * s, y - 0.422, 0.697), 0.027, steel)
        tube((1.384 * s, y + 0.41, 0.922), (1.42 * s, y + 0.422, 0.697), 0.027, steel)
        block(1.442 * s, y, 0.694, 0.31, 0.894, 0.065, iron)
        block(1.595 * s, y, 0.713, 0.026, 0.886, 0.034, nickel, 0.009)
block(0.094, -0.484, 0.803, 0.264, 0.09, 0.16, iron)
block(-0.058, -0.538, 0.833, 0.122, 0.116, 0.117, frame)
cap(-0.069, -0.59, 0.838, 0.068, 0.014, seal)
tube((-0.28, -0.16, 0.826), (-0.286, -0.41, 0.808), 0.035, steel)
tube((0.146, -0.312, 0.777), (0.166, -0.319, 0.673), 0.061, nickel)
# Sunshades and carriage fittings, in different positions in each bay.
blind = matte("Cotton shade", "a5885c", 0.89)
for i, h in enumerate(
    (0.113, 0.04, 0.288, 0.30, 0.0, 0.0, 0.09, 0.186, 0.046, 0.272, 0.045)
):
    y = 2.16 + (i + 0.5) * (length - 4.32) / 11
    if h > 0:
        block(-1.352, y, 3.27 - h / 2, 0.014, 0.963, h, blind, 0.005)
        tube(
            (-1.354, y - 0.481, 3.27 - h),
            (-1.354, y + 0.481, 3.27 - h),
            0.019,
            brass,
            8,
        )
    block(-1.13, y - 0.18, 2.891, 0.058, 0.059, 0.87, steel)
    if i in (2, 6, 7, 10):
        orb(rel(-0.86, y, 2.41), (0.107, 0.116, 0.131), seat)
        block(-0.861, y, 2.195, 0.242, 0.344, 0.36, seat, 0.096)
# Shallow cylindrical brake reservoir over the gang box.
tube((-0.752, 4.49, 0.599), (-0.752, 4.97, 0.599), 0.169, steel, 18)
tube((-0.768, 10.94, 0.612), (-0.768, 11.513, 0.612), 0.193, iron, 18)
for i in range(7):
    tube((-1.048, 4.879 + i, 0.377), (-1.041, 5.879 + i, 0.377), 0.038, iron)


def rough(x, y, n=4):
    return noise.fractal((x, y, 1.321), 0.81, 2.06, n)


def n2(x, y):
    return noise.noise((x, y, 2.4))


def clamp(x):
    return max(0, min(1, x))


def local(x, y):
    t = (y - origin.y) * cos(heading) - (x - origin.x) * sin(heading)
    s = (x - origin.x) * cos(heading) + (y - origin.y) * sin(heading)
    return (s - offset(t)) * cos(yaw(t) - heading), t


def coast(y):
    return (
        4.1
        - 0.078 * (y - 81)
        + 0.0048 * max(0, 80 - y) ** 2
        + 2.78 * rough(0.054 * y, 12)
        + 1.7 * sin(0.141 * y)
    )


def elevation(x, y):
    s, t = local(x, y)
    lip = coast(y)
    q = clamp((abs(s) - 1.79) * 0.65)
    hill = clamp((y - 103) / 19)
    sweep = max(-s - 2.3, 0)
    fall = sweep * (0.231 + 0.056 * sin(y * 0.17))
    rise = min(7.12, max(s - 2.46, 0) * (0.51 + 0.08 * sin(y * 0.11)))
    wild = (
        rough(x * 0.075, y * 0.103) * 1.09
        + rough(x * 0.39, y * 0.356) * 0.244
        + rough(x * 1.96, y * 1.83) * 0.053
    )
    z = (
        8.833
        + q * (rise - fall + 0.57 * wild)
        + hill * (max(0, (x - 9) * 0.106) + 1.36 * wild)
    )
    return z - max(0, lip - x) * 2.82


def land(u, v):
    x, y = -16 + u * 86, 32 + v * 135
    return x, y, elevation(x, y)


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
    worn("Granite", c1, c2, c3, 0.68, 0.42, (0.6, 0.81, 2.72), 0.64)
    for c1, c2, c3 in [
        ("0f151b", "394043", "aa9372"),
        ("232528", "544d46", "a6927c"),
        ("19242b", "434747", "796f61"),
        ("151b1c", "373637", "776650"),
    ]
]


# Coarse chipped wedges with a consistent geological dip. Vertex perturbations and
# truncation of the three faces break up the silhouettes, rather than a smooth skin.
rocks_v, rocks_f, rock_ids = [], [], []


def crag(x, y, z, w, d, h, model=0):
    mat = rng.randrange(len(basalt))
    a = rr(-0.15, 1.34)
    angle = -0.34 + rr(-0.42, 0.28)
    g = rr(-0.27, 0.2)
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


meadow = worn("Meadow", "142c15", "5f812d", "bcbf4b", 0.56, 0.19, (0.79, 1.17, 0.81))
floor = grid("Shore", 361, 517, land, meadow, True)
floor.data.materials.append(basalt[1])
for poly in floor.data.polygons:
    x, y, z = poly.center
    if x < coast(y) + rr(-0.1, 0.42):
        poly.material_index = 1

for j in range(185):
    y = 56 + j * 0.615
    x = coast(y)
    for i in range(3):
        r = rr(1.21, 3.62)
        u = x - i * 1.39
        z = elevation(x + 0.09, y) - i * 2.74 - r * 0.66
        crag(u, y, z, r * 1.51, r * 1.13, r * 1.34)
        crag(u - 0.173, y, z - r * 0.86, r * 1.47, r * 1.35, r * 1.32)
for j in range(820):
    y = rr(79, 171)
    x = coast(y) - rr(2, 9)
    r = rr(0.19, 1.43)
    crag(x, y, rr(-0.55, 0.21), r * 2.07, r * 1.26, r, 1)
for j in range(480):
    x, y = rr(19.4, 54), rr(36, 104)
    s, t = local(x, y)
    if s < 3.51:
        continue
    r = rr(0.16, 1.61)
    crag(x, y, elevation(x, y) - r * 0.29, r * 1.4, r * 0.97, r, 1)
# Fine ballast, with individual stones in the foreground.
for j in range(8200):
    t = rr(-14.5, 23)
    s = rr(-1.864, 1.67)
    x, y, z = at(s, t, -0.317 - 0.586 * max(0, abs(s) - 1.36))
    r = rr(0.032, 0.107)
    crag(x, y, z, r * 1.45, r, r * 0.97, 1)
rocks = mesh("Ironstone", rocks_v, rocks_f, basalt[0], (0, 0, 0))
for m in basalt[1:]:
    rocks.data.materials.append(m)
rocks.data.polygons.foreach_set("material_index", rock_ids)
rocks_v.clear()
rocks_f.clear()
rock_ids.clear()

# Clusters of sea oats, grasses and flowering yarrow.
blades = [
    matte("Grass", c, 0.91)
    for c in (
        "717830",
        "617e26",
        "779329",
        "6c8027",
        "879d39",
        "94a334",
        "a6ae34",
        "c5b746",
        "f5db88",
        "fffceb",
        "f3bd30",
    )
]
vv, ff, ids = [], [], []
for i in range(24800):
    x, y = rr(4.1, 35.7), rr(43, 99)
    s, t = local(x, y)
    if x < coast(y) + 0.16 or abs(s) < 1.97:
        continue
    if x > y * 0.409:
        continue
    z = elevation(x, y) - 0.071
    strength = clamp((-s - 1.71) * 0.23)
    h = (
        rr(0.28, 1.17)
        * (0.9 + 0.46 * n2(x * 0.77, y * 0.51))
        * (0.53 + 0.59 * strength)
    )
    col = int(max(0, min(7, 3 + 4 * n2(x * 0.45, y * 0.37) + rr(-1.61, 1.761))))
    for j in range(11):
        k = len(vv)
        a, b = x + rr(-0.162, 0.17), y + rr(-0.191, 0.15)
        dx, dy = h * rr(0.14, 1.29), h * rr(-0.53, 0.57)
        high = h * rr(0.44, 1.24)
        w = rr(0.009, 0.027)
        vv.extend(
            [
                (a - w, b, z - 0.099),
                (a + w, b, z - 0.099),
                (a + dx * 0.279 + w * 0.57, b + dy * 0.25, z + high * 0.629),
                (a + dx * 0.279 - w * 0.57, b + dy * 0.25, z + high * 0.629),
                (a + dx, b + dy, z + high),
            ]
        )
        ff.extend([(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)])
        ids.extend([col, col if j % 3 else pick([4, 6, 7])])
        if j == 0 and rr(0, 1) < 0.42:
            vv.extend(
                [
                    (a + dx + 0.025, b + dy, z + high + 0.042),
                    (a + dx + 0.035, b + dy, z + high + 0.169),
                    (a + dx - 0.025, b + dy, z + high + 0.073),
                ]
            )
            ff.append((k + 4, k + 5, k + 6, k + 7))
            ids.append(8)
    if rr(0, 1) < 0.014:
        for j in range(4):
            k = len(vv)
            a, b, c = x + rr(-0.195, 0.201), y + rr(-0.182, 0.182), z + rr(0.522, 0.991)
            radius = rr(0.033, 0.075)
            vv.append((a, b, c))
            for r in range(12):
                angle = tau * r / 12
                w = radius * (1 if r % 2 else 0.61)
                vv.append(
                    (
                        a + w * cos(angle),
                        b + w * 0.591 * sin(angle),
                        c + w * 0.879 * sin(angle),
                    )
                )
            for f in range(12):
                ff.append((k, k + 1 + f, k + 1 + (f + 1) % 12))
                ids.append(9 if i % 3 else 10)
tussock = mesh("Foxtails", vv, ff, blades[0], (0, 0, 0))
for m in blades[1:]:
    tussock.data.materials.append(m)
tussock.data.polygons.foreach_set("material_index", ids)
del vv, ff, ids


# Mixed coastal scrub. Loose clusters of small leaves form each crown.
canopy = [
    matte("Alder", c, 0.87)
    for c in ("123c24", "24522e", "163e30", "456e31", "416939", "638830", "8fa94c")
]
leaf_v, leaf_f, leaf_ids = [], [], []
for i in range(515):
    x, y = rr(4.7, 48), rr(71, 142)
    s, t = local(x, y)
    if x < coast(y) + 1 or (s < 4 and y < 118) or x > y * 0.412:
        continue
    z = elevation(x, y) - 0.22
    r = rr(0.47, 2.053)
    if z > 16.6:
        continue
    col = rng.randrange(4)
    rod((x, y, z - 0.15), (x + 0.19 * r, y, z + r * 0.64), r * 0.066, wood, 8)
    for j in range(7):
        a = rr(0, tau)
        u = x + r * rr(0.23, 0.68) * cos(a)
        v = y + r * rr(0.17, 0.68) * sin(a)
        p = r * rr(0.371, 0.66)
        w = z + r * rr(0.33, 0.99)
        for k in range(482):
            b = rr(0, tau)
            c = rr(-1, 1)
            q = p * (0.93 + 0.26 * rough(u + cos(b), v + sin(b), 3)) * rr(0.66, 1.11)
            xu = q * sqrt(1 - c * c) * cos(b) + u
            yu = q * sqrt(1 - c * c) * sin(b) + v
            zu = w + q * c
            sz = r * rr(0.017, 0.058)
            du, dv, dh = rr(-1, 1) * sz, rr(-1, 1) * sz, rr(-1, 1) * sz
            n = len(leaf_v)
            leaf_v.extend(
                [
                    (xu - sz, yu, zu),
                    (xu + du, yu + dv, zu + dh + sz),
                    (xu + sz, yu + dv, zu + dh),
                    (xu - du, yu - dv, zu - dh - sz),
                ]
            )
            leaf_f.extend([(n, n + 1, n + 2), (n, n + 2, n + 3)])
            shade = col + int(max(0, min(3, c * 2.1 + rr(0.56, 1.84))))
            leaf_ids.extend((shade, shade))
green = mesh("Alders", leaf_v, leaf_f, canopy[0], (0, 0, 0))
for m in canopy[1:]:
    green.data.materials.append(m)
green.data.polygons.foreach_set("material_index", leaf_ids)
del leaf_v, leaf_f, leaf_ids


# Broken morning cumulus arranged behind the hills.
cloud = matte("Maritime haze", "f3f8ff", 0.995)
mistcoord = coord(cloud, (1, 0.79, 1.38))
noise1 = texture(cloud, mistcoord, 0.076, 6, 0.61)
bump = node(cloud, "Bump")
bump.inputs["Distance"].default_value = 1.39
bump.inputs["Strength"].default_value = 0.46
link(cloud, noise1, bump.inputs["Height"])
link(cloud, bump.outputs[0], surf(cloud)["Normal"])
vary(surf(cloud)["Emission Color"], rgba("a2c6f9"), rgba("24375a"))
vary(surf(cloud)["Emission Strength"], 0.82, 0.29)
vary(surf(cloud)["Base Color"], rgba("f3f7ff"), rgba("748abe"))
# Frayed, translucent cloud edges and an atmospheric veil.
facing = node(cloud, "LayerWeight").outputs["Facing"]
opacity = ramp(cloud, mixed(cloud, 0.31, facing, noise1), [(0.23, 0.93), (0.82, 0.12)])
link(cloud, opacity, surf(cloud)["Alpha"])


def bank(cx, cy, radius, depth):
    r = radius * depth * 0.26
    x = (cx - 0.5) * depth * 0.78
    z = 11.72 + (0.61 - cy) * depth * 0.26
    for j in range(29):
        t = rr(0, tau)
        u = x + r * rr(0.28, 0.79) * cos(t)
        w = z + r * rr(0.13, 0.54) * sin(t)
        v = depth + r * rr(-0.48, 0.53)
        size = rr(0.23, 0.656) * r
        pts, faces = [], []
        n = 32
        for nlat in range(21):
            a = (nlat / 20 - 0.5) * pi
            for k in range(n):
                b = tau * k / n
                i = nlat * n + k
                dx = cos(a) * cos(b)
                dy = cos(a) * sin(b)
                dz = sin(a)
                f = noise.fractal(
                    (dx * 2.33 + u, dy * 2.33 + v, dz * 2.33 + w), 0.76, 2.14, 5
                )
                q = size * (
                    1
                    + 0.256 * f
                    + 0.067
                    * noise.fractal(
                        (dx * 11.6 + u, dy * 11.6 + v, dz * 11.6 + w), 0.6, 2.08, 4
                    )
                )
                pts.append((dx * q, dy * q, dz * q))
                if nlat:
                    h = nlat * n + (k + 1) % n
                    faces.append((i - n, h - n, h, i))
        o = mesh("Cumulus", pts, faces, cloud, (u, v, w), 0, True)
        o.visible_shadow = False
        o.visible_diffuse = False


for row in (
    (0.956, 0.278, 0.183, 1840),
    (0.913, 0.267, 0.133, 1690),
    (0.87, 0.325, 0.102, 1640),
    (0.799, 0.352, 0.104, 1660),
    (0.742, 0.423, 0.069, 1600),
    (0.689, 0.471, 0.043, 1660),
    (0.666, 0.488, 0.028, 1644),
):
    bank(*row)

sea = matte("Sea", "144659", 0.196, 0.14)
wave = coord(sea, (0.42, 1.33, 0.95))
wind = texture(sea, wave, 1.24, 6, 0.59)
ripple = node(sea, "Bump")
ripple.inputs["Distance"].default_value = 0.11
ripple.inputs["Strength"].default_value = 0.59
link(sea, wind, ripple.inputs["Height"])
link(sea, ripple.outputs[0], surf(sea)["Normal"])
swell = texture(sea, wave, 0.10, 4)
salt = texture(sea, wave, 0.36, 5, 0.79)
surfzone = node(sea, "Attribute")
surfzone.attribute_name = "Sea spray"
foam = calc(
    sea,
    "ADD",
    calc(sea, "MULTIPLY", surfzone.outputs["Fac"], 0.365),
    mixed(sea, 0.33, salt, wind),
)
foamcolor = ramp(sea, foam, [(0.63, 0), (0.787, 1)])
deeps = ramp(sea, swell, [(0.33, "033349"), (0.51, "0b6b75"), (0.70, "2b9083")])
link(sea, mixed(sea, foamcolor, deeps, rgba("ccf8ff")), surf(sea)["Base Color"])
link(
    sea,
    calc(sea, "ADD", 0.151, calc(sea, "MULTIPLY", foamcolor, 0.51)),
    surf(sea)["Roughness"],
)
# Sunlit flecks on wavelets facing the western sky.
crest = node(sea, "SeparateXYZ")
link(sea, ripple.outputs[0], crest.inputs[0])
flash = calc(sea, "ADD", calc(sea, "MULTIPLY", crest.outputs[1], 0.42), wind)
split = node(sea, "SeparateXYZ")
link(sea, node(sea, "TexCoord").outputs["Window"], split.inputs[0])
lane = ramp(
    sea,
    split.outputs["X"],
    [(0.17, 0.11), (0.35, 0.22), (0.465, 0.65), (0.529, 1), (0.59, 0.07)],
)
sparkle = ramp(sea, flash, [(0.533, 0.0), (0.576, 0.17), (0.654, 1)])
# Additional narrow reflection on the more distant water.
swell_crest = calc(
    sea, "MULTIPLY", ramp(sea, swell, [(0.51, 0.01), (0.588, 0.2), (0.64, 0.79)]), 0.69
)
sparkle = calc(sea, "ADD", sparkle, swell_crest)
link(sea, calc(sea, "MULTIPLY", sparkle, lane), surf(sea)["Emission Strength"])
vary(surf(sea)["Emission Color"], (7.41, 4.31, 1.62, 1), (0.72, 1.47, 2.97, 1))
spray = []


def seapoint(u, v):
    d = 78 / (1 - v * 0.994)
    x, y = (u - 0.5) * 0.87 * d, d
    limit = exp(-max(0, coast(y) - x - 7) / 7.34) if y < 174 else 0
    kind = rough(x * 0.21, y * 0.49, 4)
    spray.append(min(1, limit * (0.86 + 0.48 * kind) + 0.126 * kind))
    return (
        x,
        y,
        (0.178 * rough(x * 0.049, y * 0.208, 4) + 0.121 * kind)
        * (1 + limit)
        * min(1, 980 / d),
    )


water = grid("Open ocean", 530, 410, seapoint, sea, True)
attr = water.data.attributes.new(name="Sea spray", type="FLOAT", domain="POINT")
attr.data.foreach_set("value", spray)

# Hazy peninsulas and distant sea stacks.
mist_layers = []


def silhouette(depth, left, right, high, peak, seed, k):
    m, col, pow_ = glow("Cape mist")
    # Differentiate the ridges where the mist thins with elevation.
    pos = coord(m, (1, 0.33, 0.72))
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
        at = (u - 0.5) * d * 0.78
        pts.extend([(at, d, -50), (at, d, height * 0.26 * d)])
    mesh(
        "Headland",
        pts,
        [(i, i + 2, i + 3, i + 1) for i in range(0, len(pts) - 2, 2)],
        m,
        (0, 0, 0),
    )


for row in [
    (1290, 0.445, 1.05, 0.195, 0.869, 5.45, 0),
    (870, 0.469, 1.18, 0.189, 0.91, 8.91, 1),
    (465, 0.507, 1.04, 0.213, 0.892, 4.714, 2),
    (365, 0.554, 1.09, 0.211, 0.907, 1.81, 3),
    (3340, 0.246, 0.446, 0.055, 0.362, 4.912, 0),
    (1601, 0.29, 0.414, 0.056, 0.379, 5.439, 1),
    (1179, 0.239, 0.28, 0.019, 0.254, 7.243, 2),
    (1465, 0.333, 0.4, 0.035, 0.358, 4.312, 2),
]:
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
bands = coord(sky, (0.37, 0.32, 2.46))
mist = texture(sky, bands, 0.0023, 7, 0.66)
fibre = texture(sky, bands, 0.0091, 5, 0.55)
masks = ramp(sky, mixed(sky, 0.29, mist, fibre), [(0.504, 0), (0.667, 0.73)])
cloudmix = node(sky, "MixRGB")
cloudamount = node(sky, "Value").outputs[0]
elevate = ramp(sky, elev, [(0.0, 0.06), (0.24, 0.98)])
link(
    sky,
    calc(sky, "MULTIPLY", cloudamount, calc(sky, "MULTIPLY", elevate, masks)),
    cloudmix.inputs[0],
)
link(sky, skygrad.outputs[0], cloudmix.inputs[1])
link(sky, cloudmix.outputs[0], skycolor)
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
for pt in (
    rel(0, -0.219, 3.976),
    rel(-0.965, -0.123, 1.69),
    rel(0.965, -0.123, 1.69),
    rel(-1.4, 17.64, 2),
):
    v = world_to_camera_view(scene, camera, pt)
    print("Projection", round(v.x, 5), round(1 - v.y, 5), flush=True)


def render(night):
    for slot, d, n in states:
        slot.default_value = n if night else d
    for src, d, n in lights:
        src.energy = n if night else d
    worldlight, background, main, ray, pink = (
        ("8db2ff", 0.26, 0.91, 0.249, 0.32)
        if night
        else ("aecced", 0.69, 5.76, 1.54, 0.73)
    )
    key.energy, key.color = main, rgb("8fb6ff" if night else "ffcf87")
    fill.energy, fill.color = ray, rgb("8fbafa" if night else "ffe0ab")
    rim.energy, rim.color = pink, rgb("7eb9ff" if night else "ffe9cb")
    bg.inputs["Color"].default_value = rgba(worldlight)
    bg.inputs["Strength"].default_value = background
    skycolors = (
        ["6380b9", "294473", "0a1738"] if night else ["ffdea9", "9ad8ef", "3884b4"]
    )
    stops[1].position = 0.266 if night else 0.21
    for e, c in zip(stops, skycolors):
        e.color = rgba(c)
    cloudamount.default_value = 0.19 if night else 0.27
    cloudmix.inputs[2].default_value = rgba("31518a" if night else "fff9eb")
    sky.node_tree.nodes["Emission"].inputs[1].default_value = 0.73 if night else 2.09
    haze = (
        ["425780", "334664", "263a5a", "192d4a"]
        if night
        else ["bed4da", "8aaaba", "517b86", "356362"]
    )
    for c, k in mist_layers:
        c.default_value = tuple(
            ch * (0.65 if night else 1.29) for ch in rgb(haze[k])
        ) + (1,)
    path = ("night" if night else "day") + "-rail.png"
    scene.render.filepath = os.path.join(out, path)
    bpy.ops.render.render(write_still=True)


if mode in ("day", "both"):
    render(False)
if mode in ("night", "both"):
    render(True)
