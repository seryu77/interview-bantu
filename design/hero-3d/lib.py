"""Small modelling helpers on top of bpy: materials, solids, lathes, patches, fur."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector

C = bpy.context
D = bpy.data


def srgb(h):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (1,)


class Nodes:
    def __init__(self, mat):
        self.t = mat.node_tree
        self.p = next(n for n in self.t.nodes if n.type == "BSDF_PRINCIPLED")

    def add(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.link(v, n.inputs[k]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[k], "default_value", v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def ramp(self, fac, stops):
        n = self.add("ShaderNodeValToRGB", {"Fac": fac})
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (pos, col) in zip(e, stops):
            el.position, el.color = pos, col if len(col) == 4 else (*col, 1)
        return n.outputs["Color"]

    def coords(self, scale=(1, 1, 1), rot=(0, 0, 0)):
        tc = self.add("ShaderNodeTexCoord")
        return self.add("ShaderNodeMapping", {"Vector": tc.outputs["Object"], "Scale": scale, "Rotation": rot}).outputs["Vector"]

    def noise(self, vec, scale, detail=6, rough=.55, dist=0):
        return self.add("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}).outputs["Fac"]

    def bump(self, height, strength=.2, dist=.002, chain=None):
        i = {"Height": height, "Strength": strength, "Distance": dist}
        if chain:
            i["Normal"] = chain
        return self.add("ShaderNodeBump", i).outputs["Normal"]


def mat(name, color="#808080", rough=.5, metal=0., **kw):
    m = D.materials.new(name)
    m.use_nodes = True
    n = Nodes(m)
    n.p.inputs["Base Color"].default_value = srgb(color)
    n.p.inputs["Roughness"].default_value = rough
    n.p.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        n.p.inputs[k].default_value = v
    return m, n


def obj(name, me, material=None, parent=None, smooth=True):
    o = D.objects.new(name, me)
    C.scene.collection.objects.link(o)
    if material:
        me.materials.append(material)
    if smooth and hasattr(me, "polygons"):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if parent:
        o.parent = parent
    return o


def mesh(name, verts, faces, material=None, parent=None, smooth=True):
    me = D.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.update()
    return obj(name, me, material, parent, smooth)


def empty(name, loc=(0, 0, 0), parent=None):
    o = D.objects.new(name, None)
    C.scene.collection.objects.link(o)
    o.location = loc
    o.parent = parent
    return o


def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def box(name, lo, hi, material, bevel=.004, parent=None, seg=3):
    """Axis aligned box; its origin sits at the centre so object textures stay local."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    v = [h * (x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, v, f, material, parent, smooth=bevel > 0)
    o.location = c
    if bevel:
        mod(o, "BEVEL", width=bevel, segments=seg, harden_normals=True, limit_method="NONE")
    return o


def grid_faces(nu, nv, wrap_u=False, wrap_v=False):
    f = []
    for i in range(nu if wrap_u else nu - 1):
        for j in range(nv if wrap_v else nv - 1):
            a, b = (i + 1) % nu, (j + 1) % nv
            f.append((i * nv + j, a * nv + j, a * nv + b, i * nv + b))
    return f


def lathe(name, profile, material, loc=(0, 0, 0), parent=None, n=64):
    v = [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) for r, z in profile]
    o = mesh(name, v, grid_faces(n, len(profile), wrap_u=True), material, parent)
    o.location = loc
    return o


def tube(name, pts, radii, material, parent=None, n=24, flat=1.0, res=40):
    """Tube along a Catmull-Rom path with a varying radius and closed, rounded ends."""
    pts = np.array(pts, float)
    radii = np.broadcast_to(np.array(radii, float), (len(pts),)) if np.ndim(radii) else np.full(len(pts), float(radii))
    t = np.linspace(0, len(pts) - 1, res)
    P = catmull(pts, t)
    R = np.interp(t, range(len(pts)), radii)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
    v = []
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x = np.cross(ref, T[0])
    for p, r, d in zip(P, R, T):
        x = x - d * x.dot(d)
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        v += [p + r * (math.cos(k) * x + flat * math.sin(k) * y) for k in a]
    faces = grid_faces(res, n, wrap_v=True) + [tuple(range(n))[::-1], tuple((res - 1) * n + k for k in range(n))]
    return mesh(name, v, faces, material, parent)


