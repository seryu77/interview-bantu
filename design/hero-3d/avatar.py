"""Stills of Gembul for the live interview room. usage: avatar.py friendly|firm W H SPP [pose ...]"""
import sys
who, W, H, SPP, only = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
sys.argv = ["film.py", W, H, SPP, "out/unused", "216"]
src = open("film.py").read().split("for f in frames:")[0]        # reuse the scene, skip its render loop
exec(compile(src, "film.py", "exec"))
sc.render.use_motion_blur = False
sc.frame_set(216)
for o in keyed:
    o.animation_data_clear()
cam.data.animation_data_clear()
D.objects["haze"].hide_render = True
cam.data.lens, cam.data.shift_x, cam.data.shift_y = 32, 0, -.02
cam.data.dof.aperture_fstop = 4
firm = who == "firm"
show(G["glasses"], firm)
if firm:                                                          # charcoal suit
    for n in G["mats"]["suit"].node_tree.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color, n.color_ramp.elements[1].color = srgb("#121315"), srgb("#232528")
    G["mats"]["lapel"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#0f1012")
rest = -.30 if firm else -.50
#        mouth  lid   head pitch, roll, yaw
POSES = dict(rest=(0, rest, 0, 0, 0), talk1=(.55, rest, -.01, 0, 0), talk2=(1, rest - .05, -.03, 0, 0), blink=(0, .72, 0, 0, 0),
             listen=(0, rest - .12, .03, .11, .04), think=(0, rest + .12, -.10, -.09, -.24))
for name in only or POSES:
    m, lid, pitch, roll, yaw = POSES[name]
    show(G["mouth"], m > 0)
    G["mouth"].scale = (.8 + .25 * m, 1, max(m, .01))
    for l in G["lids"]:
        l.rotation_euler = (lid, 0, 0)
    G["head"].rotation_euler = (pitch, roll, yaw)
    engine.still(f"out/avatar/{who}-{name}.png")
    print("pose", who, name, flush=True)
