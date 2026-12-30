"""data/scene.json -> Blender scene + renders. Rebuilds from scratch each run.
Usage: python build_scene.py [--samples 48] [--res 1600x900] [--blend out.blend]"""
import bpy, bmesh, json, math, os, sys, argparse
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--res", default="1600x900"); ap.add_argument("--blend", default="")
ap.add_argument("--only", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
S = json.load(open(os.path.join(HERE, "data", "scene.json")))
CAMS = json.load(open(os.path.join(HERE, "data", "cameras.json")))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m
M = dict(ground=mat("ground", (0.36, 0.38, 0.34)), water=mat("water", (0.10, 0.17, 0.20), 0.08),
         road=mat("road", (0.12, 0.12, 0.13), 0.8), low=mat("low", (0.72, 0.68, 0.62)),
         mid=mat("mid", (0.62, 0.66, 0.70), 0.4), tall=mat("tall", (0.38, 0.52, 0.66), 0.15, 0.6),
         guess=mat("guess", (0.80, 0.78, 0.74)))

def obj(name, bm, material):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(material); return o
def flat_mesh(name, rings, z, material):
    bm = bmesh.new()
    for r in rings:
        try: bm.faces.new([bm.verts.new((x, y, z)) for x, y in r])
        except ValueError: pass
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    return obj(name, bm, material)
def prism(bm, r, z0, z1):
    lo = [bm.verts.new((x, y, z0)) for x, y in r]; hi = [bm.verts.new((x, y, z1)) for x, y in r]
    n = len(r)
    try: top = bm.faces.new(hi); bot = bm.faces.new(lo[::-1])
    except ValueError: return
    for i in range(n):
        j = (i + 1) % n
        try: bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        except ValueError: pass

x0, y0, x1, y1 = S["extent"]
flat_mesh("ground", [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]], 0.0, M["ground"])
flat_mesh("water", S["water"], 0.4, M["water"])
flat_mesh("roads", [r["pts"] for r in S["roads"]], 0.6, M["road"])
groups = {k: bmesh.new() for k in ("low", "mid", "tall", "guess")}
for b in S["buildings"]:
    k = "guess" if b["src"] == "default" else "tall" if b["h"] >= 150 else "mid" if b["h"] >= 40 else "low"
    if b["h"] > b["min_h"]: prism(groups[k], b["ring"], b["min_h"], b["h"])
for k, bm in groups.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); obj("buildings_" + k, bm, M[k])

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky")
for t in ("MULTIPLE_SCATTERING", "NISHITA"):
    try: sky.sky_type = t; break
    except TypeError: pass
sky.sun_elevation = math.radians(22); sky.sun_rotation = math.radians(215)
nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 0.25

sc.view_settings.exposure = -2.2
sc.render.engine = "CYCLES"; sc.cycles.samples = A.samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = map(int, A.res.split("x"))
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "Filmic"
for c in CAMS:
    if A.only and c["name"] not in A.only.split(","): continue
    cd = bpy.data.cameras.new(c["name"]); cd.lens = c["lens_mm"]; cd.clip_end = 20000
    co = bpy.data.objects.new(c["name"], cd); sc.collection.objects.link(co)
    co.location = c["eye"]; co.rotation_euler = (Vector(c["target"]) - Vector(c["eye"])).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co; sc.render.filepath = os.path.join(HERE, "renders", c["name"] + ".png")
    bpy.ops.render.render(write_still=True); print("rendered", c["name"])
if A.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend))
