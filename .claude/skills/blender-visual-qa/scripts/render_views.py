"""Render a model from a frozen camera rig, headless.

  python render_views.py MODEL OUT_DIR --rig RIG.json [--holdout] [--clay]

MODEL: .blend .glb .gltf .obj .stl .ply .fbx, or a .py that builds the scene.
The rig is fitted to the model on first use, saved, and never refitted: a camera
that refits every round would hide scale and position errors.

Per view: NAME.png (RGBA) and NAME.npz (depth, world xyz, object index).
Plus meta.json (rig hash, mesh checks).
"""
import argparse, hashlib, json, math, os, runpy, sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# azimuth 0 = front (camera on -Y, Blender convention); 90 = camera on +X
VIEWS = {"front": (0, 0), "q45": (45, 0), "side": (90, 0), "back": (180, 0)}
HOLDOUT = {"h_low": (-30, -20), "h_backq": (145, 15), "h_top": (-110, 40)}


def load(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext == ".py":
        runpy.run_path(path, run_name="__main__")
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext in (".obj", ".stl", ".ply"):
        getattr(bpy.ops.wm, ext[1:] + "_import")(filepath=path)
    else:
        sys.exit(f"unsupported model type: {ext}")


def visible():
    kinds = {"MESH", "CURVE", "CURVES", "SURFACE", "META", "FONT"}
    vl = bpy.context.view_layer.objects
    return [o for o in vl if o.type in kinds and not o.hide_render]


def fit_rig(objs, res):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.evaluated_get(dg).bound_box]
    lo = Vector(map(min, zip(*pts)))
    hi = Vector(map(max, zip(*pts)))
    return {"center": list((lo + hi) / 2), "span": (hi - lo).length * 1.1, "res": res,
            "lens_mm": None,  # null = orthographic; set mm to match a perspective reference
            "views": VIEWS, "holdout": HOLDOUT}


def camera_matrix(rig, az, el, dist):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    return Matrix.Translation(Vector(rig["center"]) + d * dist) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()


def raycast(cam, rig, names):
    """Depth, position and object maps. Rays instead of render passes: no compositor, no GPU."""
    n, span = rig["res"], rig["span"]
    dg = bpy.context.evaluated_depsgraph_get()
    m, rot = cam.matrix_world, cam.matrix_world.to_3x3()
    depth = np.full((n, n), np.nan, np.float32)
    xyz = np.full((n, n, 3), np.nan, np.float32)
    idx = np.full((n, n), -1, np.int16)
    persp = rig["lens_mm"]
    for y in range(n):
        v = 0.5 - (y + 0.5) / n
        for x in range(n):
            u = (x + 0.5) / n - 0.5
            if persp:
                o, d = m.translation, (rot @ Vector((u * 36 / persp, v * 36 / persp, -1))).normalized()
            else:
                o, d = m @ Vector((u * span, v * span, 0)), rot @ Vector((0, 0, -1))
            hit, loc, _, _, ob, _ = bpy.context.scene.ray_cast(dg, o, d)
            if hit:
                depth[y, x] = (loc - o).length
                xyz[y, x] = loc
                idx[y, x] = names.get(ob.name, -1)
    return depth, xyz, idx


def mesh_checks(objs):
    """Interpenetration and open edges come from geometry; pixels cannot show them reliably."""
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    trees, open_edges = {}, {}
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        if me is None:
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        trees[o.name] = BVHTree.FromBMesh(bm)
        n = sum(1 for e in bm.edges if not e.is_manifold)
        if n:
            open_edges[o.name] = n
        bm.free()
        ev.to_mesh_clear()
    ks = sorted(trees)
    inter = {}
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            n = len(trees[a].overlap(trees[b]))
            if n:
                inter[f"{a} x {b}"] = n
    return {"intersections": inter, "open_edges": open_edges}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("out")
    p.add_argument("--rig", required=True)
    p.add_argument("--holdout", action="store_true", help="final acceptance views, different light")
    p.add_argument("--clay", action="store_true", help="ignore materials, judge shape only")
    p.add_argument("--res", type=int, default=512, help="only used when the rig is created")
    p.add_argument("--samples", type=int, default=16)
    a = p.parse_args(argv)

    load(os.path.abspath(a.model))
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    objs = visible()
    if not objs:
        sys.exit("no renderable geometry in " + a.model)
    for o in sc.objects:
        if o.type == "LIGHT":
            o.hide_render = True
        if o.hide_render:
            o.hide_viewport = True  # ray_cast follows viewport visibility

    if os.path.exists(a.rig):
        rig = json.load(open(a.rig))
    else:
        rig = fit_rig(objs, a.res)
        os.makedirs(os.path.dirname(os.path.abspath(a.rig)), exist_ok=True)
        json.dump(rig, open(a.rig, "w"), indent=1)
        print("rig created and frozen:", a.rig)
    os.makedirs(a.out, exist_ok=True)

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.seed = 0
    sc.render.resolution_x = sc.render.resolution_y = rig["res"]
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.use_compositing = sc.render.use_sequencer = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0
    world = bpy.data.worlds.new("qa")
    world.color = (0.35, 0.35, 0.35)
    sc.world = world
    if a.clay:
        clay = bpy.data.materials.new("qa_clay")
        clay.diffuse_color = (0.7, 0.7, 0.7, 1)
        bpy.context.view_layer.material_override = clay

    cam = bpy.data.objects.new("qa_cam", bpy.data.cameras.new("qa_cam"))
    sun = bpy.data.objects.new("qa_sun", bpy.data.lights.new("qa_sun", "SUN"))
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sun.data.energy = 2.5
    sc.camera = cam
    dist = rig["span"] * 2
    if rig["lens_mm"]:
        cam.data.lens, cam.data.sensor_width = rig["lens_mm"], 36
        dist = rig["span"] * rig["lens_mm"] / 36
    else:
        cam.data.type, cam.data.ortho_scale = "ORTHO", rig["span"]
    cam.data.clip_start, cam.data.clip_end = dist / 1000, dist * 10

    names = {o.name: i for i, o in enumerate(objs)}
    views = rig["holdout"] if a.holdout else rig["views"]
    for name, (az, el) in views.items():
        cam.matrix_world = camera_matrix(rig, az, el, dist)
        # light follows the camera so every view is equally readable; holdout lights the other side
        sun.matrix_world = camera_matrix(rig, az + (55 if a.holdout else -35), el + (15 if a.holdout else 40), dist)
        bpy.context.view_layer.update()
        depth, xyz, idx = raycast(cam, rig, names)
        np.savez_compressed(os.path.join(a.out, name + ".npz"), depth=depth, xyz=xyz, idx=idx)
        sc.render.filepath = os.path.abspath(os.path.join(a.out, name + ".png"))
        bpy.ops.render.render(write_still=True)

    meta = {"model": os.path.basename(a.model), "views": list(views), "objects": list(names), "span": rig["span"],
            "rig_hash": hashlib.sha1(json.dumps(rig, sort_keys=True).encode()).hexdigest()[:12]}
    meta.update(mesh_checks(objs))
    json.dump(meta, open(os.path.join(a.out, "meta.json"), "w"), indent=1)
    print("rendered", ", ".join(views), "->", a.out)


main()
