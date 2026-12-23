"""Animated 3D title as transparent PNG frames. Run inside Blender:
blender -b --factory-startup --python-exit-code 1 -P title3d.py -- --lines "STOP|SCROLLING" --out WS/public/my-reel/title"""
import argparse, math, os, sys, time
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument("--lines", required=True, help="lines split by |"); p.add_argument("--out", required=True)
p.add_argument("--at", help="frame each line lands, e.g. 0,8"); p.add_argument("--colors", default="f5f5ff|ff2e63")
p.add_argument("--frames", type=int, default=30); p.add_argument("--size", default="1080x1920"); p.add_argument("--font")
p.add_argument("--only", type=int, help="render one frame as a test")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
lines = a.lines.split("|"); at = [int(x) for x in a.at.split(",")] if a.at else [i * 8 for i in range(len(lines))]
if len(at) != len(lines): sys.exit("--at needs one number per line")
W, H = map(int, a.size.split("x")); os.makedirs(a.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version < (5, 0, 0) and bpy.app.version >= (4, 2, 0) else "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.25, .2, .4, 1); bg.inputs[1].default_value = .6
font = next((bpy.data.fonts.load(f) for f in (a.font, "C:/Windows/Fonts/seguibl.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf") if f and os.path.isfile(f)), None)
root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)


def material(hexa):
    m = bpy.data.materials.new(hexa); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = [(int(hexa[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .25; return m


def light(loc, energy, size, col):
    l = bpy.data.lights.new("l", "AREA"); l.energy = energy; l.size = size; l.color = col
    o = bpy.data.objects.new("l", l); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)


objs, cols, z = [], a.colors.split("|"), 0.0
for i, s in enumerate(lines):
    c = bpy.data.curves.new(s, "FONT"); c.body = s; c.align_x = c.align_y = "CENTER"; c.extrude = .16; c.bevel_depth = .025; c.bevel_resolution = 3
    if font: c.font = font
    c.materials.append(material(cols[i % len(cols)])); o = bpy.data.objects.new(s, c); sc.collection.objects.link(o)
    bpy.context.view_layer.update(); k = min(4.2 / o.dimensions.x, 1.9 / o.dimensions.y); h = o.dimensions.y * k
    o.rotation_euler = (math.pi / 2, 0, 0); o.parent = root; objs.append([o, k, z - h / 2]); z -= h + .25
for o in objs: o[0].location = (0, 0, o[2] - (z + .25) / 2)
light((-4, -6, 5), 294, 3, (1, 1, 1)); light((5, -3, 1), 210, 2, (1, .35, .7)); light((-5, -2, -3), 147, 2, (.2, .6, 1))
cam = bpy.data.cameras.new("c"); cam.lens = 50; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 20.25
co = bpy.data.objects.new("c", cam); co.location = (0, -13.5 * max(1, W / H * .9), 0); co.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(co); sc.camera = co


def back(x):  # ease out with a small overshoot
    x = max(0, min(1, x)) - 1; return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


t = time.time(); frames = [a.only] if a.only is not None else range(a.frames)
for f in frames:
    for i, (o, k, _) in enumerate(objs):
        e = back((f - at[i] + 1) / 8); o.hide_render = f < at[i]
        if i == 0: o.scale = (k * (2.5 - 1.5 * e),) * 3
        else: o.scale = (k * max(.01, e),) * 3; o.rotation_euler[0] = math.pi / 2 - math.radians(100) * (1 - e)
    x = f / max(1, a.frames - 1); root.rotation_euler = (math.radians(8), 0, math.radians(-42 + 56 * (1 - (1 - x) ** 3)))
    sc.render.filepath = os.path.join(os.path.abspath(a.out), f"{f:03d}.png"); bpy.ops.render.render(write_still=True)
print(f"TITLE {len(frames)} frames in {time.time() - t:.0f}s")
