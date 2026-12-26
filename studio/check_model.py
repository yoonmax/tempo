"""Run inside Blender against the packed release, with --python-exit-code 1."""

import bpy
import math
from math import hypot, atan2, pi, tau

scene = bpy.context.scene
parts = {ob.name: ob for ob in scene.objects if ob.type == "EMPTY"}
print("Scene", len(scene.objects), "objects,", len(parts), "animated assemblies")
assert len(parts) == 70
assert scene.render.fps == 60 and scene.render.fps_base == 1 and scene.frame_end == 2699
assert (scene.render.resolution_x, scene.render.resolution_y) == (3840, 2160)
assert all(f.packed_file for f in bpy.data.fonts if f.filepath and f.filepath != "<builtin>")
assert bpy.data.images["Atrium"].packed_file
teeth = (30, 51, 37, 27, 36, 22)
edges = ((0, 1), (0, 2), (2, 3), (2, 4), (1, 5))
train = [parts["Gear%d" % i] for i in range(len(teeth))]


def snap(i):
    scene.frame_set(i)
    for a, b in edges:
        p, q = train[a], train[b]
        u, v = teeth[a], teeth[b]
        dv = q.location - p.location
        angle = atan2(dv.y, dv.x)
        assert abs(hypot(dv.x, dv.y) - 0.1 * (u + v)) < 0.00001
        assert abs(p["spin"] * u + q["spin"] * v) < 0.00001
        phase = (p.rotation_euler.z - angle) * u + (q.rotation_euler.z - angle - pi) * v
        assert abs(phase % tau - pi) < 0.0004, (i, a, b, phase % tau)
    for name in ("Hour", "Minute", "Second"):
        p = parts[name].location
        assert abs(p.x) + abs(p.y) < 0.00001
    for ob in parts.values():
        assert all(abs(n - 1) < 0.0001 for n in ob.scale)
    hidden = i < 780 or 1380 <= i < 1800
    assert all(c.hide_render == hidden for c in parts["Crystal"].children)
    if i in (0, 779, 780, 1325, 1380, 1560, 1680, 1800, 2205, 2235, 2340, 2699):
        print(
            "Frame",
            i,
            "crystal offset",
            round(parts["Crystal"].location.z, 3),
            "focus",
            round(scene.camera.data.dof.focus_distance, 3),
            "lens",
            scene.camera.data.lens,
        )


for i in sorted(
    set(range(0, 2700, 60))
    | {
        779,
        780,
        1325,
        1379,
        1380,
        1515,
        1560,
        1659,
        1679,
        1680,
        1767,
        1799,
        1800,
        2050,
        2205,
        2232,
        2235,
        2340,
        2699,
    }
):
    snap(i)
    if i == 1325:
        assert parts["Crystal"].location.z > 53 and parts["Back"].location.z < -63
    if i == 2232:
        before = parts["Second"].rotation_euler.z
    if i == 2699:
        assert abs(parts["Second"].rotation_euler.z - before + tau * 7.7 / 60) < 0.02
        for ob in parts.values():
            if not ob.name.startswith("Bracelet"):
                assert abs(ob.location.z) < 0.0001
print("Pitch, phase, speed, scale, hand pivots, visibility, assembly stops and packed assets passed.")
