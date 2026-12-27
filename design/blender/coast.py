"""Cape Lantern. Orthographic miniature, in meters, rendered with Blender 5.3 Cycles.

From the project root, with Blender 5.3 and cwebp installed, run
blender -b --factory-startup --python design/blender/coast.py -- /tmp 2400 48 both
for phase in day night; do
    cwebp -quiet -q 91 /tmp/$phase-coast.png -o design/archive/$phase-coast.webp
done
"""

import bpy
from math import sin, cos, tau, pi, radians
from mathutils import Vector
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
cam.type = "ORTHO"
cam.ortho_scale = 30
tilt = radians(14)
camera = obj("Camera", cam, (0, -35 * cos(tilt), 3.6 + 35 * sin(tilt)))
camera.rotation_euler.x = pi / 2 - tilt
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


# Foreground occupies the right-hand third of the frame.
cream = matte("Porcelain", "fff3d8", 0.46)
chalk = matte("Chalk", "fffef8")
roof = matte("Vermilion", "e34222", 0.38)
tiles = matte("Terracotta", "f07529")
dark = matte("Cast iron", "18324a", 0.36, 0.35)
blue = matte("Prussian blue", "234364")
gold = matte("Brass", "ffc352", 0.33, 0.46)
cedar = matte("Cedar", "965539")
wood = matte("Oak", "cf8854")
brick = matte("Brick", "b85239")
lamps, lampcolor, power = glow("Lantern")
window = matte("Window", "244d65", 0.32)
glass = window.node_tree.nodes["Principled BSDF"]
lightbulbs = []


def lighthouse(x, y, z):
    def band(low, high, r1, r2, m, edge=0.02):
        return rings((x, y, z), [(low, r1), (high, r2)], m, 48, edge)

    band(-0.08, 0.22, 0.79, 0.76, blue)
    band(0.19, 0.31, 0.75, 0.75, cream)
    band(0.29, 3.05, 0.69, 0.485, cream)
    band(1.65, 2.26, 0.60, 0.557, roof)
    band(2.91, 3.13, 0.516, 0.73, cream)
    band(3.11, 3.21, 0.795, 0.795, dark)
    band(3.20, 3.43, 0.455, 0.455, roof)
    band(3.39, 3.46, 0.485, 0.485, dark)
    band(3.45, 3.98, 0.397, 0.397, lamps)
    band(3.95, 4.045, 0.49, 0.49, dark)
    rings(
        (x, y, z),
        [(4.04, 0.59), (4.12, 0.59), (4.18, 0.46), (4.33, 0.23), (4.44, 0.06)],
        roof,
        48,
        0.018,
    )
    band(4.42, 4.68, 0.052, 0.021, gold, 0.007)
    orb((x, y, z + 4.51), (0.07, 0.07, 0.07), gold)
    for r, h1, h2, num, s in (
        (0.765, 3.2, 3.54, 20, 0.017),
        (0.409, 3.44, 3.98, 9, 0.024),
    ):
        for i in range(num):
            a = i * tau / num
            px, py = x + r * cos(a), y + r * sin(a)
            cyl((px, py, z + (h1 + h2) / 2), s, h2 - h1, dark, 10, 0)
            for h in (h2, h2 - 0.17) if num == 20 else (h2 - 0.23,):
                rod(
                    (px, py, z + h),
                    (x + r * cos(a + tau / num), y + r * sin(a + tau / num), z + h),
                    s,
                    dark,
                )
    for h, w, ht, m in (
        (0.63, 0.36, 0.69, blue),
        (1.31, 0.18, 0.30, window),
        (2.65, 0.18, 0.30, window),
    ):
        a = -0.4
        r = 0.715 - h * 0.074
        for d, add, material in ((0, 0.072, roof if h < 1 else blue), (0.034, 0, m)):
            box(
                (x + (r + d) * sin(a), y - (r + d) * cos(a), z + h),
                (w + add, 0.072, ht + add),
                material,
                0.028,
                a,
            )
        box(
            (x + (r + 0.055) * sin(a), y - (r + 0.055) * cos(a), z + h - ht / 2),
            (w + 0.11, 0.15, 0.052),
            cream,
            0.01,
            a,
        )
    for h in (1.31, 2.66):
        a = 0.79
        for d, r, m in ((0, 0.145, blue), (0.022, 0.103, window)):
            p = Vector((x, y, z + h)) + Vector((sin(a), -cos(a), 0)) * (
                0.676 - h * 0.074 + d
            )
            rod(p, p + Vector((sin(a), -cos(a), 0)) * 0.059, r, m, 24)
    lightbulbs.append((light("POINT", (x - 0.35, y - 0.68, z + 3.73), 0.39), 26))


