"""Consolidate meshes under each pivot, keeping the animation contract in glTF extras."""

bpy.ops.object.select_all(action="DESELECT")
for o in sc.objects:
    if o.type in ("MESH", "FONT"):
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
bpy.ops.object.convert(target="MESH")
bpy.ops.object.select_all(action="DESELECT")
for name, (g, p) in groups.items():
    kids = list(g.children)
    for o in kids:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kids[0]
    if len(kids) > 1:
        bpy.ops.object.join()
    kids[0].name = "Pieces_" + name
    kids[0].select_set(False)
bpy.ops.export_scene.gltf(
    filepath=str(ROOT / "build/watch.glb"),
    export_format="GLB",
    export_animations=False,
    export_extras=True,
    export_yup=False,
    export_texcoords=False,
    export_tangents=False,
    export_cameras=False,
    export_lights=False,
)
