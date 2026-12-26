"""TEMPO No. 01. Blender units are millimetres. Dial faces +Z, noon points to +Y."""

import bpy, math, sys, os, time, numpy as np
from math import pi, tau, sin, cos, atan2, radians as rad, sqrt
from mathutils import Vector, Matrix, Euler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
os.chdir(ROOT)
argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
WEB = "web" in argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.001
groups = {}


def group(name, z=0, order=0.1, spin=0, x=0, y=0, pivot=(0, 0, 0)):
    global parent
    parent = bpy.data.objects.new(name, None)
    sc.collection.objects.link(parent)
    parent.location = pivot
    for k, v in dict(dx=x, dy=y, dz=z, spin=spin, order=order).items():
        parent[k] = float(v)
    groups[name] = (parent, Vector(pivot))
    return parent


def mat(name, c, r, m=1, grain=0):
    a = bpy.data.materials.new(name)
    a.use_nodes = True
    nd = a.node_tree.nodes
    p = nd.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c, 1)
    p.inputs["Roughness"].default_value = r
    p.inputs["Metallic"].default_value = m
    a.diffuse_color = (*c, 1)
    a.metallic = m
    a.roughness = r
    if grain and not WEB:
        tex = nd.new("ShaderNodeTexCoord")
        tex.location = (-1020, 150)
        mul = nd.new("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY"
        mul.location = (-820, 150)
        mul.inputs[1].default_value = (2, grain, grain)
        noise = nd.new("ShaderNodeTexNoise")
        noise.location = (-600, 150)
        noise.inputs["Scale"].default_value = 1
        noise.inputs["Detail"].default_value = 2
        scale = nd.new("ShaderNodeMapRange")
        scale.location = (-330, 150)
        scale.inputs[3].default_value = r - 0.135
        scale.inputs[4].default_value = r + 0.135
        bump = nd.new("ShaderNodeBump")
        bump.location = (-320, -170)
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.004
        link = a.node_tree.links.new
        link(tex.outputs["Object"], mul.inputs[0])
        link(mul.outputs[0], noise.inputs[0])
        link(noise.outputs[0], scale.inputs[0])
        link(scale.outputs[0], p.inputs["Roughness"])
        link(noise.outputs[0], bump.inputs["Height"])
        link(bump.outputs[0], p.inputs["Normal"])
    return a


pt = mat("Platinum", (0.61, 0.645, 0.68), 0.30, 1, 39)
sil = mat("Silver", (0.81, 0.825, 0.85), 0.116)
gold = mat("Gold", (0.91, 0.48, 0.155), 0.245, 1, 30)
ch = mat("Champagne", (0.99, 0.706, 0.375), 0.145)
ink = mat("Ink", (0.012, 0.014, 0.017), 0.33, 0.68, 26)
obs = mat("Obsidian", (0.04, 0.047, 0.061), 0.18)
gra = mat("Graphite", (0.125, 0.138, 0.152), 0.36, 1, 24)
onyx = mat("Onyx", (0.007, 0.009, 0.012), 0.22, 0.42)
ruby = mat("Ruby", (0.43, 0.003, 0.032), 0.16, 0.47)
white = mat("Pearl", (0.94, 0.89, 0.76), 0.29, 0.19)
glass = mat("Sapphire", (0.96, 0.985, 1), 0.015, 0)
p = glass.node_tree.nodes["Principled BSDF"]
p.inputs["Transmission Weight"].default_value = 1
p.inputs["IOR"].default_value = 1.46
p.inputs["Coat Weight"].default_value = 0.03
# Polished surfaces with antireflective coating
if not WEB:
    tree = glass.node_tree
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.location = (380, 300)
    clear = tree.nodes.new("ShaderNodeBsdfTransparent")
    clear.location = (70, 470)
    fres = tree.nodes.new("ShaderNodeFresnel")
    fres.location = (-380, 600)
    fres.inputs[0].default_value = 1.38
    gleam = tree.nodes.new("ShaderNodeBsdfAnisotropic")
    gleam.location = (20, 700)
    gleam.inputs["Roughness"].default_value = 0.026
    tree.links.new(fres.outputs[0], mix.inputs[0])
    tree.links.new(clear.outputs[0], mix.inputs[1])
    tree.links.new(gleam.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes["Material Output"].inputs[0])
N = 80 if WEB else 256
S = 24 if WEB else 72


def obj(name, v, f, m, bevel=0, loc=(0, 0, 0), rot=0, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot if type(rot) == tuple else (0, 0, rot)
    me.materials.append(m)
    if smooth or bevel:
        for face in me.polygons:
            face.use_smooth = True
    if bevel:
        b = o.modifiers.new("Diamond cut", "BEVEL")
        b.width = bevel
        b.segments = 1 if WEB else (4 if bevel > 0.13 else 3 if bevel > 0.045 else 2)
        b.harden_normals = True
        b.angle_limit = 0.44
        w = o.modifiers.new("Finish", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return o


def lathe(name, rz, m, n=N, loc=(0, 0, 0), rot=0, sq=0):
    # Closed revolved profile, counterclockwise in R,Z
    v = []
    f = []
    l = len(rz)
    for i in range(n):
        a = tau * i / n
        d = 1 + sq * (1 - cos(4 * a))
        for j, (r, z) in enumerate(rz):
            v.append((d * r * cos(a), d * r * sin(a), z))
            k = (j + 1) % l
            u = i * l
            t = ((i + 1) % n) * l
            f.append((u + j, t + j, t + k, u + k))
    o = obj(name, v, f, m, 0, loc, rot, True)
    # Keep only sharp profile corners split
    sharp = set()
    for j in range(l):
        a, b, c = map(Vector, (rz[j - 1], rz[j], rz[(j + 1) % l]))
        if (b - a).angle(c - b, 0) > 0.74:
            sharp.add(j)
    for e in o.data.edges:
        i, j = e.vertices
        if i % l == j % l and i % l in sharp:
            e.use_edge_sharp = True
    return o


def ring(name, r, R, z, h, m, b=0.02, n=N, x=0, y=0, rot=0, sq=0):
    b = min(h * 0.46, (R - r) * 0.46, b)
    u = z + h * 0.5
    d = z - h * 0.5
    profile = (
        [(r + b, d), (R - b, d), (R, d + b), (R, u - b), (R - b, u), (r + b, u), (r, u - b), (r, d + b)]
        if b
        else [(r, d), (R, d), (R, u), (r, u)]
    )
    return lathe(name, profile, m, n, (x, y, 0), rot, sq)


def prism(name, xy, h, m, b, loc=(0, 0, 0), rot=0):
    n = len(xy)
    if sum(x * xy[(i + 1) % n][1] - y * xy[(i + 1) % n][0] for i, (x, y) in enumerate(xy)) < 0:
        xy = xy[::-1]
    return obj(
        name,
        [(x, y, z) for z in (-h / 2, h / 2) for x, y in xy],
        [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
        m,
        b,
        loc,
        rot,
    )


def box(name, x, y, z, w, d, h, m, b=0.03, a=0):
    return prism(
        name, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h, m, b, (x, y, z), a
    )


def polar(name, a, r, z, w, d, h, m, b=0.02, x=0, y=0):
    return box(name, x + r * cos(a), y + r * sin(a), z, d, w, h, m, b, a)


def disk(name, x, y, r, z, h, m, b=0.02, n=S):
    return prism(
        name, [(r * cos(i * tau / n), r * sin(i * tau / n)) for i in range(n)], h, m, b, (x, y, z)
    )


def arc(name, x, y, r, R, start, end, z, h, m, b=0.02, n=48):
    if WEB:
        n = max(6, n // 3)
    return prism(
        name,
        [
            (rr * cos(start + (end - start) * i / n), rr * sin(start + (end - start) * i / n))
            for rr, indices in ((R, range(n + 1)), (r, reversed(range(n + 1))))
            for i in indices
        ],
        h,
        m,
        b,
        (x, y, z),
    )


def line(name, x, y, X, Y, z, w, h, m, b=0.02):
    return box(
        name, (x + X) / 2, (y + Y) / 2, z, math.hypot(X - x, Y - y), w, h, m, b, atan2(Y - y, X - x)
    )


def lettering(s, x, y, z, width, m):
    cu = bpy.data.curves.new("Engraving", "FONT")
    cu.body = s
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = 1.36
    cu.resolution_u = 5 if WEB else 10
    font = ROOT / "studio/wordmark.ttf"
    if font.exists():
        cu.font = bpy.data.fonts.load(str(font), check_existing=True)
    o = bpy.data.objects.new(s, cu)
    sc.collection.objects.link(o)
    o.parent = parent
    cu.materials.append(m)
    bpy.context.view_layer.update()
    k = width / o.dimensions.x
    cu.extrude = 0.016 / k
    cu.bevel_depth = 0.004 / k
    cu.bevel_resolution = 1
    o.location = (x, y, z)
    o.scale = (k, k, k)
    return o


# Cushion middle, stepped undercut flanks and mirror chamfers
group("Case")
lathe(
    "Carrure",
    [
        (17.68, -3.6),
        (19, -3.6),
        (19.95, -3.1),
        (20, -2.9),
        (20, -2.27),
        (19.84, -2.14),
        (19.84, 1.87),
        (20, 2.1),
        (20, 2.47),
        (19.7, 2.72),
        (17.68, 2.72),
    ],
    pt,
    sq=0.027,
)
for z in (-2.32, 2.12):
    ring("Case lip", 19.85, 20.05, z, 0.31, sil, 0.09, sq=0.027)
ring("Middle fillet", 19.81, 19.89, -1.79, 0.15, ch, 0.04, sq=0.027)
for side in [-1, 1]:
    for k in [-1, 1]:
        a = [
            (8.8, 17),
            (10.16, 19.45),
            (10.16, 24.3),
            (12.47, 24.3),
            (13.5, 23.5),
            (16.65, 13.3),
            (15.5, 11),
        ]
        prism("Sculpted lug", [(k * x, side * y) for x, y in a], 4.7, pt, 0.54, (0, 0, -0.8))
        prism(
            "Lug crest",
            [
                (k * x, side * y)
                for x, y in [(10.42, 19.5), (10.42, 23.98), (11.09, 23.98), (12.6, 17.35)]
            ],
            0.16,
            sil,
            0.066,
            (0, 0, 1.53),
        )
group("Bezel", 38, 0.055)
ring("Rehaut", 17.5, 19.85, 2.94, 0.41, obs, 0.08)
ring("Gilt seam", 18.1, 19.84, 3.21, 0.17, ch, 0.044)
lathe(
    "Mirror bevel",
    [(17.4, 3.29), (19.6, 3.29), (19.84, 3.5), (19.84, 3.94), (19.25, 4.52), (17.71, 4.52), (17.4, 4.26)],
    sil,
)
ring("Satin bezel", 17.96, 19.17, 4.547, 0.062, pt, 0.008)
ring("Crystal gasket", 17.28, 17.51, 4.15, 0.59, onyx, 0.04)
ring("Flange", 17.14, 17.46, 3.4, 1.03, ch, 0.05)
group("Crystal", 54, 0)
crystal = disk("Box crystal", 0, 0, 17.28, 4.52, 0.88, glass, 0.25, N)
crystal.visible_shadow = False
if not WEB:
    core = mat("Sapphire bevel", (0.91, 0.964, 1), 0.033, 0)
    shader = core.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 1
    shader.inputs["IOR"].default_value = 1.76
    crystal.data.materials.append(core)
    for face in list(crystal.data.polygons)[2:]:
        face.material_index = 1
group("Back", -64, 0.02)
ring("Exhibition back", 15.18, 19.41, -4.06, 1.08, sil, 0.26)
ring("Satin field", 15.56, 18.99, -4.603, 0.018, pt, 0.005)
disk("Rear window", 0, 0, 15.2, -4.12, 0.6, glass, 0.16, N).visible_shadow = False
for i in range(8):
    a = tau * (i + 0.5) / 8
    disk("Case bolt", 17.35 * cos(a), 17.35 * sin(a), 0.58, -4.64, 0.11, obs, 0.04, 12)
# Crown on an independent spindle
group("Crown", 0, 0.02, x=13)


def turn(r, x, d, m, b=0.03):
    o = disk("Crown", 0, 0, r, 0, d, m, b, S)
    o.location = (x, 0, 0)
    o.rotation_euler.y = pi / 2


turn(0.51, 16.9, 8, pt)
turn(2.42, 20.38, 1.12, sil, 0.18)
turn(2.91, 22, 2.6, obs, 0.25)
for i in range(44):
    a = i * tau / 44
    box("Flute", 22, 2.92 * cos(a), 2.92 * sin(a), 2.29, 0.54, 0.27, pt, 0.095, (a, 0, 0))
for x in [20.99, 23.03]:
    turn(3.08, x, 0.13, ch, 0.03)
turn(2.55, 23.3, 0.28, sil, 0.13)
turn(1.97, 23.47, 0.19, onyx, 0.08)
for i in [-1, 0, 1]:
    box("Monogram", 23.58, i * 0.68, 0, 0.115, 0.22, 2.4 - abs(i) * 0.83, ch, 0.048, (0.42, 0, 0))
# Articulated taper. The pitch changes with the radius of the bracelet.
for k, side in [(1, "Top"), (-1, "Bottom")]:
    path = [(21.54, -1.1), (26.87, -1.67)]
    path += [(26.8 + 25.8 * sin(i * pi / 15), -27.47 + 25.8 * cos(i * pi / 15)) for i in range(1, 16)]
    path += [(26.8 - i * 5.36, -53.27) for i in range(1, 6)]
    for i, (y, z) in enumerate(path):
        ang = -min(max(i - 1, 0), 15) * pi / 15
        width = 19.92 - min(i, 8) * 0.35
        g = group(
            "Bracelet" + side + str(i),
            -i * 0.45,
            0.09 + 0.24 * i / 22,
            y=k * (9 + i * 1.65),
            pivot=(0, k * y, z),
        )
        g.rotation_euler.x = k * ang
        d = 5.24 if i < 2 or i > 16 else 5.19
        box("Pin bed", 0, 0, -0.96, width - 0.48, d - 0.35, 1.4, gra, 0.25)
        for j in [-1, 1]:
            w = (width - 9.85) / 2
            box("Shoulder", j * (width - w) * 0.5, 0, 0.12, w, d, 3.43, pt, 0.4)
            box("Glint", j * 4.22, 0, 0.21, 1.32, d - 0.07, 3.66, sil, 0.31)
            box("Fillet", j * 3.47, 0, 0.24, 0.14, d - 0.57, 3.52, ch, 0.053)
        box("Centre link", 0, 0, 0.29, 6.72, d, 3.64, pt, 0.37)
        if i == 0:
            box("Fitted end", 0, -k * 2.39, -0.24, 19.78, 2.3, 3.5, pt, 0.32)
# Mainplate, chatons, train. The pitch circles of consecutive wheels are tangent.
group("Plate", -52, 0.066)
disk("Mainplate", 0, 0, 17.59, -2.89, 1.34, gra, 0.17, N)
ring("Rim", 15.84, 17.58, -1.08, 2.38, pt, 0.14)
for i in range(9 if not WEB else 3):
    r = 16 + i * 0.18
    ring("Turning", r, r + 0.062, 0.123, 0.029, obs, 0.008)
for i in range(18):
    a = tau * i / 18
    disk("Perlage", 13.79 * cos(a), 13.79 * sin(a), 1.87, -2.204, 0.05, gra, 0.015)
for i in range(9):
    arc("Satin ray", 0, 0, 0.8, 11.86, tau * i / 9, tau * (i + 0.33) / 9, -2.21, 0.06, ink, 0.01, 24)


def jewel(x, y, z, r=1):
    ring("Chaton", 0.51 * r, r, z + 0.045, 0.18, ch, 0.06, S, x, y)
    ring("Recess", 0.39 * r, 0.78 * r, z + 0.13, 0.116, onyx, 0.026, S, x, y)
    ring("Corundum", 0.18 * r, 0.69 * r, z + 0.18, 0.22, ruby, 0.092, S, x, y)
    disk("Pivot", x, y, 0.226 * r, z + 0.23, 0.112, sil, 0.052)


def spring(x, y, r, z, turns, m):
    points = []
    for i in range(turns * (28 if WEB else 80) + 1):
        a = i * tau / (28 if WEB else 80)
        rr = 0.77 + (r - 0.77) * a / (tau * turns)
        points.append((x + rr * cos(a), y + rr * sin(a)))
    # Flat ribbon
    v = []
    f = []
    for i, (u, vv) in enumerate(points):
        a = atan2(vv - y, u - x)
        for j, (d, h) in enumerate([(-0.036, -0.1), (0.036, -0.1), (0.036, 0.1), (-0.036, 0.1)]):
            v.append((u + d * cos(a), vv + d * sin(a), z + h))
            k = 4 * i
            if i:
                f.append((k - 4 + j, k - 4 + (j + 1) % 4, k + (j + 1) % 4, k + j))
    obj("Spiral", v, f, m, 0.009 if not WEB else 0)


wheels = []


def gear(teeth, prev=0, deg=0):
    i = len(wheels)
    r = teeth * 0.1
    if i:
        X, Y, R, T, phase, speed = wheels[prev]
        a = rad(deg)
        x = X + (R + r) * cos(a)
        y = Y + (R + r) * sin(a)
        ph = a + pi - ((phase - a) * T + pi) / teeth
        speed = -speed * T / teeth
    else:
        x = y = ph = 0
        speed = -0.51
    wheels.append((x, y, r, teeth, ph, speed))
    disk("Wheel bed", x, y, r + 0.16, -2.1, 0.16, obs, 0.045)
    ring("Racetrack", r - 0.32, r + 0.02, -1.99, 0.1, ch, 0.028, S, x, y)
    disk("Bush", x, y, 0.69, -1.4, 1.18, pt, 0.09)
    if i == 1:
        spring(x, y, 3.98, -1.77, 11, ch)


gear(30)
gear(51, 0, 157)
gear(37, 0, 13)
gear(27, 2, -69)
gear(36, 2, 111)
gear(22, 1, -101)
for i, (x, y, r, n, ph, speed) in enumerate(wheels):
    g = group("Gear" + str(i), -35 + i * 1.18, 0.118 + i * 0.012, speed, pivot=(x, y, 0))
    g.rotation_euler.z = ph
    metal = gold if i not in (3, 5) else pt
    v = []
    f = []
    # Profile symmetric about the tooth axis. Tip relief, taper and root clearance.
    profile = [
        (-0.5, -0.226),
        (-0.33, -0.226),
        (-0.266, -0.15),
        (-0.18, 0.103),
        (-0.114, 0.176),
        (0.114, 0.176),
        (0.18, 0.103),
        (0.266, -0.15),
        (0.33, -0.226),
    ]
    if WEB:
        profile = profile[1:3] + profile[4:6] + profile[7:]
    count = n * len(profile)
    for k in range(count):
        d, dh = profile[k % len(profile)]
        a = (k // len(profile) + d) * tau / n
        for j, (rr, z) in enumerate(
            [(r - 0.52, -0.96), (r + dh, -0.96), (r + dh, -0.42), (r - 0.52, -0.42)]
        ):
            v.append((rr * cos(a), rr * sin(a), z))
            l = k * 4
            t = (k + 1) % count * 4
            q = (j + 1) % 4
            f.append((l + j, t + j, t + q, l + q))
    obj("Wheel • %d teeth" % n, v, f, metal, 0.027 if not WEB else 0)
    ring("Polished edge", r - 0.535, r - 0.46, -0.418, 0.034, ch if metal == gold else sil, 0.011, S)
    disk("Hub", 0, 0, 0.92, -0.68, 0.46, metal, 0.06)
    for j in range(6):
        a = j * tau / 6
        prism(
            "Spoke",
            [
                (0.56, -0.27),
                (0.96, -0.16),
                (r - 0.85, -0.136),
                (r - 0.45, -0.29),
                (r - 0.45, 0.29),
                (r - 0.85, 0.136),
                (0.96, 0.16),
                (0.56, 0.27),
            ],
            0.35,
            metal,
            0.036,
            (0, 0, -0.69),
            a,
        )
    ring("Hub shoulder", 0.32, 0.81, -0.37, 0.22, ch, 0.04, S)
    disk("Axis", 0, 0, 0.37, -0.34, 1.83, sil, 0.05)
    if i in (0, 1, 2, 4):
        for j in range(14):
            polar("Pinion", tau * j / 14, 0.56, -0.024, 0.126, 0.32, 0.49, pt, 0.038)
        ring("Pinion core", 0.29, 0.56, -0.06, 0.54, pt, 0.04, S)
# Balance on a lower independent axis
group("Balance", -27, 0.18, 0, pivot=(0, -8.71, 0))
ring("Balance rim", 4.53, 5.08, -0.48, 0.76, gold, 0.148)
ring("Finish", 4.61, 4.96, -0.083, 0.065, ch, 0.02)
for i in range(3):
    polar("Balance spoke", i * tau / 3, 2.42, -0.49, 0.42, 4.51, 0.36, ch, 0.068)
for i in range(12):
    a = i * tau / 12
    disk("Timing weight", 4.61 * cos(a), 4.61 * sin(a), 0.24, -0.028, 0.24, sil, 0.046, 16)
disk("Roller", 0, 0, 0.72, -0.71, 1.14, obs, 0.06)
disk("Staff", 0, 0, 0.32, -0.37, 2.21, sil, 0.04)
spring(0, 0, 4, 0.02, 10, pt)
group("Bridge", -15, 0.218)
ring("Outer bridge", 15.45, 17.59, 0.59, 0.9, gra, 0.097)


# Open, tapered yoke with mirror bevel and a satin inset
def bridge(x, y, X, Y, w, m=gra):
    a = atan2(Y - y, X - x)
    l = math.hypot(X - x, Y - y)
    for factor, z, h, metal in [(1, 0.79, 0.78, sil), (0.89, 1.19, 0.114, m)]:
        k = w * factor
        points = [
            (-0.02, -k),
            (0.15 * l, -0.85 * k),
            (0.65 * l, -0.43 * k),
            (0.9 * l, -0.47 * k),
            (l, -0.6 * k),
            (l, 0.6 * k),
            (0.9 * l, 0.47 * k),
            (0.65 * l, 0.43 * k),
            (0.15 * l, 0.85 * k),
            (-0.02, k),
        ]
        prism("Flying bridge", points, h, metal, 0.082 if h > 0.3 else 0.038, (x, y, z), a)


screws = [
    (-13.92, 6.42),
    (-13.68, -6.79),
    (13.69, 6.48),
    (13.34, -7.77),
    (0, 14.55),
    (-9.78, -11.63),
    (9.78, -11.63),
]
for i, (x, y, r, n, ph, speed) in enumerate(wheels):
    if i:
        u, vv = screws[{1: 0, 2: 2, 3: 3, 4: 4, 5: 1}[i]]
        bridge(u, vv, x, y, 1.94)
        disk("Bearing seat", x, y, 1.18, 0.845, 0.87, gra, 0.156)
        jewel(x, y, 1.25, 0.95)
bridge(-9.78, -11.63, 0, -8.71, 1.84, obs)
bridge(9.78, -11.63, 0, -8.71, 1.84, obs)
disk("Balance seat", 0, -8.71, 1.45, 0.84, 0.91, sil, 0.148)
jewel(0, -8.71, 1.29, 1.25)
for i, (x, y) in enumerate(screws):
    disk("Foot", x, y, 1.6, 0.781, 0.97, gra, 0.14)
    ring("Bushing", 0.83, 1.12, 1.284, 0.095, ch, 0.036, S, x, y)
    disk("Socket", x, y, 0.88, 1.26, 0.09, onyx, 0.039)
    group("Screw" + str(i), -8 + i * 0.87, 0.24 + i * 0.013, pivot=(x, y, 0)).rotation_euler.z = (
        i * 2.35 + 0.25
    )
    disk("Thread", 0, 0, 0.46, 0.54, 1.57, pt, 0.044)
    if not WEB:
        for j in range(10):
            ring("Turn", 0.425, 0.54, -0.22 + 0.14 * j, 0.095, sil, 0.043, 28)
    disk("Slotted head", 0, 0, 0.806, 1.365, 0.174, obs, 0.036)
    for side in (-1, 1):
        prism(
            "Polished cap",
            [(0.795 * cos(pi * j / 32), side * 0.795 * sin(pi * j / 32)) for j in range(2, 31)],
            0.128,
            sil,
            0.04,
            (0, 0, 1.495),
        )
    parent = groups["Bridge"][0]
# Floating black chapter ring and name cartouche
group("Dial", 12, 0.144)
ring("Dial", 12.22, 17.19, 1.81, 0.42, ink, 0.09)
ring("Rail", 12.04, 12.27, 1.984, 0.22, ch, 0.054)
ring("Outer rail", 16.81, 17.11, 2.08, 0.22, sil, 0.034)
ring("Sector", 15.41, 15.48, 2.034, 0.038, ch, 0.009)
for i in range(120):
    a = tau * i / 120
    if WEB and i % 2:
        continue
    polar(
        "Scale",
        a,
        16.14,
        2.06,
        0.162 if not i % 10 else 0.084 if not i % 2 else 0.046,
        1 if not i % 10 else 0.67 if not i % 2 else 0.28,
        0.072,
        white if not i % 2 else pt,
        0.012,
    )
for i in range(12):
    a = i * tau / 12
    for j in [-0.043, 0.043] if i == 3 else [0]:
        alpha = a + j
        prism(
            "Index",
            [(11.81, -0.32), (15.1, -0.595), (15.1, 0.595), (11.81, 0.32)],
            0.49,
            ch,
            0.114,
            (0, 0, 2.282),
            alpha,
        )
        polar("Ivory", alpha, 13.56, 2.523, 0.425, 2.43, 0.052, white, 0.019)
# Crescent silhouette evokes the curve of the balance
for r, z, h, m in [(5.44, 1.804, 0.242, ch), (5.59, 1.977, 0.21, ink)]:
    arc("Cartouche", 0, 0, r, 12.33, rad(49), rad(131), z, h, m, 0.07, 84)
lettering("TEMPO", 0, 8.77, 2.142, 8.45, white)
for i in [-1, 0, 1]:
    box("Mark", i * 0.36, 10.706, 2.12, 0.117, 1 - abs(i) * 0.348, 0.107, ch, 0.024, -0.386)
# Hour and minute hands are separate, with raised luminous inlays and a tapered tail
for name, length, w, angle, z, zz in [
    ("Hour", 10.7, 0.812, 54.8, 2.826, 18),
    ("Minute", 14.38, 0.627, -61.8, 3.231, 25),
]:
    group(name, zz, 0.101 if name == "Hour" else 0.082).rotation_euler.z = rad(angle)
    prism(
        "Lance",
        [
            (-w * 0.54, -1.66),
            (-w, 2.6),
            (-w * 0.71, length - 1.6),
            (0, length),
            (w * 0.71, length - 1.6),
            (w, 2.6),
            (w * 0.54, -1.66),
        ],
        0.272,
        ch,
        0.085,
        (0, 0, z),
    )
    prism(
        "Lume",
        [
            (-w * 0.48, 2.18),
            (-w * 0.34, length - 1.54),
            (0, length - 0.92),
            (w * 0.34, length - 1.54),
            (w * 0.48, 2.18),
        ],
        0.052,
        white,
        0.017,
        (0, 0, z + 0.147),
    )
    disk("Collet", 0, 0, w + 0.54, z, 0.32, obs, 0.052)
    ring("Collar", w + 0.31, w + 0.5, z + 0.155, 0.076, ch, 0.024, S)
group("Second", 31, 0.072, -tau / 60).rotation_euler.z = rad(-132)
prism(
    "Sweep",
    [(-0.139, -3.75), (-0.048, 15.98), (0.048, 15.98), (0.139, -3.75)],
    0.124,
    gold,
    0.034,
    (0, 0, 3.626),
)
ring("Counterbalance", 0.47, 0.74, 3.626, 0.182, ch, 0.044, S, 0, -3.92)
disk("Cabochon", 0, 0, 0.78, 3.667, 0.236, ch, 0.083)
disk("Polished pin", 0, 0, 0.44, 3.795, 0.142, obs, 0.056)
disk("Jewel", 0, 0, 0.261, 3.866, 0.084, ruby, 0.038)
group("Cannon", 2, 0.12)
disk("Cannon pinion", 0, 0, 0.54, 1.637, 2.111, sil, 0.052)
if WEB:
    exec((ROOT / "studio/web.py").read_text())
else:
    exec((ROOT / "studio/film.py").read_text())
