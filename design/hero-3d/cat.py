"""Gembul: the round ginger cat in a navy suit, sitting, facing -Y. Origin = seat centre."""
import math
import numpy as np
from lib import *

ORANGE, GINGER, CREAM, PINK = (np.array(srgb(h)[:3]) for h in ("#dd8a42", "#9c4715", "#fbf1e4", "#d99a8a"))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * t[:, None]


def head_colour(P):
    x, y, z = P.T
    n = .008 * np.sin(P @ np.array([90, 30, 60.])) + .006 * np.sin(P @ np.array([-60, 50, 130.]))
    c = np.repeat(ORANGE[None], len(P), 0)
    c = mix(c, ORANGE * .72, ss(.0, .22, y))
    s = np.zeros(len(P))
    for cx, tilt, lo in ((0, 0, .098), (-.062, -.10, .108), (.062, .10, .108)):   # forehead stripes
        s = np.maximum(s, (1 - ss(.008, .019, abs(x - cx - tilt * (z - .14) + n))) * ss(lo, lo + .02, z))
    for cz in (.022, -.032):                                                       # cheek stripes
        s = np.maximum(s, (1 - ss(.006, .016, abs(z - cz + n + .12 * (abs(x) - .25)))) * ss(.215, .24, abs(x)))
    for cy in (.06, .14, .21):                                                     # rings behind the head
        s = np.maximum(s, .7 * (1 - ss(.01, .024, abs(y - cy + n))) * ss(-.04, .03, z))
    e = np.hypot((abs(x) - .118) / .068, (z - .083 + .16 * (.118 - abs(x))) / .012)  # brows
    s = np.maximum(s, (1 - ss(.75, 1.15, e)) * (y < 0))
    c = mix(c, GINGER, s)
    m = np.hypot(x / .205, (z + .145) / .125) + n * 2
    return mix(c, CREAM, (1 - ss(.92, 1.04, m)) * (1 - ss(-.12, -.05, y)))