def catmull(P, t):
    P = np.array(P, float)
    t = np.atleast_1d(t)
    i = np.clip(np.floor(t).astype(int), 0, len(P) - 2)
    u = (t - i)[:, None]
    g = lambda k: P[np.clip(k, 0, len(P) - 1)]
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3)


def superquad(name, r, material, e1=.5, e2=.5, loc=(0, 0, 0), parent=None, nu=72, nv=36, fn=None):
    """Superellipsoid, the base for cushions. fn(xyz array) may deform it."""
    p = lambda w, e: np.sign(w) * np.abs(w) ** e
    u = np.linspace(-math.pi, math.pi, nu, endpoint=False)
    w = np.linspace(-math.pi / 2, math.pi / 2, nv)
    U, W = np.meshgrid(u, w, indexing="ij")
    v = np.stack([r[0] * p(np.cos(W), e1) * p(np.cos(U), e2), r[1] * p(np.cos(W), e1) * p(np.sin(U), e2), r[2] * p(np.sin(W), e1)], -1).reshape(-1, 3)
    if fn:
        v = fn(v)
    o = mesh(name, v, grid_faces(nu, nv, wrap_u=True), material, parent)
    weld(o)
    o.location = loc
    return o


def weld(o, d=1e-5):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def text(body, size, loc, rot, material, parent=None, depth=.0008, font=None):
    c = D.curves.new("text", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, depth, "CENTER", "CENTER"
    if font:
        c.font = D.fonts.load(font, check_existing=True)
    c.materials.append(material)
    o = D.objects.new("text", c)
    C.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    return o


def evaluated(o):
    dg = C.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    N = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", N)
    T = np.empty(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get("vertices", T)
    e.to_mesh_clear()
    return V.reshape(-1, 3), N.reshape(-1, 3), T.reshape(-1, 3)


def fur(name, o, count, material, style, parent=None, seed=1, steps=5, width=.0007):
    """Comb real hair curves over a mesh.

    style(P, N) returns (length, flow direction, lift, colour, keep mask).
    """
    rng = np.random.default_rng(seed)
    V, Nn, T = evaluated(o)
    A, B, Cc = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    area = np.linalg.norm(np.cross(B - A, Cc - A), axis=1)
    k = rng.choice(len(T), count, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)[:, :, None]
    P = (np.stack([A[k], B[k], Cc[k]], 1) * w).sum(1)
    N = (Nn[T[k]] * w).sum(1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    L, F, lift, col, keep = style(P, N)
    P, N, L, F, lift, col = P[keep], N[keep], L[keep], F[keep], lift[keep], col[keep]
    n = len(P)
    F = F - N * (F * N).sum(1)[:, None]
    F /= np.linalg.norm(F, axis=1)[:, None] + 1e-9
    side = np.cross(N, F)
    # neighbouring hairs lean together, which reads as soft clumps
    clump = np.sin(P @ np.array([140., 60, 90])) * np.sin(P @ np.array([-50., 120, 110]))
    F = F + side * (clump * .28 + rng.normal(0, .16, n))[:, None]
    L = L * rng.uniform(.65, 1.15, n)
    s = np.linspace(0, 1, steps)[None, :, None]
    lf = lift[:, None, None]
    pts = P[:, None] - N[:, None] * .0004 + L[:, None, None] * (s * (lf * N[:, None] + (1 - lf) * F[:, None]) + s**2 * .30 * (F - .55 * N)[:, None])
    cu = D.hair_curves.new(name)
    cu.add_curves([steps] * n)
    cu.attributes["position"].data.foreach_set("vector", pts.reshape(-1).astype(np.float32))
    rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(width * np.array([1, .95, .8, .5, .08])[:steps], n).astype(np.float32))
    c = np.ones((n, 4), np.float32)
    c[:, :3] = np.clip(col * rng.uniform(.8, 1.15, n)[:, None], 0, 1)
    cu.attributes.new("tint", "FLOAT_COLOR", "CURVE").data.foreach_set("color", c.reshape(-1))
    cu.materials.append(material)
    h = D.objects.new(name, cu)
    C.scene.collection.objects.link(h)
    h.parent = parent
    return h


def bake_tint(o, fn):
    """Apply modifiers, then paint per-vertex colour with fn(P)."""
    dg = C.evaluated_depsgraph_get()
    me = D.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    c = np.ones((len(me.vertices), 4), np.float32)
    c[:, :3] = fn(V.reshape(-1, 3))
    me.attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.reshape(-1))