def cottage(x, y, z, angle):
    def place(a, b, h):
        return (
            x + a * cos(angle) - b * sin(angle),
            y + b * cos(angle) + a * sin(angle),
            z + h,
        )

    box(place(0, 0, 0.44), (1.54, 1.05, 0.91), cream, 0.034, angle)
    box(place(0, 0, 0.08), (1.60, 1.11, 0.19), blue, 0.022, angle)
    for s in (-1, 1):
        mesh(
            "Gable",
            [
                place(s * 0.764, -0.525, 0.85),
                place(s * 0.764, 0.525, 0.85),
                place(s * 0.764, 0, 1.37),
            ],
            [(0, 1, 2)],
            cream,
            (0, 0, 0),
        )
        for thickness, material, delta in ((0.14, cedar, -0.03), (0.13, tiles, 0.03)):
            o = box(
                place(0, 0.322 * s, 1.118 + delta),
                (1.83, 0.93, thickness),
                material,
                0.034,
                angle,
            )
            o.rotation_euler.x = -s * 0.75
        for i in range(-7, 8):
            rod(
                place(i * 0.117, 0, 1.507),
                place(i * 0.117, s * 0.68, 0.88),
                0.023,
                roof,
            )
    rod(place(-0.93, 0, 1.487), place(0.93, 0, 1.487), 0.049, roof)
    box(place(0.49, 0.14, 1.38), (0.22, 0.24, 0.68), brick, 0.02, angle)
    box(place(0.49, 0.14, 1.73), (0.27, 0.29, 0.09), cream, 0.02, angle)
    for a in (-0.5, 0, 0.5):
        box(place(a, -0.54, 0.49), (0.32, 0.064, 0.46), cedar, 0.02, angle)
        box(place(a, -0.58, 0.49), (0.263, 0.038, 0.365), window, 0.014, angle)
        box(place(a, -0.61, 0.49), (0.026, 0.04, 0.365), cedar, 0.004, angle)
        box(place(a, -0.61, 0.49), (0.27, 0.04, 0.028), cedar, 0.004, angle)
        box(place(a, -0.61, 0.29), (0.41, 0.15, 0.06), cream, 0.012, angle)
    box(place(0.78, 0, 0.40), (0.07, 0.34, 0.75), blue, 0.022, angle)
    rod(place(0.763, 0, 1.04), place(0.81, 0, 1.04), 0.125, window, 24)
    lightbulbs.append((light("POINT", place(-0.2, -0.78, 0.53), 0.34), 7))


lighthouse(8.8, 0.25, 1.73)
cottage(7.23, -0.69, 1.49, -0.43)


# Irregular stepped basalt columns with short turf on the flatter shelves.
rock = [
    matte("Basalt", c)
    for c in ("47627a", "314b64", "718895", "526e88", "aca59a", "374859")
]
grass = [matte("Grass", c) for c in ("9bb643", "85b74a", "bfc34c")]
needle = [matte("Pine", c) for c in ("125e54", "1d795a", "248458", "104d4a", "208368")]


