"""The opening shot. usage: film.py W H SPP out_prefix frame [frame ...] | A-B[:step]"""
import math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np
from lib import *
import cat, engine, room

W_, H_, SPP, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
frames = []
for a in (x for x in sys.argv[5:] if not x.startswith("--")):
    if "-" in a:
        r, _, st = a.partition(":")
        x, y = map(int, r.split("-"))
        frames += range(x, y + 1, int(st or 1))
    else:
        frames.append(int(a))
N = 216
SEAT_Y = 2.52
ease = lambda a, b, f: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(max((f - a) / (b - a), 0), 1))

sc = engine.setup(W_, H_, SPP, blur=True)
R = room.build(SEAT_Y)
G = cat.build(R["swivel"])
G["root"].location = (0, -.03, room.SEAT)
G["root"].scale = (1.06,) * 3
show = lambda e, on: [setattr(o, "hide_render", not on) for o in e.children_recursive]
show(G["mouth"], False)
show(G["glasses"], False)
cam = engine.camera(26)
PATH = [(0, -4.05, 1.58), (0, -2.6, 1.58), (0, -.9, 1.58), (.16, .45, 1.58), (.62, 1.45, 1.57), (.74, 2.15, 1.50), (.42, 2.62, 1.34), (0, 2.50, 1.21)]


def pose(f):
    R["door"].rotation_euler = (0, 0, math.radians(104) * ease(4, 58, f))
    k = ease(14, 156, f) * .72 + (min(max((f - 14) / 142, 0), 1)) * .28 * ease(14, 40, f)
    p = catmull(PATH, k * (len(PATH) - 1))[0]
    walk = ease(20, 44, f) * (1 - ease(104, 138, f))
    p = p + [.010 * math.sin(f * .30) * walk, 0, .013 * math.sin(f * .60) * walk]
    cam.location = p
    t = np.array([0, room.HR_Y, 0]) + [0, 0, 0]
    yaw = math.atan2(-(t[0] - p[0]), t[1] - p[1])
    pitch = -.075 * ease(60, 110, f) * (1 - ease(128, 158, f))
    cam.rotation_euler = (math.pi / 2 + pitch, .004 * math.sin(f * .30) * walk, yaw)
    s = ease(118, 164, f)
    cam.data.shift_x, cam.data.shift_y = -.165 * s, -.035 * s
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = float(np.interp(ease(20, 120, f), [0, 1], [3.9, max(1.2, float(np.linalg.norm(t[:2] - p[:2]) - .2))]))
    cam.data.dof.aperture_fstop = 2.8
    # the chair swings round, overshoots a hair and settles
    a = ease(146, 184, f)
    over = .055 * math.sin((f - 176) * .20) * math.exp(-(f - 176) * .10) if f > 176 else 0
    R["swivel"].rotation_euler = (0, 0, math.pi * (1 - a) + over)
    lag = .20 * (ease(146, 160, f) - ease(168, 192, f))
    nod = .10 * math.sin(math.pi * ease(194, 212, f))
    G["head"].rotation_euler = (nod, .06 * ease(186, 200, f), -lag)
    blink = math.exp(-((f - 189) / 1.7) ** 2)
    for i, l in enumerate(G["lids"]):
        l.rotation_euler = (-.44 + 1.1 * blink, 0, 0)


keyed = [R["door"], R["swivel"], G["head"], cam, *G["lids"]]
lo, hi = max(0, min(frames) - 1), min(N, max(frames) + 1)
for f in range(lo, hi + 1):
    pose(f)
    for o in keyed:
        o.keyframe_insert("rotation_euler", frame=f)
    cam.keyframe_insert("location", frame=f)
    for q in ("shift_x", "shift_y"):
        cam.data.keyframe_insert(q, frame=f)
    cam.data.dof.keyframe_insert("focus_distance", frame=f)
for f in frames:
    sc.frame_set(f)
    D.objects["haze"].hide_render = cam.location.y > .1
    t = time.time()
    if __import__("os").path.exists(f"{OUT}{f:04d}.png") and "--keep" in sys.argv: continue
    engine.still(f"{OUT}{f:04d}.png")
    print("frame", f, round(time.time() - t, 1), flush=True)
