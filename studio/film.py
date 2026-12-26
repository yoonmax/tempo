"""Generate floating soft boxes and architectural gobos, rig the camera and animate."""

sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
try:
    pref.compute_device_type = os.getenv("GPU", "METAL")
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = dev.type != "CPU"
    if any(d.use for d in pref.devices):
        sc.cycles.device = "GPU"
except TypeError:
    pass
sc.render.use_persistent_data = True
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = False
sc.cycles.samples = int(os.getenv("SPP", "6"))
sc.cycles.max_bounces = 5
sc.cycles.glossy_bounces = 3
sc.cycles.transmission_bounces = 4
sc.cycles.diffuse_bounces = 1
sc.cycles.transparent_max_bounces = 6
sc.cycles.sample_clamp_indirect = 4
sc.cycles.use_animated_seed = False
FPS = 60
FRAME_COUNT = 45 * FPS
sc.render.fps = FPS
sc.render.fps_base = 1.0
sc.frame_start = 0
sc.frame_end = FRAME_COUNT - 1
sc.render.resolution_percentage = 100
sc.render.resolution_x = int(os.getenv("W", "960"))
sc.render.resolution_y = sc.render.resolution_x * 9 // 16
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 98
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.44


# Painted with analytic lights in linear float space, encoded into the blend.
def environment():
    w = 2048
    h = w // 2
    lon, lat = np.meshgrid(np.linspace(-pi, pi, w, dtype="f"), np.linspace(-pi / 2, pi / 2, h, dtype="f"))
    X = np.cos(lat) * np.cos(lon)
    Y = -np.cos(lat) * np.sin(lon)
    Z = np.sin(lat)
    rgb = np.zeros((h, w, 4), "f")
    rgb[:, :, :3] = 0.014
    rgb[:, :, 3] = 1

    def panel(az, el, wd, ht, energy, color=(1, 1, 1), tilt=0, feather=0.018):
        a, b, r = map(rad, (az, el, tilt))
        xx = -X * sin(a) + Y * cos(a)
        yy = Z * cos(b) - (X * cos(a) + Y * sin(a)) * sin(b)
        zz = Z * sin(b) + (X * cos(a) + Y * sin(a)) * cos(b)
        u = abs(xx * cos(r) + yy * sin(r)) / max(0.001, math.tan(rad(wd / 2)))
        v = abs(yy * cos(r) - xx * sin(r)) / max(0.001, math.tan(rad(ht / 2)))
        bright = np.clip((zz - np.maximum(u, v)) / feather, 0, 1) * energy
        for j, c in enumerate(color):
            rgb[:, :, j] += bright * c

    cool = (0.76, 0.862, 1)
    warm = (1, 0.68, 0.39)
    panel(142, 46, 74, 45, 2.1, cool, -33, 0.51)
    panel(175, 4, 9, 92, 3.8, cool)
    panel(47, 22, 12, 110, 7.2, warm, -13, 0.21)
    panel(24, 18, 3, 118, 2.4)
    panel(-61, 48, 55, 18, 1.65, (1, 0.91, 0.8), 29, 0.47)
    panel(-113, 17, 46, 4, 4, cool, -12)
    panel(-141, -29, 46, 67, 1.3, cool, 25, 0.5)
    panel(80, -10, 86, 11, 3.4, (1, 0.91, 0.76), 3)
    panel(85, 76, 101, 44, 0.44, (1, 0.96, 0.89), 56, 0.8)
    panel(-28, -48, 42, 74, 3.35, (1, 0.87, 0.71), -17, 0.4)
    panel(148, -56, 64, 2, 6)
    im = bpy.data.images.new("Atrium", w, h, float_buffer=True)
    im.pixels.foreach_set(rgb.ravel())
    im.pack()
    world = bpy.data.worlds.new("Atrium")
    sc.world = world
    world.use_nodes = True
    nd = world.node_tree.nodes
    link = world.node_tree.links.new

    def node(t, x, y):
        q = nd.new("ShaderNode" + t)
        q.location = (x, y)
        return q

    bg = nd["Background"]
    bg.location = (-100, 340)
    tex = node("TexEnvironment", -430, 340)
    tex.image = im
    uv = node("TexCoord", -1200, 100)
    rot = node("VectorRotate", -820, 360)
    rot.rotation_type = "Z_AXIS"
    link(uv.outputs["Generated"], rot.inputs[0])
    link(rot.outputs[0], tex.inputs[0])
    link(tex.outputs[0], bg.inputs[0])
    # Camera-only sloping ribs
    dp = node("VectorMath", -960, -50)
    dp.operation = "DOT_PRODUCT"
    dp.inputs[1].default_value = (1, -0.28, 0)
    link(uv.outputs["Window"], dp.inputs[0])
    ramp = node("ValToRGB", -680, -60)
    el = ramp.color_ramp.elements
    el.remove(el[1])
    for i, (u, l) in enumerate(
        [
            (0, 0.0014),
            (0.28, 0.002),
            (0.425, 0.012),
            (0.479, 0.04),
            (0.483, 0.011),
            (0.72, 0.003),
            (0.775, 0.006),
            (0.779, 0.014),
            (0.94, 0.001),
        ]
    ):
        k = el.new(u) if i else el[0]
        k.color = (l, l * 0.965, l * 0.918, 1)
    link(dp.outputs[1], ramp.inputs[0])
    wall = node("Background", -260, -55)
    link(ramp.outputs[0], wall.inputs[0])
    mix = node("MixShader", 170, 130)
    ray = node("LightPath", -235, 750)
    link(ray.outputs[0], mix.inputs[0])
    link(bg.outputs[0], mix.inputs[1])
    link(wall.outputs[0], mix.inputs[2])
    nd["World Output"].location = (490, 130)
    link(mix.outputs[0], nd["World Output"].inputs[0])
    return rot.inputs["Angle"], wall.inputs[1]


lights, wall = environment()
lens = bpy.data.cameras.new("Macro")
camera = bpy.data.objects.new("Dolly", lens)
sc.collection.objects.link(camera)
sc.camera = camera
lens.clip_start = 0.08
lens.clip_end = 1600
lens.dof.use_dof = True
lens.dof.aperture_blades = 9


def shoot(aim, width, yaw, pitch, roll, shift=0, fstop=5, l=75):
    lens.lens = l
    lens.shift_x = -shift
    q = Euler((rad(pitch), rad(yaw), 0), "XYZ").to_quaternion() @ Euler((0, 0, rad(roll))).to_quaternion()
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = q
    dist = width * l / 36
    camera.location = Vector(aim) + q @ Vector((0, 0, dist))
    lens.dof.focus_distance = dist
    lens.dof.aperture_fstop = fstop / 310


def hero():
    shoot((0, 0, 2), 84, 26, 15, 19, 0.17, 12, 82)


def render(file):
    sc.render.filepath = str(ROOT / file)
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    print("Wrote", file, round(time.monotonic() - start, 3), flush=True)


if not argv:
    hero()
    render("build/b1.jpg")
    for key in ["Crystal", "Dial", "Second", "Hour", "Minute", "Cannon"]:
        for ob in groups[key][0].children:
            ob.hide_render = True
    shoot((-3.05, 1.6, -0.52), 13, -13, 48, -34, 0, 34, 58)
    render("build/b2.jpg")
    shoot((0, -8.71, 0.7), 17, 29, 44, 21, 0, 24, 67)
    render("build/b3.jpg")
else:
    exec((ROOT / "studio/timeline.py").read_text())