def boulder(x, y, h, r, turf=False):
    n = rng.randint(5, 8)
    o = rings(
        (x, y, 0),
        [(-0.32, r * 1.09), (0.78 * h, r), (h, r * 0.82)],
        pick(rock),
        n,
        0.085,
        False,
        0.25,
    )
    o.rotation_euler.z = rr(0, pi)
    o.rotation_euler.y = rr(-0.08, 0.08) if turf else rr(-0.23, 0.23)
    o.rotation_euler.x = rr(-0.12, 0.12)
    if turf:
        rings(
            (x, y, 0),
            [(h - 0.19, r * 0.98), (h + 0.03, r * 0.91), (h + 0.09, r * 0.75)],
            pick(grass),
            n,
            0.077,
        )


def tree(x, y, z, h):
    cyl((x, y, z + 0.26 * h), 0.043 * h, 0.54 * h, cedar, 10, 0.007)
    m = pick(needle)
    for i in range(3):
        k = 0.218 - i * 0.032
        b = z + h * (0.18 + i * 0.225)
        rings(
            (x, y, b),
            [(0, 0.79 * k * h), (0.035 * h, k * h), (0.403 * h, 0.012 * h)],
            m,
            13,
            0.031,
            False,
            0.075,
        )


for j in range(23):
    a = tau * j / 23
    boulder(
        8.7 + 3.13 * cos(a), 2.01 * sin(a), rr(0.57, 1.12), rr(0.58, 0.96), j % 3 == 1
    )
for j in range(16):
    a = tau * j / 16
    boulder(8.7 + 2.03 * cos(a), 1.44 * sin(a), rr(1.14, 1.47), 0.89, True)
boulder(8.96, 0.36, 1.65, 1.65, True)
boulder(7.38, -0.70, 1.415, 1.31, True)
for i in range(64):
    a = rr(0, tau)
    boulder(
        8.68 + rr(3.6, 4.83) * cos(a),
        rr(2.4, 3.33) * sin(a),
        rr(0.11, 0.51),
        rr(0.11, 0.58),
    )
for x, y, z, h in [
    (10.23, 0.51, 1.32, 2.17),
    (10.79, -0.05, 1.42, 1.64),
    (11.33, 0.75, 0.94, 2.24),
    (9.84, -0.45, 1.61, 1.28),
    (11.65, -0.40, 1.05, 1.31),
    (7.26, 0.6, 1.44, 1.85),
    (6.41, 0.54, 1.28, 1.37),
    (6.06, -0.1, 1.12, 1.2),
    (5.68, -0.3, 0.84, 0.79),
    (9.82, -1.71, 1.25, 0.92),
    (11.13, -1.3, 1.03, 0.76),
]:
    tree(x, y, z, h)
for i in range(45):
    x, y = rr(6.0, 11.37), rr(-2, -1.56)
    r = rr(0.075, 0.24)
    orb((x, y, rr(1.31, 1.43)), (r, r, r * 1.2), pick(grass + needle), 10)

# The timber jetty reaches out toward the sailboat.
for i in range(17):
    box(
        (3.65 + i * 0.145, -1.21, 0.36),
        (0.133, 0.74, 0.071),
        pick([wood, cedar]),
        0.012,
    )
for x in (3.63, 4.61, 5.55):
    for y in (-1.52, -0.93):
        cyl((x, y, 0.19), 0.064, 0.73, cedar, 12)
        cyl((x, y, 0.516), 0.071, 0.06, cream, 12)
for s in (-1, 1):
    box((4.8, -1.21 + s * 0.26, 0.27), (2.48, 0.11, 0.12), cedar)

# Sailboat.
x, y = 2.78, 3.08
hull = rings((x, y, 0), [(-0.03, 0.6), (0.17, 1), (0.20, 0.97)], roof, 16, 0.022)
hull.scale = (0.667, 0.194, 1)
rod((x, y, 0.18), (x, y, 1.77), 0.022, cedar)
for side in (-1, 1):
    o = mesh(
        "Sail",
        [
            (x + 0.05 * side, y, 0.34),
            (x + 0.64 * side, y, 0.34),
            (x + 0.05 * side, y, 1.69 if side == 1 else 1.45),
            (x + 0.25 * side, y - 0.11, 0.75),
        ],
        [(0, 1, 3), (1, 2, 3), (2, 0, 3)],
        chalk,
        (0, 0, 0),
    )
    o.modifiers.new("Canvas", "SOLIDIFY").thickness = 0.012
