"""Corridor, door and interview room. Metres, Z up; the door wall is at y=0 and you walk towards +Y."""
import math
import numpy as np
from lib import *
import engine

X, DEPTH, H = 3.1, 6.5, 2.95
DESK_Y, HR_Y, SEAT = 3.95, 4.98, .57
FONT = "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf"


def wood(name, dark, mid, light, scale=1., rough=.32, coat=.25, axis="X"):
    m, n = mat(name, rough=rough, **{"Coat Weight": coat, "Coat Roughness": .12})
    st = {"X": (.9, 9, 9), "Y": (9, .9, 9), "Z": (9, 9, .9)}[axis]
    info = n.add("ShaderNodeObjectInfo").outputs["Random"]
    v = n.coords(tuple(k * scale for k in st))
    v = n.add("ShaderNodeVectorMath", {0: v, 1: n.add("ShaderNodeCombineXYZ", {"X": n.add("ShaderNodeMath", {0: info, 1: 37.}, operation="MULTIPLY").outputs[0], "Y": info}).outputs[0]}, operation="ADD").outputs[0]
    g = n.noise(v, 1.6, 8, .62, 1.4)
    fine = n.noise(v, 14, 4, .6)
    col = n.ramp(g, [(.30, srgb(dark)), (.52, srgb(mid)), (.72, srgb(light))])
    mx = n.add("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mx.inputs[0].default_value = .35
    n.link(col, mx.inputs[6])
    n.link(n.ramp(fine, [(.35, (.45, .4, .38)), (.6, (1, 1, 1))]), mx.inputs[7])
    n.link(mx.outputs[2], n.p.inputs["Base Color"])
    n.link(n.bump(fine, .12, .0006), n.p.inputs["Normal"])
    n.link(n.ramp(fine, [(.2, (rough + .14,) * 3), (.8, (rough - .05,) * 3)]), n.p.inputs["Roughness"])
    return m


def leather(name, a, b):
    m, n = mat(name, a, .42, **{"Coat Weight": .15, "Coat Roughness": .3})
    v = n.coords()
    n.link(n.ramp(n.noise(v, 5, 5), [(.3, srgb(a)), (.75, srgb(b))]), n.p.inputs["Base Color"])
    vo = n.add("ShaderNodeTexVoronoi", {"Vector": v, "Scale": 330.}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    n.link(n.bump(n.noise(v, 14, 4), .18, .004, n.bump(vo, .30, .0006)), n.p.inputs["Normal"])
    n.link(n.ramp(n.noise(v, 9, 4), [(.3, (.34,) * 3), (.7, (.52,) * 3)]), n.p.inputs["Roughness"])
    return m


def plaster(name, a, b, bump=.12, rough=.78):
    m, n = mat(name, a, rough)
    v = n.coords()
    n.link(n.ramp(n.noise(v, 1.3, 7, .6, .4), [(.3, srgb(a)), (.72, srgb(b))]), n.p.inputs["Base Color"])
    n.link(n.bump(n.noise(v, 38, 6), bump, .003), n.p.inputs["Normal"])
    return m


def materials():
    M = dict(
        walnut=wood("walnut", "#23130b", "#4a2a18", "#6f4527"), walnutz=wood("walnutz", "#23130b", "#4a2a18", "#6f4527", axis="Z"),
        leather=leather("leather", "#2a120c", "#4a2115"), tan=leather("tan", "#7a4a2a", "#96633c"),
        wall=plaster("wall", "#22392f", "#2b463a"), trim=mat("trim", "#26402f", .42)[0], dark=plaster("corr", "#3a4640", "#475249"),
        ceil=plaster("ceil", "#d9d5ca", "#e3dfd4", .05), white=mat("white", "#e4e1d8", .4)[0],
        ceramic=mat("ceramic", "#ece8df", .12, **{"Coat Weight": .6})[0], coffee=mat("coffee", "#1a0b05", .06)[0],
        black=mat("black", "#0e0f10", .35)[0], leaf=mat("leaf", "#3d6234", .42, **{"Subsurface Weight": .1})[0], soil=mat("soil", "#1c140e", .95)[0])
    M["trim"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#263f34")
    m, n = mat("brass", "#b08a4a", .24, 1.)
    n.link(n.ramp(n.noise(n.coords(), 30, 5), [(.3, (.18,) * 3), (.7, (.34,) * 3)]), n.p.inputs["Roughness"])
    M["brass"] = m
    M["plate"] = mat("plate", "#c39a55", .42, 1.)[0]
    m, n = mat("paper", "#f3f0e8", .75)
    M["paper"] = m
    M["ink"] = mat("ink", "#2a2c30", .7)[0]
    m, n = mat("bulb")
    n.p.inputs["Emission Color"].default_value, n.p.inputs["Emission Strength"].default_value = srgb("#ffd6a0"), 9
    M["bulb"] = m
    m, n = mat("outside")
    sp = n.add("ShaderNodeSeparateXYZ", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"]})
    n.link(n.ramp(n.add("ShaderNodeMapRange", {"Value": sp.outputs["Z"], 1: -2., 2: 2.}).outputs[0], [(.2, srgb("#b9c6b4")), (.5, srgb("#e9efe9")), (.9, srgb("#dbe9f4"))]), n.p.inputs["Emission Color"])
    n.p.inputs["Emission Strength"].default_value = 3.2
    M["outside"] = m
    m, n = mat("linen", "#e9e2d2", .9, **{"Transmission Weight": 0.})
    tr = n.add("ShaderNodeBsdfTranslucent", {"Color": srgb("#efe6d2")})
    mx = n.add("ShaderNodeMixShader", {0: .45, 1: n.p.outputs[0], 2: tr.outputs[0]})
    n.link(mx.outputs[0], next(x for x in n.t.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    M["linen"] = m
    # herringbone oak: every plank carries its own tone
    m, n = mat("oak", rough=.36, **{"Coat Weight": .2, "Coat Roughness": .2})
    at = n.add("ShaderNodeAttribute", attribute_name="tone", attribute_type="GEOMETRY")
    uv = n.add("ShaderNodeAttribute", attribute_name="along", attribute_type="GEOMETRY").outputs["Vector"]
    v = n.add("ShaderNodeMapping", {"Vector": uv, "Scale": (1.6, 16, 1)}).outputs[0]
    g, f = n.noise(v, 2, 8, .62, 1.2), n.noise(v, 16, 4)
    col = n.ramp(g, [(.3, srgb("#5e3c22")), (.55, srgb("#87603a")), (.75, srgb("#a57c4f"))])
    hs = n.add("ShaderNodeHueSaturation", {"Color": col, "Value": n.add("ShaderNodeMapRange", {"Value": at.outputs["Fac"], 3: .62, 4: 1.12}).outputs[0]})
    n.link(hs.outputs[0], n.p.inputs["Base Color"])
    n.link(n.ramp(f, [(.2, (.5,) * 3), (.8, (.3,) * 3)]), n.p.inputs["Roughness"])
    n.link(n.bump(f, .10, .0006), n.p.inputs["Normal"])
    M["oak"] = m
    return M


def floor(M):
    L, W, g = .56, .093, .0011
    K = round(L / W)
    W = L / K
    vs, fs, tone, along = [], [], [], []
    rng = np.random.default_rng(4)
    ca = math.sqrt(.5)
    for r in range(-70, 80):
        for b in range(-9, 10):
            x0, y0 = r * W + 2 * b * L, r * W
            for vert in (0, 1):
                lo = (x0 + 2 * L - W, y0) if vert else (x0, y0)
                sx, sy = (W, L) if vert else (L, W)
                c = np.array([lo[0] + sx / 2, lo[1] + sy / 2])
                w = np.array([ca * (c[0] - c[1]), ca * (c[0] + c[1]) + 1.0])
                if abs(w[0]) > X + .5 or not -5.6 < w[1] < DEPTH + .4:
                    continue
                k, t, off = len(vs), rng.random(), rng.random(2) * 40
                hx, hy, b_ = sx / 2 - g / 2, sy / 2 - g / 2, .0012
                for hh, z in ((0, -.004), (0, -b_), (b_, 0)):
                    for ex, ey in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        px, py = c[0] + ex * (hx - hh), c[1] + ey * (hy - hh)
                        vs.append((ca * (px - py), ca * (px + py) + 1.0, z))
                        u, q = (py - c[1], px - c[0]) if vert else (px - c[0], py - c[1])
                        along.append((u + off[0], q + off[1], 0))
                        tone.append(t)
                for a in (0, 4):
                    fs += [(k + a + i, k + a + (i + 1) % 4, k + a + 4 + (i + 1) % 4, k + a + 4 + i) for i in range(4)]
                fs.append((k + 8, k + 9, k + 10, k + 11))
    o = mesh("floor", vs, fs, M["oak"], smooth=False)
    o.data.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.array(tone, np.float32))
    o.data.attributes.new("along", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(along, np.float32).ravel())
    box("sub", (-X - 1, -6, -.2), (X + 1, DEPTH + .5, -.0045), M["black"], 0)


def frame(M, plane, at, u0, u1, v0, v1, w=.032, d=.016, m="trim"):
    """Rectangular wall moulding on a plane: 'y' (back/front walls) or 'x' (side walls)."""
    def b(a0, a1, z0, z1, dd):
        lo, hi = sorted((at, at + dd))
        box("mould", (a0, lo, z0) if plane == "y" else (lo, a0, z0), (a1, hi, z1) if plane == "y" else (hi, a1, z1), M[m], .005)
    for dd, i in ((d, 0), (d * .5, w)):
        ww = w if i == 0 else w * .45
        a0, a1, z0, z1 = u0 + abs(i), u1 - abs(i), v0 + abs(i), v1 - abs(i)
        b(a0, a1, z0, z0 + ww, dd); b(a0, a1, z1 - ww, z1, dd)
        b(a0, a0 + ww, z0 + ww, z1 - ww, dd); b(a1 - ww, a1, z0 + ww, z1 - ww, dd)


def shell(M):
    w = M["wall"]
    floor(M)
    box("back", (-X, DEPTH, 0), (X, DEPTH + .1, H), w, 0)
    box("right", (X, -.16, 0), (X + .1, DEPTH, H), w, 0)
    box("ceil", (-X - .2, 0, H), (X + .2, DEPTH + .1, H + .1), M["ceil"], 0)
    # left wall with a window opening
    wy0, wy1, wz0, wz1 = 1.7, 4.7, .55, 2.55
    for a, b in (((-X - .24, -.16, 0), (-X, wy0, H)), ((-X - .24, wy1, 0), (-X, DEPTH + .1, H)), ((-X - .24, wy0, 0), (-X, wy1, wz0)), ((-X - .24, wy0, wz1), (-X, wy1, H))):
        box("left", a, b, w, 0)
    for k in range(5):
        y = wy0 + (wy1 - wy0) * k / 4
        box("mullion", (-X - .17, y - .022, wz0), (-X - .12, y + .022, wz1), M["black"], .003)
    for z in (wz0 + .02, 1.95, wz1 - .02):
        box("rail", (-X - .17, wy0, z - .02), (-X - .12, wy1, z + .02), M["black"], .003)
    box("sill", (-X - .24, wy0 - .05, wz0 - .04), (-X + .07, wy1 + .05, wz0), M["white"], .006)
    out = box("outside", (-X - 2.6, -3, -3), (-X - 2.5, 10, 6), M["outside"], 0)
    out.visible_shadow = out.visible_diffuse = out.visible_glossy = False
    for y0, y1 in ((wy0 - .30, wy0 + .22), (wy1 - .2, wy1 + .36)):
        u, z = np.meshgrid(np.linspace(0, 1, 160), np.linspace(.02, 2.72, 24), indexing="ij")
        amp = .035 + .012 * (2.7 - z) / 2.7
        v = np.stack([-X + .10 + amp * np.sin(u * 2 * math.pi * 7 + .4 * np.sin(z * 2)) + .012 * np.sin(u * 41), y0 + (y1 - y0) * u, z], -1).reshape(-1, 3)
        mesh("curtain", v, grid_faces(160, 24), M["linen"])
    tube("rod", [(-X + .1, wy0 - .42, 2.74), (-X + .1, wy1 + .48, 2.74)], .013, M["brass"])
    # door wall, seen from both sides
    for x0, x1, z0 in ((-X - .1, -.53, 0), (.53, X + .1, 0), (-.53, .53, 2.24)):
        box("dw", (x0, -.08, z0), (x1, 0, H), w, 0)
        box("dwc", (x0, -.16, z0), (x1, -.08, H), M["dark"], 0)
    # panelling, skirting and cornice
    for a, b in ((-2.95, -1.12), (-.98, .98), (1.12, 2.95)):
        frame(M, "y", DEPTH, a, b, .98, 2.68, d=-.016); frame(M, "y", DEPTH, a, b, .22, .84, d=-.016)
    for a, b in ((.3, 2.2), (2.35, 4.25), (4.4, 6.3)):
        frame(M, "x", X, a, b, .98, 2.68, d=-.016); frame(M, "x", X, a, b, .22, .84, d=-.016)
    frame(M, "x", -X, 5.2, 6.3, .98, 2.68)
    for lo, hi in (((-X, DEPTH - .02, 0), (X, DEPTH, .14)), ((X - .02, 0, 0), (X, DEPTH, .14)), ((-X, 0, 0), (-X + .02, DEPTH, .14)),
                   ((-X, DEPTH - .03, .89), (X, DEPTH, .93)), ((X - .03, 0, .89), (X, DEPTH, .93))):
        box("skirt", lo, hi, M["trim"], .006)
    for lo, hi in (((-X, DEPTH - .10, H - .07), (X, DEPTH, H)), ((X - .10, 0, H - .07), (X, DEPTH, H)), ((-X, 0, H - .07), (-X + .10, DEPTH, H))):
        box("cornice", lo, hi, M["trim"], .02)
    # corridor
    for lo, hi in (((-1.75, -6, 0), (-1.65, -.16, H)), ((1.65, -6, 0), (1.75, -.16, H)), ((-1.75, -6.1, 0), (1.75, -6, H)), ((-1.75, -6, H), (1.75, -.0, H + .1))):
        box("corr", lo, hi, M["dark"], 0)
    for s in (-1, 1):
        box("cskirt", (min(s * .66, s * 1.65), -.178, 0), (max(s * .66, s * 1.65), -.16, .14), M["black"], .005)


def door(M):
    for lo, hi in (((-.64, -.19, 0), (-.50, .02, 2.34)), ((.50, -.19, 0), (.64, .02, 2.34)), ((-.64, -.19, 2.20), (.64, .02, 2.34))):
        box("jamb", lo, hi, M["walnutz"], .008)
    hinge = empty("hinge", (-.495, -.05, 0))
    p = lambda lo, hi, m="walnutz", b=.004: box("leaf", lo, hi, M[m], b, hinge)
    p((.0, -.018, .008), (.99, .018, 2.195))
    for s in (-1, 1):                                  # raised stiles, rails and panels on both faces
        a, b = (-.030, -.016) if s < 0 else (.016, .030)
        for x0, x1, z0, z1 in ((0, .13, .008, 2.195), (.86, .99, .008, 2.195), (.13, .86, .008, .22), (.13, .86, .88, 1.02), (.13, .86, 2.05, 2.195)):
            p((x0, a, z0), (x1, b, z1))
        for z0, z1 in ((.27, .83), (1.07, 2.0)):
            p((.18, a + .004, z0), (.81, b - .004, z1), b=.012)
        lathe("rose", [(0, .012), (.024, .012), (.027, .008), (.028, 0)], M["brass"], (.925, s * .030, 1.0), hinge).rotation_euler = (-s * math.pi / 2, 0, 0)
        tube("lever", [(.925, s * .034, 1.0), (.925, s * .078, 1.0), (.905, s * .088, 1.0), (.80, s * .088, 1.0)], [.0095, .0095, .0095, .008], M["brass"], hinge, res=60)
    plate = box("plate", (.285, -.040, 1.485), (.705, -.026, 1.615), M["plate"], .004, hinge)
    text("INTERVIEW", .066, (.495, -.0405, 1.549), (math.pi / 2, 0, 0), M["black"], hinge, .0006, FONT)
    for x in (.302, .688):
        superquad("screw", (.005, .003, .005), M["brass"], 1, 1, (x, -.041, 1.55), hinge, 16, 8)
    return hinge


def desk(M):
    y0, y1, t = DESK_Y - .44, DESK_Y + .44, .75
    box("top", (-1.0, y0, t - .045), (1.0, y1, t), M["walnut"], .006)
    box("apron", (-.90, y0 + .12, .16), (.90, y0 + .145, t - .045), M["walnut"], .004)
    for s in (-1, 1):
        box("ped", (min(s * .93, s * .56), y0 + .145, .12), (max(s * .93, s * .56), y1 - .06, t - .045), M["walnut"], .005)
        for y in (y0 + .1, y1 - .1):
            box("leg", (s * .90 - .018, y - .018, 0), (s * .90 + .018, y + .018, t - .045), M["brass"], .003)
    # desk pad and CV facing the visitor
    pad = box("pad", (-.32, y0 + .05, t), (.32, y0 + .42, t + .004), M["leather"], .002)
    cv = empty("cv", (-.02, y0 + .235, t + .0045)); cv.rotation_euler = (0, 0, .05)
    for k in range(3):
        s = box("sheet", (-.105, -.1485, .0006 * k), (.105, .1485, .0006 * k + .0004), M["paper"], 0, cv); s.rotation_euler = (0, 0, .02 * k - .03)
    text("Curriculum Vitae", .016, (-.028, .120, .0021), (0, 0, 0), M["ink"], cv, 0, FONT)
    rng = np.random.default_rng(1)
    for k in range(17):
        z = .092 - k * .0132
        if k % 5 == 4:
            continue
        box("line", (-.088, z, .0018), (-.088 + (.07 if k % 5 == 0 else rng.uniform(.13, .175)), z + (.0042 if k % 5 == 0 else .0026), .0019), M["ink"], 0, cv)
    pen = empty("pen", (.17, y0 + .22, t + .0125)); pen.rotation_euler = (0, 0, -.35)
    tube("barrel", [(0, -.065, 0), (0, -.02, 0), (0, .06, 0)], [.0045, .006, .005], M["black"], pen, 20)
    tube("ring", [(0, -.012, 0), (0, -.007, 0)], .0065, M["brass"], pen, 20, res=6)
    tube("nib", [(0, -.085, -.001), (0, -.066, 0)], [.0006, .004], M["brass"], pen, 16, res=8)
    # cup and saucer
    c = empty("cup", (.50, y0 + .25, t))
    lathe("saucer", [(0, .004), (.035, .004), (.05, .008), (.078, .017), (.079, .0155), (.05, .004), (.03, 0), (0, 0)], M["ceramic"], parent=c)
    lathe("mug", [(0, .010), (.026, .010), (.036, .022), (.041, .05), (.043, .070), (.0405, .070), (.038, .05), (.033, .025), (0, .018)], M["ceramic"], parent=c)
    lathe("brew", [(0, .059), (.0392, .059)], M["coffee"], parent=c)
    tube("handle", [(.039, 0, .058), (.062, 0, .060), (.064, 0, .036), (.036, 0, .028)], .0042, M["ceramic"], c)
    # brass name plate on a walnut wedge
    np_ = empty("name", (-.52, y0 + .55, t))
    prism = [(-.13, -.03, 0), (.13, -.03, 0), (.13, .03, 0), (-.13, .03, 0), (-.13, .008, .062), (.13, .008, .062)]
    o = mesh("wedge", prism, [(0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], M["walnut"], np_, False); mod(o, "BEVEL", width=.002, segments=2)
    tilt = math.atan2(.062, .038)
    pl = box("npl", (-.118, -.021, -.0015), (.118, .021, .0015), M["plate"], .001, np_); pl.location, pl.rotation_euler = (0, -.0125, .0315), (tilt, 0, 0)
    text("GEMBUL", .036, (0, -.0152, .0325), (tilt, 0, 0), M["black"], np_, .0004, FONT)
    # lamp
    l = empty("lamp", (.80, y0 + .56, t))
    lathe("base", [(0, .022), (.06, .020), (.078, .012), (.08, 0), (0, 0)], M["brass"], parent=l)
    tube("stem", [(0, 0, .02), (0, 0, .36)], .0075, M["brass"], l)
    lathe("shade", [(.075, .47), (.078, .47), (.145, .30), (.142, .30), (.075, .47)], M["trim"], parent=l)
    lathe("shadein", [(.073, .467), (.140, .302)], M["ceramic"], parent=l)
    superquad("bulb", (.027, .027, .036), M["bulb"], 1, 1, (0, 0, .375), l)
    engine.light("POINT", (.80, y0 + .56, t + .34), (0, 0, 0), 9, "#ffc98a", shadow_soft_size=.03)


def exec_chair(M):
    """High-back leather chair facing -Y; returns the swivel."""
    sw = empty("swivel", (0, HR_Y, 0))
    base = empty("base", (0, HR_Y, 0))
    for k in range(5):
        a = k * 2 * math.pi / 5 + .3
        d = np.array([math.cos(a), math.sin(a), 0])
        tube("spoke", [d * .03 + [0, 0, .12], d * .17 + [0, 0, .105], d * .31 + [0, 0, .08]], [.026, .02, .014], M["brass"], base)
        superquad("caster", (.028, .02, .032), M["black"], .8, .8, tuple(d * .31 + [0, 0, .035]), base, 24, 14)
    tube("gas", [(0, 0, .1), (0, 0, .42)], .026, M["black"], base)

    def seat(v):
        v[:, 2] += .025 * np.clip(np.abs(v[:, 0]) / .33, 0, 1) ** 2 - .008 * np.cos(v[:, 1] * 45) * (np.abs(v[:, 0]) < .27) * (v[:, 2] > 0)
        return v
    superquad("seat", (.36, .34, .075), M["leather"], .45, .35, (0, -.02, .485), sw, 96, 40, seat)
    # back: thick shell, wrapped around the sitter, with stitched channels
    nu, nv = 120, 160
    u, w = np.meshgrid(np.linspace(-math.pi, math.pi, nu, endpoint=False), np.linspace(-math.pi / 2, math.pi / 2, nv), indexing="ij")
    p = lambda q, e: np.sign(q) * np.abs(q) ** e
    x, y, z = .445 * p(np.cos(w), .28) * p(np.cos(u), .35), .062 * p(np.cos(w), .28) * p(np.sin(u), .35), .52 * p(np.sin(w), .28)
    x = x * (1 - .13 * np.clip(z / .52, 0, 1) ** 2)
    ins = (np.abs(x) < .355)
    ch = -.011 * np.exp(-((np.mod(z + .52, .13) - .065) / .010) ** 2) * (1 - ss(.34, .37, np.abs(x))) * (np.abs(z) < .45)
    side = -.011 * np.exp(-((np.abs(x) - .355) / .008) ** 2) * (np.abs(z) < .48)
    puff = .012 * np.cos(np.mod(z + .52, .13) / .13 * 2 * math.pi) * -1 * ins * (np.abs(z) < .45)
    y = y + np.sign(y) * (ch + side + puff * .5)
    y = y - .34 * x**2 / .445 * 1.0 - .02 * np.cos(z * 3.2)
    b = mesh("back", np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(nu, nv, wrap_u=True), M["leather"], sw)
    weld(b)
    b.location, b.rotation_euler = (0, .40, .915), (-.10, 0, 0)
    tube("spine", [(0, .10, .40), (0, .36, .41), (0, .455, .56), (0, .47, .74)], [.03, .03, .026, .02], M["brass"], sw)
    for s in (-1, 1):
        tube("armpost", [(s * .33, .02, .44), (s * .475, .02, .46), (s * .485, .03, .60), (s * .485, .06, .665)], .015, M["brass"], sw)
        superquad("armpad", (.042, .17, .023), M["leather"], .6, .5, (s * .485, .04, .682), sw)
    return sw


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def visitor_chair(M, y):
    e = empty("visitor", (0, y, 0))
    superquad("vseat", (.255, .25, .045), M["tan"], .45, .4, (0, .02, .445), e)

    def bend(v):
        v[:, 1] += -.38 * v[:, 0] ** 2 / .25
        return v
    b = superquad("vback", (.25, .032, .15), M["tan"], .5, .4, (0, -.235, .74), e, 96, 36, bend)
    b.rotation_euler = (.14, 0, 0)
    for s in (-1, 1):
        tube("vback_leg", [(s * .245, -.27, 0), (s * .225, -.22, .42), (s * .205, -.262, .82)], [.013, .019, .012], M["walnutz"], e)
        tube("vfront_leg", [(s * .235, .23, 0), (s * .225, .21, .42)], [.012, .018], M["walnutz"], e)
        tube("vside", [(s * .226, -.215, .39), (s * .226, .21, .39)], .013, M["walnut"], e)
    tube("vfr", [(-.225, .21, .39), (.225, .21, .39)], .013, M["walnut"], e)
    tube("vbk", [(-.225, -.215, .39), (.225, -.215, .39)], .013, M["walnut"], e)


def dressing(M):
    rng = np.random.default_rng(12)
    # bookcase in the right corner
    x0, x1, yb, d = 1.18, 2.86, DEPTH - .03, .32
    for x in (x0, (x0 + x1) / 2, x1):
        box("upright", (x - .016, yb - d, 0), (x + .016, yb, 2.42), M["walnutz"], .003)
    box("cback", (x0, yb - .012, 0), (x1, yb, 2.42), M["walnutz"], 0)
    lv = [.10, .50, .88, 1.26, 1.64, 2.02, 2.42]
    for z in lv:
        box("shelf", (x0, yb - d, z - .024), (x1, yb, z), M["walnut"], .003)
    cols = ["#5b2019", "#1f3345", "#c9bda2", "#2f4738", "#8b6a3a", "#25262b", "#a8482f", "#d8d0bd", "#43324a"]
    bm = [mat("book%d" % i, c, .6)[0] for i, c in enumerate(cols)]
    for a, z in enumerate(lv[:-1]):
        for bay in (0, 1):
            x, end = (x0 + .03, (x0 + x1) / 2 - .03) if bay == 0 else ((x0 + x1) / 2 + .03, x1 - .03)
            if (a + bay) % 4 == 1:
                lathe("vase", [(0, 0), (.05, 0), (.085, .07), (.075, .14), (.03, .20), (.036, .23), (.03, .23), (0, .1)], M["ceramic"], (x + .2, yb - .17, z))
                x += .42
            elif (a + bay) % 4 == 3:
                end -= .28
                superquad("orb", (.075, .075, .075), M["brass"], 1, 1, (end + .15, yb - .17, z + .076))
            while x < end:
                w, h = rng.uniform(.018, .046), rng.uniform(.20, .31)
                if x + w > end:
                    break
                dd = rng.uniform(.0, .03)
                box("book", (x, yb - .27 + dd, z), (x + w - .001, yb - .04, z + h), bm[rng.integers(len(bm))], .003, seg=2)
                if rng.random() < .5:
                    box("band", (x - .0004, yb - .2706 + dd, z + h * .78), (x + w - .0006, yb - .262 + dd, z + h * .81), M["brass"], 0)
                x += w
    # plant by the window
    c = np.array([-2.55, 5.75, 0])
    lathe("pot", [(0, 0), (.15, 0), (.20, .36), (.21, .38), (.19, .38), (.18, .34), (0, .33)], M["ceramic"], tuple(c))
    lathe("soil", [(0, .345), (.182, .345)], M["soil"], tuple(c))
    for k in range(34):
        a, r = k * 2.4, rng.uniform(.10, .36)
        tip = c + [math.cos(a) * r, math.sin(a) * r * .8, .62 + .75 * (1 - k / 34) * rng.uniform(.6, 1)]
        base = c + [math.cos(a) * .04, math.sin(a) * .04, .34]
        mid = (base + tip) / 2 + [0, 0, .14]
        tube("stem", [base, mid, tip], [.006, .005, .003], M["leaf"], n=8, res=14)
        t, s = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 9), indexing="ij")
        L, Wd = rng.uniform(.34, .50), rng.uniform(.075, .11)
        d3 = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-math.sin(a), math.cos(a), 0])
        wd = Wd * np.sin(math.pi * t ** .75)
        v = tip + (t * L)[..., None] * d3 + (s * wd)[..., None] * sd + (-.30 * L * t**2 * 1.6 + .10 * t * L + .22 * np.abs(s) * wd)[..., None] * [0, 0, 1]
        mesh("leaf", v.reshape(-1, 3), grid_faces(16, 9), M["leaf"])


def lights():
    # late-morning sun through the window, sky light, and a warm lift from the ceiling
    engine.light("SUN", (-6, 2, 5), (-6 + 3.1, 2 + 1.75, 5 - .98), 8.5, "#ffd6a0", angle=.012)
    sky = engine.area((-3.6, 3.2, 1.6), (0, 3.6, 1.1), 2.9, 380, "#dfeaf6", 1.9)
    sky.visible_camera = False
    top = engine.area((.2, 3.6, 2.9), (.2, 3.9, 0), 2.6, 48, "#ffe7c8", 2.2)
    top.visible_camera = top.visible_glossy = False
    # the corridor spotlight on the door
    sp = engine.light("SPOT", (0, -2.15, 2.93), (0, -.20, .95), 620, "#ffdfb4", spot_size=.80, spot_blend=.28, shadow_soft_size=.03)
    fill = engine.area((0, -3.6, 2.8), (0, -2, 0), 1.4, 1.6, "#a9c0d8")
    fill.visible_camera = False
    # thin haze, only in the corridor, so the beam itself is visible
    hz = D.materials.new("haze"); hz.use_nodes = True
    t = hz.node_tree; t.nodes.clear()
    o, v = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = .035, .35
    t.links.new(v.outputs[0], o.inputs["Volume"])
    box("haze", (-1.64, -5.99, .001), (1.64, -.2, 2.949), hz, 0)
    return sp


def build(seat_y):
    M = materials()
    shell(M)
    d = door(M)
    desk(M)
    sw = exec_chair(M)
    visitor_chair(M, seat_y)
    dressing(M)
    return dict(door=d, swivel=sw, spot=lights())
