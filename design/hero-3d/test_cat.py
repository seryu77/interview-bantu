import sys, math, time
sys.path.insert(0, ".")
from lib import *
import cat, engine
engine.setup(900, 900, 48)
c = cat.build(density=float(sys.argv[1]) if len(sys.argv) > 1 else 1)
for l in c["lids"]: l.rotation_euler[0] = -.62
g, _ = mat("bg", "#7d857c", .9)
box("floor", (-3, -3, -.1), (3, 3, -.03), g, 0); box("wall", (-3, 1, -1), (3, 1.1, 4), g, 0)
engine.area((-1.6, -1.8, 1.8), (0, 0, .4), 1.2, 70, "#ffe9cf"); engine.area((2, -1, .9), (0, 0, .4), 1.5, 14, "#cfe0ff"); engine.area((.8, 1, 1.6), (0, 0, .5), .5, 25, "#ffffff")
cam = engine.camera(50); 
for i, a in enumerate((0, 38)):
    r = 1.95; k = math.radians(a)
    cam.location = (r * math.sin(k), -r * math.cos(k), .55); engine.aim(cam, (0, 0, .40)); t = time.time(); engine.still(f"out/cat{i}.png"); print("time", time.time() - t)