mesh(
    "Bunting",
    [(x, y, 1.8), (x + 0.36, y, 1.865), (x, y, 1.64)],
    [(0, 1, 2)],
    roof,
    (0, 0, 0),
)

# The water ends where the camera sees the horizon.
sea = matte("Sea", "159fae", 0.145, 0.10)
nodes = sea.node_tree.nodes
links = sea.node_tree.links
noise = nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 5
noise.inputs["Detail"].default_value = 1.6
bump = nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.45
bump.inputs["Distance"].default_value = 0.039
links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs[0], nodes["Principled BSDF"].inputs["Normal"])
box((0, 0, -0.15), (92, 20.62, 0.3), sea, 0)
# Distant shorelines.
far = [matte("Headland", c) for c in ("90bfcc", "a8c8d1", "6da8b7")]
for x, z, r in (
    (-2.67, 0.77, 2.4),
    (-0.42, 0.39, 1.65),
    (1.28, 0.24, 0.98),
    (11.35, 0.78, 2.5),
    (13.67, 1.24, 2.23),
    (15.47, 1.93, 2.28),
):
    rings(
        (x, 10.2, 0),
        [(-0.5, r * 1.29), (0.1, r), (0.85 * z, 0.75 * r), (z, 0.53 * r)],
        pick(far),
        8,
        0.11,
        False,
        0.13,
    )
foam = matte("Foam", "d1fff6")
for i in range(146):
    xx = rr(-5, 15.3)
    yy = rr(-6.18, 8.54)
    orb((xx, yy, 0.009), (rr(0.04, 0.32), rr(0.025, 0.067), 0.006), foam, 10)

# Pier-end lamp and the path from the tower.
for xx, yy, zz in [(3.63, -0.93, 0.54), (9.24, -1.23, 1.57), (10.72, -1.32, 1.25)]:
    cyl((xx, yy, zz + 0.16), 0.027, 0.37, dark, 10, 0.005)
    cyl((xx, yy, zz + 0.42), 0.057, 0.13, lamps, 8, 0.005)
    rings((xx, yy, zz + 0.48), [(0, 0.099), (0.085, 0.008)], dark, 8, 0.008)
    lightbulbs.append((light("POINT", (xx - 0.08, yy - 0.05, zz + 0.44), 0.13), 2.4))

# Sky background. The emissive card is visible to the camera and in water reflections.
sky, skycolor, skystrength = glow("Marine sky")
nodes, links = sky.node_tree.nodes, sky.node_tree.links
uv = nodes.new("ShaderNodeTexCoord")
sep = nodes.new("ShaderNodeSeparateXYZ")
links.new(uv.outputs["Window"], sep.inputs[0])
rx, ry = [nodes.new("ShaderNodeValToRGB") for _ in range(2)]
for node, s, low, high in ((rx, 0, 0.26, 0.62), (ry, 1, 0.37, 1)):
    links.new(sep.outputs[s], node.inputs[0])
    node.color_ramp.elements[0].position = low
    node.color_ramp.elements[1].position = high
    node.color_ramp.interpolation = "EASE"
mix = nodes.new("ShaderNodeMixRGB")
links.new(rx.outputs[0], mix.inputs[0])
links.new(ry.outputs[0], mix.inputs[2])
links.new(mix.outputs[0], skycolor)
card = box((0, 22, 0), (120, 0.1, 80), sky, 0)
card.visible_diffuse = card.visible_shadow = False
cloud = matte("Clouds", "fffcf2")
for x, z, r in [
    (1.15, 2.84, 0.73),
    (6.98, 3.27, 0.47),
    (12.13, 2.7, 1.03),
    (-3.34, 1.86, 0.46),
]:
    for u, v, w in (
        (0, 0, 2.3),
        (-1.1, 0.24, 0.6),
        (-0.23, 0.36, 0.94),
        (0.7, 0.27, 0.72),
        (1.35, 0.15, 0.48),
    ):
        orb(
            (x + u * r, 13.1, z + v * r),
            (w * r, 0.52 * r, (0.237 if w > 2 else w * 0.82) * r),
            cloud,
            24,
        )

