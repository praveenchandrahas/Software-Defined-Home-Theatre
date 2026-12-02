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
    y0 = T.GORGE_SPEED * (T.GORGE_EXIT[1] - 1.0 - T.CANYON_ENTRY)   # the last second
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
    return Vector((centre_x(y), y, 1.9 + 0.25 * math.sin((t - T.CANYON_ENTRY + 50.0) * 1.3)))   # same bob as M1.2


def rock_material():
    """Sandstone: layers that wander and vary in spacing (two band textures, warped by a large noise), colour
    patches, dark streaks running down the walls, shadow in the hollows, darker and glossy where it is wet."""
    m = bpy.data.materials.new("sandstone")
    m.use_nodes = True
    nt = m.node_tree
    N, L_ = nt.nodes.new, nt.links.new
    p = nt.nodes["Principled BSDF"]
    geo = N("ShaderNodeNewGeometry")
    sep = N("ShaderNodeSeparateXYZ"); L_(geo.outputs["Position"], sep.inputs[0])
    # warp the position so the layers bend and bunch
    warp = N("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.05; warp.inputs["Detail"].default_value = 2.0
    L_(geo.outputs["Position"], warp.inputs["Vector"])
    ws = N("ShaderNodeVectorMath"); ws.operation = "SCALE"; ws.inputs["Scale"].default_value = 7.0
    L_(warp.outputs["Color"], ws.inputs[0])
    wp = N("ShaderNodeVectorMath"); wp.operation = "ADD"
    L_(geo.outputs["Position"], wp.inputs[0]); L_(ws.outputs["Vector"], wp.inputs[1])
    waves = []
    for scale, dist in ((0.32, 2.5), (1.3, 3.5)):
        w = N("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
        w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = dist
        w.inputs["Detail"].default_value = 2.0
        L_(wp.outputs["Vector"], w.inputs["Vector"]); waves.append(w)
    mixw = N("ShaderNodeMix"); mixw.data_type = "FLOAT"; mixw.inputs["Factor"].default_value = 0.35
    L_(waves[0].outputs["Fac"], mixw.inputs["A"]); L_(waves[1].outputs["Fac"], mixw.inputs["B"])
    ramp = N("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.52, 0.19, 0.07, 1)
    els[1].position, els[1].color = 1.0, (0.70, 0.38, 0.17, 1)
    for pos, col in ((0.25, (0.62, 0.26, 0.10)), (0.45, (0.66, 0.31, 0.12)), (0.7, (0.57, 0.22, 0.085))):
        e = els.new(pos); e.color = col + (1,)
    L_(mixw.outputs["Result"], ramp.inputs["Fac"])
    # paler patches
    patch = N("ShaderNodeTexNoise"); patch.inputs["Scale"].default_value = 0.09; patch.inputs["Detail"].default_value = 3.0
    pr = N("ShaderNodeMapRange"); L_(patch.outputs["Fac"], pr.inputs["Value"])
    pr.inputs["From Min"].default_value = 0.5; pr.inputs["From Max"].default_value = 0.75
    pr.inputs["To Max"].default_value = 0.45
    pale = N("ShaderNodeMix"); pale.data_type = "RGBA"; L_(pr.outputs["Result"], pale.inputs["Factor"])
    L_(ramp.outputs["Color"], pale.inputs["A"]); pale.inputs["B"].default_value = (0.8, 0.58, 0.36, 1)
    # dark streaks down the walls: noise stretched along the height
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 1.6, 0.06)
    L_(geo.outputs["Position"], mp.inputs["Vector"])
    st = N("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 1.0; st.inputs["Detail"].default_value = 4.0
    L_(mp.outputs["Vector"], st.inputs["Vector"])
    sr = N("ShaderNodeMapRange"); L_(st.outputs["Fac"], sr.inputs["Value"])
    sr.inputs["From Min"].default_value = 0.55; sr.inputs["From Max"].default_value = 0.7
    sr.inputs["To Max"].default_value = 0.5
    streak = N("ShaderNodeMix"); streak.data_type = "RGBA"; streak.blend_type = "MULTIPLY"
    L_(sr.outputs["Result"], streak.inputs["Factor"])
    L_(pale.outputs["Result"], streak.inputs["A"]); streak.inputs["B"].default_value = (0.35, 0.22, 0.16, 1)
    # No Ambient Occlusion node for shadow in the hollows: the path tracing already shades them, and on NVIDIA/OptiX
    # an AO (or Bevel) node switches every shader to Cycles' slower ray-tracing-in-shader kernel. It made this the
    # one scene 8x slower than the rest on an RTX 4090 (2026-12-02); without it the frame changes by about 3% (CPU check).
    # wet at the bottom: darker and glossy within 2.5 m of the water
    mr = N("ShaderNodeMapRange"); L_(sep.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.2; mr.inputs["From Max"].default_value = 2.5
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    dark = N("ShaderNodeMix"); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
    L_(mr.outputs["Result"], dark.inputs["Factor"])
    L_(streak.outputs["Result"], dark.inputs["A"]); dark.inputs["B"].default_value = (0.3, 0.22, 0.18, 1)
    L_(dark.outputs["Result"], p.inputs["Base Color"])
    rough = N("ShaderNodeMapRange"); L_(mr.outputs["Result"], rough.inputs["Value"])
    rough.inputs["To Min"].default_value = 0.82; rough.inputs["To Max"].default_value = 0.15
    L_(rough.outputs["Result"], p.inputs["Roughness"])
    # relief: grooves along the fine layers, and grain
    grain = N("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 9.0; grain.inputs["Detail"].default_value = 4.0
    hgt = N("ShaderNodeMix"); hgt.data_type = "FLOAT"; hgt.inputs["Factor"].default_value = 0.3
    L_(waves[1].outputs["Fac"], hgt.inputs["A"]); L_(grain.outputs["Fac"], hgt.inputs["B"])
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.05
    L_(hgt.outputs["Result"], bump.inputs["Height"]); L_(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def water_material():
    """Dark green-brown river water: two scales of ripple running downstream, a little rougher in places."""
    m = C.material("river", (0.008, 0.02, 0.016), roughness=0.05)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeNewGeometry")                     # world position: the plane is scaled hugely
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Position"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0, 0.4, 1.0)            # ripples stretched along the flow
    n = C.scene_frames("gorge")
    for f, y in [(1, 0.0), (n, -3.0 * n / T.FPS)]:                 # the water runs downstream at 3 m/s
        mp.inputs["Location"].default_value = (0.0, y, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    big = nt.nodes.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.9; big.inputs["Detail"].default_value = 3.0
    small = nt.nodes.new("ShaderNodeTexNoise"); small.inputs["Scale"].default_value = 7.0; small.inputs["Detail"].default_value = 5.0
    for t_ in (big, small):
        nt.links.new(mp.outputs["Vector"], t_.inputs["Vector"])
    h = nt.nodes.new("ShaderNodeMix"); h.data_type = "FLOAT"; h.inputs["Factor"].default_value = 0.4
    nt.links.new(big.outputs["Fac"], h.inputs["A"]); nt.links.new(small.outputs["Fac"], h.inputs["B"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.04                 # Blender 5 defaults to 1 mm, which shows nothing
    nt.links.new(h.outputs["Result"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    rr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(big.outputs["Fac"], rr.inputs["Value"])
    rr.inputs["To Min"].default_value = 0.02; rr.inputs["To Max"].default_value = 0.14
    nt.links.new(rr.outputs["Result"], p.inputs["Roughness"])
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
                       + 0.35 * math.sin(0.9 * z + 0.4 * y) + 0.22 * math.sin(1.7 * z - 0.23 * y + 2 * side)
                       + 0.12 * math.sin(2.9 * z + 0.61 * y))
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
        sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 0; sub.render_levels = 1
        tex = bpy.data.textures.new("relief%d" % side, "CLOUDS"); tex.noise_scale = 1.1; tex.noise_depth = 3
        dis = o.modifiers.new("relief", "DISPLACE"); dis.texture = tex; dis.strength = 0.3; dis.texture_coords = "GLOBAL"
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
