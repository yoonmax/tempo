"""Bake the evaluated Blender mesh and transform stream for the Metal film renderer."""

import struct

bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
pieces = []
clear = []
materials = list(bpy.data.materials)
for i, (key, (g, p)) in enumerate(groups.items()):
    for child in children[key]:
        ob = child.evaluated_get(deps)
        mesh = ob.to_mesh()
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        if count:

            def data(src, attr, n=3, dtype="f"):
                a = np.empty((len(src), n), dtype)
                src.foreach_get(attr, a.ravel())
                return a

            indices = data(mesh.loop_triangles, "loops", 3, "i").ravel()
            ids = data(mesh.loops, "vertex_index", 1, "i").ravel()[indices]
            tr = np.array(ob.matrix_local, dtype="f")
            xyz = data(mesh.vertices, "co")[ids] @ tr[:3, :3].T + tr[:3, 3]
            nor = data(mesh.corner_normals, "vector")[indices] @ np.linalg.inv(tr[:3, :3])
            nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 0.0001)
            mi = np.array([materials.index(m.original) for m in mesh.materials], dtype="f")
            mids = mi[data(mesh.loop_triangles, "material_index", 1, "i").ravel()].repeat(3)
            out = np.c_[xyz, np.full(len(xyz), i, "f"), nor, mids]
            (clear if mesh.materials[0].original == glass else pieces).append(out)
        ob.to_mesh_clear()
with open("build/watch.bin", "wb") as file:
    file.write(
        struct.pack("4I", sum(map(len, pieces)), sum(map(len, clear)), len(groups), len(materials))
    )
    for m in materials:
        file.write(
            struct.pack(
                "8f",
                *m.diffuse_color[:3],
                m.roughness,
                m.metallic,
                float(m.name.startswith("Sapphire")),
                float(m == ruby),
                float(m in (pt, gra, gold, ink)),
            )
        )
    for part in pieces + clear:
        part.tofile(file)
    for i in range(1080):
        pose(i / 24)

        def matrix(o):
            M = o.matrix_basis.copy()
            if o.hide_render:
                M[2][3] = -3000
            return np.array(M, "f").T.copy()

        matrix(camera).tofile(file)
        file.write(
            struct.pack(
                "8f",
                lens.lens / 18,
                -2 * lens.shift_x,
                lens.dof.focus_distance,
                lens.dof.aperture_fstop,
                lights.default_value,
                i / 24,
                0,
                0,
            )
        )
        for g, p in groups.values():
            matrix(g).tofile(file)
    print("metal cache", file.tell())