# Keep the left margin misty under the blog title. Applied on-camera,
# after lighting, so the same water remains visible in the right third.
veil, veilcolor, _ = glow("Coastal haze")
nodes, links = veil.node_tree.nodes, veil.node_tree.links
split = nodes.new("ShaderNodeSeparateXYZ")
links.new(nodes.new("ShaderNodeTexCoord").outputs["Window"], split.inputs[0])
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.09
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1)
ramp.color_ramp.elements[1].position = 0.612
ramp.color_ramp.interpolation = "EASE"
links.new(split.outputs["X"], ramp.inputs[0])
blend = nodes.new("ShaderNodeMixShader")
links.new(ramp.outputs[0], blend.inputs[0])
links.new(nodes["Emission"].outputs[0], blend.inputs[1])
links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], blend.inputs[2])
links.new(blend.outputs[0], nodes["Material Output"].inputs[0])
mist = mesh(
    "Haze",
    [(-17, 0, -20), (17, 0, -20), (17, 0, 20), (-17, 0, 20)],
    [(0, 1, 2, 3)],
    veil,
    (0, -12, 1),
)
mist.visible_shadow = mist.visible_diffuse = mist.visible_glossy = False

# Diffusion on the beacon and windows.
tree = bpy.data.node_groups.new("Lens", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
glare = tree.nodes.new("CompositorNodeGlare")
glare.inputs["Type"].default_value = "Fog Glow"
glare.inputs["Quality"].default_value = "High"
glare.inputs["Size"].default_value = 0.32
glare.inputs["Threshold"].default_value = 0.80
tree.links.new(
    tree.nodes.new("CompositorNodeRLayers").outputs["Image"], glare.inputs["Image"]
)
tree.links.new(
    glare.outputs["Image"], tree.nodes.new("NodeGroupOutput").inputs["Image"]
)

world = bpy.data.worlds.new("Sky")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
key = light("SUN", (-5, -4, 8), 0.145)
rim = light("SUN", (2, 4, 2.5), 0.19)
moon = light("SUN", (-8, -1, 3), 0.11)


def render(night):
    worldlight, strength, fill, base, low, high = (
        ("7d9be9", 0.27, 1.04, "030c20", "526ea6", "061338")
        if night
        else ("ceeaff", 2.63, 0.92, "e2f8ff", "ffeacb", "54baf3")
    )
    key.energy, key.color = strength, rgb("8bc8ff" if night else "fff1d1")
    rim.energy, rim.color = fill, rgb("84c8ff" if night else "fff2d8")
    moon.energy, moon.color = (0.95 if night else 0), rgb("75bbff")
    bg.inputs["Color"].default_value = rgba(worldlight)
    bg.inputs["Strength"].default_value = 0.087 if night else 0.70
    glare.inputs["Strength"].default_value = 1.14 if night else 0.078
    veilcolor.default_value = rgba(base)
    mix.inputs[1].default_value = rgba(base)
    ry.color_ramp.elements[0].color = rgba(low)
    ry.color_ramp.elements[1].color = rgba(high)
    for light_, output in lightbulbs:
        light_.color = rgb("ff932c")
        light_.energy = output if night else 0
    lampcolor.default_value = rgba("ffaf3a" if night else "ffd45d")
    power.default_value = 3.3 if night else 1.23
    glass.inputs["Emission Color"].default_value = rgba("ff991f")
    glass.inputs["Emission Strength"].default_value = 1.64 if night else 0
    path = ("night" if night else "day") + "-coast.png"
    scene.render.filepath = os.path.join(out, path)
    bpy.ops.render.render(write_still=True)


if mode in ("day", "both"):
    render(False)
if mode in ("night", "both"):
    render(True)
