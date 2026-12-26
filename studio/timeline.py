"""One continuous mechanical clock with an independent editorial camera."""

base = {key: g.rotation_euler.copy() for key, (g, p) in groups.items()}
front = {"Crystal", "Bezel", "Dial", "Second", "Hour", "Minute", "Cannon"}
tops = {"Crystal", "Bezel"}


def smooth(t, a, b):
    f = min(1, max(0, (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


def blend(a, b, f):
    return a + (b - a) * f


def tween(a, b, f):
    vals = [blend(u, v, f) for u, v in zip(a, b)]
    shoot(vals[:3], *vals[3:])


def pose(t):
    # Pre-assembly inserts are isolated cutaways of the train, the bridge and the hand stack.
    excluded = front if t < 13 or 23 <= t < 28 else tops if 28 <= t < 30 else set()
    for key, (g, p) in groups.items():
        g.hide_render = key in excluded
        g.rotation_euler = base[key]
        spin = g["spin"]
        if key.startswith("Gear"):
            g.rotation_euler.z += spin * (t * 0.97 + 0.08 * sin(1.38 * t))
        if key == "Balance":
            g.rotation_euler.z = 0.71 * sin(t * 6 * pi)
        if key == "Second":
            beats = max(0, (t - 37.25) * 6 + 0.26)
            g.rotation_euler.z += spin * (int(beats) + smooth(beats % 1, 0, 0.39)) / 6
        if key in ["Minute", "Hour"]:
            g.rotation_euler.z -= tau * max(0, t - 37.25) / (3600 if key == "Minute" else 43200)
        end = {
            "Back": 31.8,
            "Plate": 32.22,
            "Case": 31.8,
            "Bridge": 33.63,
            "Cannon": 33.9,
            "Crown": 34.1,
            "Dial": 34.45,
            "Hour": 35,
            "Minute": 35.32,
            "Second": 35.65,
            "Crystal": 36.75,
            "Bezel": 36.21,
        }.get(key)
        if key.startswith("Bracelet"):
            end = 33.2 + g["order"] * 4.2
        if key.startswith("Gear") or key == "Balance":
            end = 33.2
        if key.startswith("Screw"):
            end = 33.92 + g["order"] * 0.87
        lag = g["order"]
        lift = smooth(t, 13 + lag * 8.6, 18.55 + lag * 8.6)
        drop = smooth(t, max(30, end - 3.68), end)
        k = lift * (1 - drop) if 13 <= t < 23 or t >= 30 else 0
        g.location = p + Vector((g["dx"], g["dy"], g["dz"])) * k
        if key.startswith("Screw"):
            g.rotation_euler.z += k * 3 * pi
        if key == "Crown":
            g.rotation_euler.x += k * 4.75
        if 23 <= t < 26 and key == "Gear0":
            g.location.z += 2.25 * (1 - smooth(t, 23.12, 25.25))
        if 26 <= t < 28 and key == "Screw0":
            f = 1 - smooth(t, 26.06, 27.65)
            g.location.z += 1.36 * f
            g.rotation_euler.z += tau * f * 1.52
        if 28 <= t < 30 and key == "Second":
            g.location.z += 1.62 * (1 - smooth(t, 28, 29.45))
            g.rotation_euler.z += 0.59 * (1 - smooth(t, 28, 29.45))
    lights.default_value = 0.26 * sin(0.579 * t - 0.81)
    wall.default_value = 1
    # Camera points are [focus XYZ, gate width, yaw, pitch, roll, negative space, aperture, focal length].
    if t < 5:
        tween(
            (-4.03, 1.52, -0.45, 12.4, 31, 56, -31, 0, 23, 61),
            (-2.81, 1.21, -0.54, 4.7, 7, 31, -12, 0, 37, 59),
            0.42 * t / 5 + 0.58 * (t / 5) ** 2,
        )
    elif t < 13:
        f = (t - 5) / 8
        tween(
            (-3.05, 1.48, -0.48, 10, -10, 49, -29, 0, 28, 58),
            (0.04, -8.71, 0.96, 20, 36, 39, 14, 0, 24, 64),
            0.25 * f + 0.75 * smooth(f, 0, 1),
        )
    elif t < 23:
        f = (t - 13) / 10
        u = smooth(f, 0, 1)
        tween(
            (0, -4, 1, 39, 19, 25, 11, 0, 18, 82),
            (0, 0, -6, 165, 70, 8, -15, 0.025, 32, 115),
            0.14 * f + 0.86 * smooth(f, 0, 0.79),
        )
        # Keep the array slightly in motion at full extension
        lights.default_value = 0.58 - 0.9 * u
    elif t < 26:
        f = (t - 23) / 3
        tween(
            (-2.54, 1.39, 0.45, 13, -41, 52, -22, 0, 21, 59),
            (-2.81, 1.09, -0.46, 8.2, -17, 40, -41, 0, 28, 54),
            f,
        )
    elif t < 28:
        f = (t - 26) / 2
        tween(
            (-13.91, 6.42, 2.77, 7.1, 35, -27, 25, 0, 30, 66),
            (-13.92, 6.42, 1.5, 5.56, 13, -24, 42, 0, 39, 64),
            f,
        )
    elif t < 30:
        f = (t - 28) / 2
        tween((0, 0, 5.32, 10, -33, 58, 14, 0, 24, 60), (0, 0, 3.8, 13, -12, 49, 32, 0, 24, 63), f)
    elif t < 39:
        f = (min(t, 37.25) - 30) / 7.25
        # The orbit meets the dial as the watch closes.
        u = 0.1 * f + 0.9 * smooth(f, 0.03, 1)
        tween((0, 0, -6, 166, 73, 6, -16, 0.025, 32, 112), (0, 0, 2, 58, 18, 20, 19, 0, 14, 81), u)
        # Settle following the crystal and open negative space for the title.
        if t >= 37.25:
            tween(
                (0, 0, 2, 58, 18, 20, 19, 0, 14, 81),
                (0, 0, 2, 76, 19, 19, 19, 0.154, 13, 83),
                smooth(t, 37.25, 39),
            )
            lights.default_value = blend(lights.default_value, -0.12, smooth(t, 37.25, 39))
        camera.location += camera.rotation_quaternion @ Vector((0, 0, -4 * sin(pi * f) ** 2))
        lens.dof.focus_distance -= 4 * sin(pi * f) ** 2
    else:
        f = (t - 39) / 6
        tween(
            (0, 0, 2, 76, 19, 19, 19, 0.154, 13, 83),
            (0, 0, 2, 94, 29, 12, 16, 0.174, 17, 88),
            0.51 * f + 0.49 * smooth(f, 0, 1),
        )
        lights.default_value = -0.12 + 0.46 * f


def apply(t):
    pose(t)
    # Blender doesn't propagate hide_render from an Empty.
    for key, (g, p) in groups.items():
        for c in children[key]:
            if c.hide_render != g.hide_render:
                c.hide_render = g.hide_render


children = {key: list(g.children) for key, (g, p) in groups.items()}
if argv[0] == "save":
    sc.render.filepath = "//frames/"
    for i in range(FRAME_COUNT):
        apply(i / FPS)
        for key, (g, p) in groups.items():
            for prop in ["location", "rotation_euler"]:
                g.keyframe_insert(prop, frame=i)
            if i == 0 or i // FPS in (13, 23, 28, 30) and i % FPS == 0:
                for c in children[key]:
                    c.keyframe_insert("hide_render", frame=i)
        for o, props in [
            (camera, ["location", "rotation_quaternion"]),
            (lens, ["shift_x", "lens"]),
            (lens.dof, ["focus_distance", "aperture_fstop"]),
            (lights, ["default_value"]),
        ]:
            for prop in props:
                o.keyframe_insert(prop, frame=i)
    sc.frame_set(42 * FPS)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "build/tempo.blend"), compress=True)
elif argv[0] == "stills":
    for name in argv[1:]:
        apply({"hero": 43, "portrait": 42, "macro": 7, "detail": 11, "assembly": 21}[name])
        if name == "hero":
            hero()
            lights.default_value = -0.035
        if name == "macro":
            shoot((-3.05, 1.6, -0.52), 13, -13, 48, -34, 0, 34, 58)
            lights.default_value = 0
        if name == "detail":
            shoot((0, -8.71, 0.7), 17, 29, 44, 21, 0, 24, 67)
            lights.default_value = 0
        if name == "portrait":
            sc.render.resolution_y = sc.render.resolution_x * 4 // 3
            shoot((0, 0, 2), 72, 21, 16, 14, 0, 15, 84)
        else:
            sc.render.resolution_y = sc.render.resolution_x * 9 // 16
        render("build/" + name + ".jpg")
elif argv[0] == "plates":
    for i in range(int(argv[1]), int(argv[2])):
        apply(i / FPS)
        render("film/public/frames/%04d.jpg" % i)
elif argv[0] == "metal":
    exec((ROOT / "studio/cache.py").read_text())
else:
    for t in argv:
        apply(float(t))
        render("build/t" + t + ".jpg")
