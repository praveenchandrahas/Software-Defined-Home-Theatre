"""River gorge (50-65 s): the drop has landed in a river; we fly low and fast down a slot canyon the water has cut,
sandstone walls lit from the strip of sky above, the river dark and glossy under us. Rock fins and a chockstone
pass close on the left, the right and overhead (the sound's Doppler passes). Near the end the walls part
and the picture fills with daylight, which the cut to the valleys comes out of."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import common as C
from common import T

CYCLES = dict(volume_bounces=0, transmission=2)
L = T.GORGE_SPEED * (T.GORGE_EXIT[0] - T.CANYON_ENTRY)      # length of the deep part
TOP = 42.0                                                   # depth of the gorge


def centre_x(y):
    """The river's line: it winds, so the walls keep turning across the picture."""
    return 6.0 * math.sin(y / 45.0) + 2.5 * math.sin(y / 17.0 + 1.0)


Y_END = T.GORGE_SPEED * (T.SCENES["gorge"][1] - T.CANYON_ENTRY) + 25.0   # the walls stop just past the last frame


def top_at(y):
    return TOP


def opening(y):
    """At the end the walls part into daylight: extra half-width in metres."""
    y0 = T.GORGE_SPEED * (64.0 - T.CANYON_ENTRY)                 # the last second
    return 0.0 if y < y0 else 0.02 * (y - y0) ** 2


PASS_Y = [(T.GORGE_SPEED * (tp - T.CANYON_ENTRY), side) for tp, side in T.PASSES]


def jut(side, y, z):
    """Buttresses: where a pass goes by on this side, the wall bulges in towards the camera's path."""
    s = "L" if side < 0 else "R"
    if z > 10.0:
        return 0.0
    k = 1.0 if z < 6.0 else (10.0 - z) / 4.0
    return sum(2.3 * k * math.exp(-((y - yp) / 2.2) ** 2) for yp, sd in PASS_Y if sd == s)


def cam_pos(t):
    y = T.GORGE_SPEED * (t - T.CANYON_ENTRY)
    return Vector((centre_x(y), y, 1.9 + 0.25 * math.sin(t * 1.3)))