def materials():
    M = {}
    m, n = mat("fur", rough=.55)
    n.t.nodes.remove(n.p)
    a = n.add("ShaderNodeAttribute", attribute_name="tint", attribute_type="GEOMETRY")
    h = n.add("ShaderNodeBsdfHairPrincipled", {"Color": a.outputs["Color"], "Roughness": .42, "Radial Roughness": .55, "Coat": .05, "Random Roughness": .2})
    h.parametrization = "COLOR"
    out = next(x for x in n.t.nodes if x.type == "OUTPUT_MATERIAL")
    n.link(h.outputs[0], out.inputs["Surface"])
    M["fur"] = m
    for k, col in dict(skin="#c57f45", cream="#e9d8c4", inner="#c98d7e").items():
        M[k] = mat(k, col, .7, **{"Subsurface Weight": .15, "Subsurface Radius": (.01, .004, .002)})[0]
    m, n = mat("pelt", rough=.8)
    n.link(n.add("ShaderNodeAttribute", attribute_name="tint", attribute_type="GEOMETRY").outputs["Color"], n.p.inputs["Base Color"])
    M["pelt"] = m
    m, n = mat("suit", "#0f1633", .85, **{"Sheen Weight": .10, "Sheen Roughness": .4, "Sheen Tint": srgb("#8fa0e0")})
    v = n.coords()
    w1 = n.add("ShaderNodeTexWave", {"Vector": n.coords((1, 1, 1), (0, .78, .3)), "Scale": 260}).outputs["Fac"]
    b = n.bump(w1, .22, .0006)
    n.link(n.bump(n.noise(v, 7, 3, .5, .6), .5, .012, b), n.p.inputs["Normal"])
    n.link(n.ramp(n.noise(v, 420, 2), [(.35, srgb("#0b1129")), (.7, srgb("#161f45"))]), n.p.inputs["Base Color"])
    M["suit"] = m
    m, n = mat("lapel", "#0a1029", .5, **{"Sheen Weight": .1})
    n.link(n.bump(n.noise(n.coords(), 500, 2), .15, .0005), n.p.inputs["Normal"])
    M["lapel"] = m
    m, n = mat("shirt", "#f1f1ee", .7, **{"Subsurface Weight": .05})
    n.link(n.bump(n.noise(n.coords(), 600, 2), .15, .0004), n.p.inputs["Normal"])
    M["shirt"] = m
    m, n = mat("tie", "#c9402a", .42, **{"Sheen Weight": .5})
    w = n.add("ShaderNodeTexWave", {"Vector": n.coords((1, 1, 1), (0, .8, 0)), "Scale": 130}).outputs["Fac"]
    n.link(n.bump(w, .25, .0006), n.p.inputs["Normal"])
    M["tie"] = m
    M["silk"] = mat("silk", "#b9d84a", .4, **{"Sheen Weight": .4})[0]
    M["silver"] = mat("silver", "#d9dbe0", .18, 1.)[0]
    M["button"] = mat("button", "#0a0e22", .3)[0]
    M["dark"] = mat("dark", "#120a08", .45)[0]
    M["nose"] = mat("nose", "#8d4f43", .32, **{"Subsurface Weight": .2, "Coat Weight": .5, "Coat Roughness": .15})[0]
    M["whisker"] = mat("whisker", "#f4efe8", .3)[0]
    m, n = mat("eye", "#3a1a0c", .08, **{"Coat Weight": 1., "Coat Roughness": .01, "IOR": 1.45})
    tc = n.add("ShaderNodeTexCoord").outputs["Object"]
    sp = n.add("ShaderNodeSeparateXYZ", {"Vector": tc})
    flat = n.add("ShaderNodeCombineXYZ", {"X": sp.outputs["X"], "Y": sp.outputs["Z"]}).outputs[0]
    r = n.add("ShaderNodeVectorMath", {0: flat}, operation="LENGTH").outputs["Value"]
    r = n.add("ShaderNodeMath", {0: r, 1: 14.7}, operation="MULTIPLY").outputs[0]
    iris = n.ramp(r, [(.0, srgb("#050202")), (.50, srgb("#070302")), (.55, srgb("#b9692a")), (.80, srgb("#8a4519")), (.90, srgb("#160804"))])
    n.link(iris, n.p.inputs["Base Color"])
    M["eye"] = m
    M["throat"] = mat("throat", "#3a0f10", .5)[0]
    M["tongue"] = mat("tongue", "#c9605c", .4)[0]
    return M


W = np.array([[-.03, .24, .21], [.0, .29, .25], [.07, .325, .285], [.16, .335, .29], [.25, .31, .26], [.33, .25, .205], [.39, .17, .15], [.42, .10, .10]])
prof = lambda z: (np.interp(z, W[:, 0], W[:, 1]), np.interp(z, W[:, 0], W[:, 2]))


def smooth_prof():
    z = np.linspace(-.03, .42, 60)
    t = np.interp(z, W[:, 0], range(len(W)))
    return catmull(W, t)


S = smooth_prof()
prof = lambda z: (np.interp(z, S[:, 0], S[:, 1]), np.interp(z, S[:, 0], S[:, 2]))


def front(x, z, off):
    w, d = prof(z)
    return -d * np.sqrt(np.clip(1 - (x / w) ** 2, 0, 1)) - off


def patch(name, left, right, off, material, parent, thick=.004, n=28, m=14, puff=0.):
    """Cloth panel between two (x, z) polylines, wrapped on the torso."""
    t = np.linspace(0, 1, n)
    L, R = (np.stack([np.interp(t, np.linspace(0, 1, len(q)), np.array(q)[:, k]) for k in (0, 1)], 1) for q in (left, right))
    v = []
    for a, b in zip(L, R):
        for s in np.linspace(0, 1, m):
            x, z = a + (b - a) * s
            v.append((x, front(x, z, off + puff * math.sin(math.pi * s)), z))
    o = mesh(name, v, grid_faces(n, m), material, parent)
    mod(o, "SOLIDIFY", thickness=thick, offset=0)
    mod(o, "BEVEL", width=.0012, segments=2)
    return o


