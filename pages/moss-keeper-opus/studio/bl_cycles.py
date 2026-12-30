"""Blender side: turns M meshes into objects and renders data passes for the
ink-and-paint stage. Nothing here is ever seen on screen."""
import bpy, numpy as np, os, math
from mathutils import Matrix, Vector
import OpenEXR

_mat = None
_cam = None


def reset():
    global _mat
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "CPU"; c.samples = 1; c.use_adaptive_sampling = False; c.use_denoising = False
    c.max_bounces = 0; c.pixel_filter_type = "BOX"; c.filter_width = 0.01; c.light_sampling_threshold = 0
    c.transparent_max_bounces = 0
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    vl = sc.view_layers[0]
    vl.use_pass_z = True; vl.use_pass_normal = True; vl.use_pass_diffuse_direct = True
    for n, t in (("SN", "COLOR"), ("OP", "COLOR"), ("ID", "COLOR"), ("RN", "COLOR")):
        a = vl.aovs.add(); a.name = n; a.type = t
    im = sc.render.image_settings
    try: im.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; im.exr_codec = "NONE"
    sun = bpy.data.lights.new("sun", "SUN"); sun.angle = 0; sun.energy = math.pi
    so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co)
    cam.clip_start = .05; cam.clip_end = 4000
    sc.camera = co
    if os.environ.get("THREADS"): sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ["THREADS"])
    _mat = _material()
    return sc


def _material():
    m = bpy.data.materials.new("pass"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); d = N("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
    L(d.outputs[0], out.inputs[0])
    def attr(n):
        a = N("ShaderNodeAttribute"); a.attribute_name = n; return a
    vt = N("ShaderNodeVectorTransform"); vt.vector_type = "VECTOR"; vt.convert_from = "OBJECT"; vt.convert_to = "WORLD"
    L(attr("sn").outputs["Vector"], vt.inputs[0])
    def aov(n, sock, val=False):
        a = N("ShaderNodeOutputAOV"); a.aov_name = n; L(sock, a.inputs["Value" if val else "Color"])
    aov("SN", vt.outputs[0])
    aov("OP", attr("op").outputs["Vector"])
    oi = N("ShaderNodeObjectInfo"); cb = N("ShaderNodeCombineXYZ")
    L(attr("cls").outputs["Fac"], cb.inputs[0]); L(attr("pid").outputs["Fac"], cb.inputs[1])
    L(oi.outputs["Object Index"], cb.inputs[2]); aov("ID", cb.outputs[0])
    cr = N("ShaderNodeCombineXYZ")
    for i, n in enumerate(("rnd", "ed", "up")): L(attr(n).outputs["Fac"], cr.inputs[i])
    aov("RN", cr.outputs[0])
    return m


def add(name, m, index, op=None):
    """M -> object. op: optional rest coordinates for texture lookup."""
    V, sn = m.arr(); q, t, c, p, rd = m.faces()
    me = bpy.data.meshes.new(name)
    idx = np.concatenate([q.ravel(), t.ravel()]).astype(np.int32)
    fl = np.concatenate([np.full(len(q), 4), np.full(len(t), 3)]).astype(np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(idx)); me.loops.foreach_set("vertex_index", idx)
    me.polygons.add(len(fl)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(fl)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    for n, a in (("cls", c), ("pid", p), ("rnd", rd)):
        k = me.attributes.new(n, "FLOAT", "FACE"); k.data.foreach_set("value", a.astype(np.float32))
    for n, a in (("ed", m.ed), ("up", m.up)):
        k = me.attributes.new(n, "FLOAT", "POINT"); k.data.foreach_set("value", np.concatenate(a).astype(np.float32))
    for n, a in (("sn", sn), ("op", V if op is None else op)):
        k = me.attributes.new(n, "FLOAT_VECTOR", "POINT"); k.data.foreach_set("vector", a.astype(np.float32).ravel())
    me.materials.append(_mat)
    o = bpy.data.objects.new(name, me); o.pass_index = index
    bpy.context.scene.collection.objects.link(o)
    return o


def move(o, V, sn=None):
    """new vertex positions for a deforming object (vines, grass)"""
    o.data.vertices.foreach_set("co", V.astype(np.float32).ravel())
    if sn is not None: o.data.attributes["sn"].data.foreach_set("vector", sn.astype(np.float32).ravel())
    o.data.update()


def place(o, W):
    o.matrix_world = Matrix(np.asarray(W, float).tolist())


def camera(loc, look, lens=35, roll=0, res=(1920, 1080), pct=150, shift=(0, 0), crop=None):
    """crop = (x, y, w, h) in frame pixels draws only that part of the frame"""
    global _cam
    sc = bpy.context.scene; co = sc.camera
    d = Vector(look) - Vector(loc)
    q = d.to_track_quat("-Z", "Y")
    co.matrix_world = Matrix.Translation(Vector(loc)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    W, H = res; x, y, w, h = crop or (0, 0, W, H); c = co.data
    c.lens = lens; c.sensor_width = 36 * w / W; c.sensor_fit = "HORIZONTAL"
    c.shift_x = (shift[0] * W + x + w / 2 - W / 2) / w; c.shift_y = (shift[1] * W - (y + h / 2 - H / 2)) / w
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = pct
    _cam = (np.linalg.inv(np.array(co.matrix_world)), lens / 36, W, H, shift)


def proj(P):
    """world points -> frame pixels (x, y, distance), whatever the crop"""
    M_, k, W, H, sh = _cam; P = np.atleast_2d(np.asarray(P, float)); Q = P @ M_[:3, :3].T + M_[:3, 3]; d = -Q[:, 2]
    return np.stack([W * (.5 + k * Q[:, 0] / d - sh[0]), H * .5 - W * (k * Q[:, 1] / d - sh[1]), d], 1)


def sun(direction):
    """direction the light travels"""
    so = bpy.data.objects["sun"]
    so.matrix_world = Vector(direction).to_track_quat("-Z", "Y").to_matrix().to_4x4()


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    fd = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(fd, 1); os.close(fd); os.close(nul)
    p = path if os.path.exists(path) else path + ".exr"
    return p


def load(p):
    """EXR -> dict of arrays"""
    g = {}
    for part in OpenEXR.File(p, separate_channels=True).parts:      # one part per pass
        for k, v in part.channels.items():
            g[k.split(".", 1)[1] if "." in k else k] = np.asarray(v.pixels)
    def v3(n, c): return np.stack([g[f"{n}.{q}"] for q in c], -1).astype(np.float32)
    out = {}
    key = {k.split(".")[0] for k in g}
    dn = "Depth" if "Depth" in key else "Z"
    zk = [k for k in g if k.startswith(dn + ".")][0]
    dd = [k for k in key if k.startswith("Diffuse Direct") or k == "DiffDir"][0]
    out["z"] = g[zk].astype(np.float32)
    out["n"] = v3("Normal", "XYZ")
    out["sn"] = v3("SN", "RGB" if "SN.R" in g else "XYZ")
    out["op"] = v3("OP", "RGB" if "OP.R" in g else "XYZ")
    ids = v3("ID", "RGB" if "ID.R" in g else "XYZ")
    out["cls"], out["pid"], out["oid"] = (np.rint(ids[..., i]).astype(np.int32) for i in range(3))
    rn = v3("RN", "RGB" if "RN.R" in g else "XYZ")
    out["rnd"], out["ed"], out["up"] = rn[..., 0], rn[..., 1], rn[..., 2]
    out["lit"] = g[[k for k in g if k.startswith(dd + ".")][0]].astype(np.float32)
    return out
