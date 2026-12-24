"""Cycles settings, lights and camera."""
import bpy
from mathutils import Vector
from lib import srgb, C, D


def setup(w, h, spp, blur=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", spp, True, .03
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 5, 4, 6, 8
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 6, False, False
    c.use_light_tree = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = blur, .4
    s.render.fps = 24
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = .35
    try:
        s.view_settings.look = "AgX - Medium High Contrast"
    except TypeError as e:
        print(e)
    w_ = bpy.data.worlds.new("w")
    s.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs[0].default_value = (.05, .06, .07, 1)
    w_.node_tree.nodes["Background"].inputs[1].default_value = .3
    return s


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(kind, loc, target, power, color, **kw):
    l = D.lights.new(kind.lower(), kind)
    l.energy, l.color = power, srgb(color)[:3]
    for k, v in kw.items():
        setattr(l, k, v)
    o = D.objects.new(kind.lower(), l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    return o


def area(loc, target, size, power, color, size_y=None):
    kw = dict(size=size)
    if size_y:
        kw.update(shape="RECTANGLE", size_y=size_y)
    return light("AREA", loc, target, power, color, **kw)


def camera(lens=26):
    c = D.cameras.new("cam")
    c.lens, c.clip_start = lens, .02
    o = D.objects.new("cam", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def still(path):
    bpy.context.scene.render.filepath = str(__import__("pathlib").Path(path).resolve())
    bpy.ops.render.render(write_still=True)