def rock_material():
    m = bpy.data.materials.new("sandstone")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sep.inputs[0])
    # strata: bands along the height, bent by noise
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.45; wave.inputs["Distortion"].default_value = 4.0
    wave.inputs["Detail"].default_value = 3.0; wave.inputs["Detail Scale"].default_value = 1.0
    nt.links.new(geo.outputs["Position"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.5, 0.16, 0.06, 1)
    els[1].position, els[1].color = 1.0, (0.7, 0.34, 0.14, 1)
    e = els.new(0.5); e.color = (0.6, 0.22, 0.08, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    # wet at the bottom: darker and glossy within 2.5 m of the water
    mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.2; mr.inputs["From Max"].default_value = 2.5
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    dark = nt.nodes.new("ShaderNodeMix"); dark.data_type = "RGBA"
    nt.links.new(mr.outputs["Result"], dark.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], dark.inputs["A"]); dark.inputs["B"].default_value = (0.08, 0.03, 0.02, 1)
    # green on top of the land at the exit: faces that point up
    up = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], up.inputs[0])
    gr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(up.outputs["Z"], gr.inputs["Value"])
    gr.inputs["From Min"].default_value = 0.75; gr.inputs["From Max"].default_value = 0.95
    grass = nt.nodes.new("ShaderNodeMix"); grass.data_type = "RGBA"
    nt.links.new(gr.outputs["Result"], grass.inputs["Factor"])
    nt.links.new(dark.outputs["Result"], grass.inputs["A"]); grass.inputs["B"].default_value = (0.09, 0.28, 0.05, 1)
    nt.links.new(grass.outputs["Result"], p.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(mr.outputs["Result"], rough.inputs["Value"])
    rough.inputs["To Min"].default_value = 0.85; rough.inputs["To Max"].default_value = 0.18
    nt.links.new(rough.outputs["Result"], p.inputs["Roughness"])
    # grooves along the strata, and a little grain
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 3.0
    hgt = nt.nodes.new("ShaderNodeMix"); hgt.data_type = "FLOAT"; hgt.inputs["Factor"].default_value = 0.25
    nt.links.new(wave.outputs["Fac"], hgt.inputs["A"]); nt.links.new(noise.outputs["Fac"], hgt.inputs["B"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.18
    nt.links.new(hgt.outputs["Result"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def water_material():
    m = C.material("river", (0.015, 0.04, 0.045), roughness=0.06)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0, 0.35, 1.0)          # ripples stretched along the flow
    n = C.scene_frames("gorge")
    for f, y in [(1, 0.0), (n, -3.0 * n / T.FPS)]:                 # the water runs downstream at 3 m/s
        mp.inputs["Location"].default_value = (0.0, y, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def walls(sc, mat):
    """Both walls and the land above them as one mesh per side: a profile across the gorge, swept down its length."""
    ys = np.arange(-30.0, Y_END, 0.6)
    for side in (-1, 1):
        verts, rows = [], 0
        for y in ys:
            top = top_at(y)
            zs = list(np.arange(-1.0, top, 0.6)) + [top]
            prof = []
            for z in zs:
                hw = 4.2 + 0.08 * z + 0.0016 * z * z - jut(side, y, z) + opening(y)
                wob = (1.1 * math.sin(0.33 * z + 0.05 * y + side) + 0.7 * math.sin(0.19 * y + 0.11 * z)
                       + 0.35 * math.sin(0.9 * z + 0.4 * y))
                prof.append((side * (hw + wob), z))
            edge = prof[-1][0]
            for d in (2.0, 8.0, 30.0, 120.0, 500.0):                 # the land beyond the rim
                prof.append((edge + side * d, top + 0.4 * math.sin(0.07 * y + d)))
            if rows == 0:
                width = len(prof)
            prof = prof[:width] if len(prof) >= width else prof + [prof[-1]] * (width - len(prof))
            verts += [(centre_x(y) + x, y, z) for x, z in prof]
            rows += 1
        faces = []
        for r in range(rows - 1):
            for c in range(width - 1):
                a = r * width + c
                f = (a, a + 1, a + width + 1, a + width)
                faces.append(f if side > 0 else f[::-1])
        me = bpy.data.meshes.new("wall%d" % side)
        me.from_pydata(verts, [], faces)
        me.shade_smooth()
        o = C.link(bpy.data.objects.new("wall%d" % side, me), sc)
        o.data.materials.append(mat)
        print("gorge: wall %+d has %d vertices" % (side, len(verts)), flush=True)


def build(sc):
    rnd = random.Random(5)
    n = C.scene_frames("gorge")
    rock = rock_material()
    walls(sc, rock)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, L / 2 + 40, 0))
    w = bpy.context.object; w.scale = (200, Y_END + 600, 1); w.data.materials.append(water_material())
    # rock that passes close: fins standing out of the water at the sides, a chockstone overhead
    for i, (tp, side) in enumerate(T.PASSES):
        c = cam_pos(tp)
        if side != "UP":
            continue                                   # the side passes are buttresses in the walls (jut)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0,
                                              location=(c.x, c.y, c.z + T.PASS_OFFSET["UP"][2] + 1.2))
        o = bpy.context.object
        o.scale = (5.5, 1.6, 1.3); o.rotation_euler = (0, C.deg(rnd.uniform(-8, 8)), C.deg(rnd.uniform(-12, 12)))
        sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
        tex = bpy.data.textures.new("rough%d" % i, "CLOUDS"); tex.noise_scale = 0.5
        dis = o.modifiers.new("dis", "DISPLACE"); dis.texture = tex; dis.strength = 0.7
        o.data.materials.append(rock)
    # light: sun high over the rim, sky through the slot, a warm bright horizon beyond the exit
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 9.0; sun.angle = C.deg(1.5); sun.color = (1.0, 0.9, 0.78)
    so = C.link(bpy.data.objects.new("sun", sun), sc); so.rotation_euler = (C.deg(28), C.deg(-18), C.deg(10))
    bg = sc.world.node_tree.nodes["Background"]
    # sky: blue overhead, warm bright haze at the horizon (seen only as the gorge opens at the end)
    wn = sc.world.node_tree
    tc = wn.nodes.new("ShaderNodeTexCoord")
    sz = wn.nodes.new("ShaderNodeSeparateXYZ"); wn.links.new(tc.outputs["Generated"], sz.inputs[0])
    mr = wn.nodes.new("ShaderNodeMapRange"); wn.links.new(sz.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.35
    sky = wn.nodes.new("ShaderNodeMix"); sky.data_type = "RGBA"
    wn.links.new(mr.outputs["Result"], sky.inputs["Factor"])
    sky.inputs["A"].default_value = (1.6, 1.5, 1.35, 1)          # horizon, about 150 nits
    sky.inputs["B"].default_value = (0.25, 0.36, 0.6, 1)         # zenith
    wn.links.new(sky.outputs["Result"], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    # camera: low over the water, looking along the river's line a little ahead; up and out at the end
    cam = C.camera(sc, tuple(cam_pos(T.CANYON_ENTRY)), (0, 30, 1.5), lens=20, fstop=4.0, focus=15)
    tgt = C.link(bpy.data.objects.new("look", None), sc)
    for k in range(0, n + 1, 3):
        t = T.CANYON_ENTRY + k / T.FPS
        p = cam_pos(t)
        ahead = p.y + 26.0
        cam.location = p; cam.keyframe_insert("location", frame=k + 1)
        tgt.location = Vector((centre_x(ahead), ahead, p.z - 0.2))
        tgt.keyframe_insert("location", frame=k + 1)
    tr = cam.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    C.linear_all(cam); C.linear_all(tgt)