def build(parent=None, density=1.0):
    M = materials()
    root = empty("gembul", parent=parent)
    # torso
    a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    v = [(w * math.cos(k), d * math.sin(k), z) for k in a for z, w, d in S]
    t = mesh("torso", v, grid_faces(96, len(S), wrap_u=True), M["suit"], root)
    weld(t)
    patch("shirt", [(-.10, .385), (-.085, .30), (-.004, .10)], [(.10, .385), (.085, .30), (.004, .10)], .003, M["shirt"], root)
    patch("knot", [(-.024, .352), (-.014, .312)], [(.024, .352), (.014, .312)], .014, M["tie"], root, .012, puff=.008)
    patch("tie", [(-.013, .316), (-.030, .165), (-.002, .125)], [(.013, .316), (.030, .165), (.002, .125)], .009, M["tie"], root, .005, puff=.005)
    patch("bar", [(-.026, .222), (-.026, .214)], [(.026, .222), (.026, .214)], .018, M["silver"], root, .003, puff=.003)
    for s in (-1, 1):
        q = lambda pts: [(s * x, z) for x, z in pts]
        patch("collar", q([(.012, .362), (.034, .312)]), q([(.105, .395), (.086, .322)]), .011, M["shirt"], root, .004)
        patch("lapel", q([(.088, .392), (.070, .29), (.000, .095)]), q([(.125, .392), (.158, .262), (.012, .088)]), .010 + .002 * (s > 0), M["lapel"], root, .006, puff=.004)
        patch("lapel2", q([(.100, .395), (.112, .315)]), q([(.140, .385), (.165, .300)]), .013, M["lapel"], root, .006)
        arm = tube("arm", [(s * .215, .0, .335), (s * .325, -.02, .245), (s * .345, -.13, .145), (s * .235, -.285, .165), (s * .118, -.352, .215)],
                   [.075, .092, .086, .072, .060], M["suit"], root, n=40, res=70)
        tube("cuff", [(s * .128, -.347, .211), (s * .098, -.360, .223)], [.0575, .0555], M["shirt"], root, n=40, res=12)
        for k in range(3):
            superquad("cuffbutton", (.006, .003, .006), M["button"], 1, 1, (s * (.165 - .017 * k), -.375 - .008 * k, .195 + .009 * k), root, 16, 8)
        paw = superquad("paw", (.062, .058, .053), M["cream"], 1, .9, (s * .050, -.388, .236), root)
        paws_style = lambda P, N, s=s: (np.full(len(P), .011), np.tile([-s * 1., -.35, -.25], (len(P), 1)), np.full(len(P), .45), np.repeat(CREAM[None], len(P), 0), P[:, 0] * s < .042)
        fur("pawfur", paw, int(9000 * density), M["fur"], paws_style, paw, 5 + s)
        for k in (-1, 0, 1):
            tube("toe", [(s * .012, -.432 + .004 * abs(k), .238 + .022 * k), (s * .03, -.449 + .004 * abs(k), .239 + .023 * k)], .0016, M["dark"], root, n=8, res=6)
    for z in (.075,):
        superquad("button", (.011, .004, .011), M["button"], 1, 1, (.0, float(front(0, z, .004)), z), root, 24, 10)
    for k, (x, z) in enumerate(((.150, .262), (.172, .275), (.194, .258))):
        patch("square", [(x - .016, .225), (x - .003, z)], [(x + .016, .225), (x + .003, z)], .008 + .003 * k, M["silk"], root, .003, puff=.005)
    patch("pocket", [(.132, .232), (.130, .218)], [(.212, .236), (.212, .222)], .012, M["lapel"], root, .004)

    # head
    head = empty("head", (0, -.035, .535), root)
    parts = [superquad("h", (.302, .25, .232), None, 1, 1, (0, 0, 0)),
             superquad("p", (.066, .058, .050), None, 1, 1, (-.046, -.222, -.098)), superquad("p", (.066, .058, .050), None, 1, 1, (.046, -.222, -.098)),
             superquad("p", (.052, .050, .036), None, 1, 1, (0, -.198, -.150)), superquad("p", (.034, .06, .05), None, 1, 1, (0, -.214, -.050)),
             superquad("p", (.12, .13, .10), None, 1, 1, (-.175, -.075, -.085)), superquad("p", (.12, .13, .10), None, 1, 1, (.175, -.075, -.085))]
    for p in parts:
        p.select_set(True)
    C.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    skull = parts[0]
    skull.name, skull.parent = "skull", head
    skull.data.materials.append(M["pelt"])
    mod(skull, "REMESH", mode="VOXEL", voxel_size=.007, use_smooth_shade=True)
    mod(skull, "SMOOTH", factor=.5, iterations=9)
    bake_tint(skull, lambda P: head_colour(P) * .8)
    E = np.array([.118, -.012])

    def skull_style(P, N):
        x, y, z = P.T
        nose = np.array([0, -.27, -.055])
        F = P - nose
        F[:, 2] += .05 * (z > .05)
        cheek = ss(.19, .27, abs(x)) * (1 - ss(-.02, .05, z)) * (1 - ss(.02, .1, y))
        muz = 1 - ss(.10, .20, np.linalg.norm(P - nose, axis=1))
        L = .021 - .012 * muz + .020 * cheek + .006 * ss(0, .1, y)
        r = np.hypot((abs(x) - E[0]), (z - E[1]))
        L = np.where((r < .085) & (y < 0), .008, L)
        F += (np.stack([np.sign(x) * .1, np.zeros_like(x), -np.full_like(x, .10)], 1)) * cheek[:, None]
        keep = ~((r < .0665) & (y < 0)) & ~((np.hypot(x / .028, (z + .062) / .02) < 1) & (y < -.2))
        return L, F, .46 - .04 * cheek, head_colour(P), keep

    fur("headfur", skull, int(150000 * density), M["fur"], skull_style, head, 2)
    lids = []
    for s in (-1, 1):
        e = empty("eye", (s * E[0], -.176, E[1]), head)
        e.rotation_euler = (0, 0, s * .16)
        superquad("ball", (.068, .068, .070), M["eye"], 1, 1, (0, 0, 0), e, 64, 40)
        lid = empty("lid", (0, 0, 0), e)
        u, w = np.meshgrid(np.linspace(0, math.pi, 48), np.linspace(0, math.pi, 32), indexing="ij")
        R = .0725
        v = np.stack([R * np.cos(u), -R * np.sin(u) * np.cos(w), R * 1.02 * np.sin(u) * np.sin(w)], -1).reshape(-1, 3)
        shell = mesh("lidshell", v, grid_faces(48, 32), M["skin"], lid)
        mod(shell, "SOLIDIFY", thickness=.003, offset=-1)
        sg = lambda P, N: (np.full(len(P), .007), np.tile([0, .2, 1.], (len(P), 1)), np.full(len(P), .4), np.repeat(ORANGE[None] * .93, len(P), 0), np.linalg.norm(P, axis=1) > .0715)
        fur("lidfur", shell, int(12000 * density), M["fur"], sg, lid, 11 + s)
        k = np.linspace(.12, math.pi - .12, 14)
        tube("lash", np.stack([.0745 * np.cos(k), -.0745 * np.sin(k), np.zeros(14)], 1), [.0008] + [.0023] * 12 + [.0008], M["dark"], lid, n=10)
        lids.append(lid)
        # ear: a cupped shell
        ear = empty("ear", (s * .172, .005, .135), head)
        ear.rotation_euler = (-.10, s * .24, -s * .30)
        U, Vv = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 30), indexing="ij")
        wd = .098 * (1 - Vv ** 1.7) ** .75 + .006
        v = np.stack([U * wd, -.055 * U**2 * (1 - .6 * Vv) + .03 * Vv, Vv * .195], -1).reshape(-1, 3)
        shell = mesh("earshell", v, grid_faces(30, 30), M["inner"], ear)
        mod(shell, "SOLIDIFY", thickness=.009, offset=0)
        mod(shell, "SUBSURF", levels=1, render_levels=1)

        def ear_style(P, N):
            x, y, z = P.T
            w = .098 * (1 - np.clip(z / .215, 0, 1) ** 1.7) ** .75 + .006
            rim = ss(.62, .86, abs(x) / w)
            inner = N[:, 1] < -.15
            c = mix(np.repeat(ORANGE[None], len(P), 0), GINGER, .55 * ss(.12, .21, z))
            c = np.where(inner[:, None], mix(np.repeat(PINK[None], len(P), 0), CREAM, np.full(len(P), .55)) * (1 - rim[:, None]) + c * rim[:, None], c)
            rng = np.random.default_rng(3)
            keep = ~inner | (rng.random(len(P)) < .30 + .7 * rim)
            L = np.where(inner, .034 - .018 * rim, .013)
            F = np.stack([np.where(inner, -x * 3, 0), np.where(inner, -.2, .1), np.ones(len(P))], 1)
            return L, F, np.full(len(P), .42), c, keep

        fur("earfur", shell, int(26000 * density), M["fur"], ear_style, ear, 21 + s)
        for k, (dz, ang) in enumerate(((0, .10), (-.014, -.03), (-.028, -.17))):
            p0 = np.array([s * .062, -.262, -.092 + dz])
            d = np.array([s * math.cos(ang), -.16, math.sin(ang)])
            tube("whisker", [p0, p0 + d * .09, p0 + d * .18 + [0, .02, -.010], p0 + d * .26 + [0, .055, -.030]], [.0009, .0008, .0005, .0002], M["whisker"], head, n=8, res=20)

    def nose_shape(v):
        v[:, 0] *= 1 + .9 * np.clip(v[:, 2] / .015, -1, 1) * .55
        return v
    superquad("nose", (.021, .013, .0145), M["nose"], .85, 1, (0, -.276, -.060), head, fn=nose_shape)
    tube("philtrum", [(0, -.284, -.072), (0, -.282, -.090)], .0016, M["dark"], head, n=8, res=8)
    for s in (-1, 1):
        tube("mouth", [(0, -.281, -.090), (s * .012, -.284, -.105), (s * .030, -.283, -.110), (s * .050, -.274, -.100)], [.0018, .0022, .0021, .0008], M["dark"], head, n=8, res=24)
    # open mouth, hidden unless a talking pose asks for it
    mouth = empty("mouthopen", (0, -.262, -.113), head)
    superquad("cavity", (.024, .027, .021), M["throat"], 1, 1, (0, 0, 0), mouth, 40, 24)
    superquad("tongue", (.015, .022, .010), M["tongue"], 1, 1, (0, -.0055, -.0105), mouth, 40, 24)
    glasses = empty("glasses", (0, -.268, -.012), head)
    for s in (-1, 1):
        a = np.linspace(0, 2 * math.pi, 40)
        tube("rim", np.stack([s * .118 + .078 * np.cos(a), .012 * np.cos(a) * s + 0 * a, .074 * np.sin(a)], 1), .0036, M["silver"], glasses, 12, res=120)
        tube("temple", [(s * .196, .012, .012), (s * .262, .09, .016), (s * .305, .23, .018)], .003, M["silver"], glasses, 10)
    tube("bridge", [(-.041, -.010, .012), (0, -.022, .024), (.041, -.010, .012)], .0034, M["silver"], glasses, 12)
    return dict(root=root, head=head, lids=lids, mouth=mouth, glasses=glasses, mats=M)
