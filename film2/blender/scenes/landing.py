"""The landing (85.5-99 s): the drop comes home. Out of the dark, in silence, it falls onto a sheet of black glass
(the screen). It lands with a thump; four rings spread across the glass, each with a solo thump and a pulse of
light; on the fifth beat the crown bursts into droplets that fly out past the viewer, pulsing with the thumps."""
import math
import random

import bpy
from mathutils import Vector

import common as C
from common import T

CYCLES = dict(volume_bounces=1, transmission=6)
HIT_AT = Vector((0.0, 0.0, 0.0))
FALL_FROM = 2.3                                   # metres above the glass when it comes into view


def f_of(t):
    return T.scene_frame("landing", t)


def build(sc):
    rnd = random.Random(23)
    n = C.scene_frames("landing")
    hit = f_of(T.HIT)
    # the glass: black, glossy, a faint ripple
    glass = C.material("screen", (0.004, 0.004, 0.006), roughness=0.03)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.object.data.materials.append(glass)
    # the drop, falling
    water = C.material("water", (0.85, 0.95, 1.0), roughness=0.02, transmission=1.0, ior=1.33)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, segments=32, ring_count=16)
    glint = C.material("glint", (0.85, 0.95, 1.0), roughness=0.02, transmission=1.0, ior=1.33,
                       emission=0.8, emission_color=(0.75, 0.88, 1.0))   # it catches the light as it falls
    drop = bpy.context.object; drop.data.materials.append(glint)
    t0 = T.SCENES["landing"][0]
    for k in range(0, hit + 1):
        t = t0 + (k - 1) / T.FPS
        x = (t - t0) / (T.HIT - t0)
        z = FALL_FROM * (1 - x * x) + 0.07                  # accelerating, as if falling
        drop.location = (0, 0, z); drop.scale = (1, 1, 1.25)
        drop.keyframe_insert("location", frame=max(1, k)); drop.keyframe_insert("scale", frame=max(1, k))
    drop.hide_render = False; drop.keyframe_insert("hide_render", frame=hit - 1)
    drop.hide_render = True; drop.keyframe_insert("hide_render", frame=hit)
    # rings: one when it lands, then one per solo thump, spreading out over the glass and fading
    for i, t in enumerate([T.HIT] + T.RINGS):
        f = f_of(t)
        m, e = C.emissive("ring%d" % i, (0.75, 0.85, 1.0), 0)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=128, minor_segments=8,
                                         location=(0, 0, 0.005))
        o = bpy.context.object; o.data.materials.append(m)
        for ff, r, s in [(f - 1, 0.01, 0.0), (f, 0.05, 6.0), (f + 12, 0.9, 2.0), (f + 48, 3.2, 0.4), (f + 96, 6.0, 0.0)]:
            o.scale = (r, r, 1); o.keyframe_insert("scale", frame=max(1, ff))
            e.inputs["Strength"].default_value = s; e.inputs["Strength"].keyframe_insert("default_value", frame=max(1, ff))
            if ff == f - 1:
                o.hide_render = True; o.keyframe_insert("hide_render", frame=max(1, ff))
            elif ff == f:
                o.hide_render = False; o.keyframe_insert("hide_render", frame=ff)
    # the burst: droplets thrown up and out of the crown, many towards and past the camera
    burst = f_of(T.BURST)
    spark = C.material("spark", (0.9, 0.95, 1.0), roughness=0.05, emission=1.2, emission_color=(1.0, 0.85, 0.6))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.012)
    proto = bpy.context.object; proto.data.materials.append(water)
    for i in range(1800):
        o = proto.copy(); C.link(o, sc)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = spark if rnd.random() < 0.08 else water
        a = rnd.uniform(0, 2 * math.pi)
        towards = rnd.random() < 0.45                           # these come at the viewer
        if towards:
            a = -math.pi / 2 + rnd.uniform(-0.9, 0.9)
        up = rnd.uniform(0.25, 1.1)
        v = Vector((math.cos(a), math.sin(a), up)).normalized() * rnd.uniform(1.5, 4.5) * (1.6 if towards else 1.0)
        s = rnd.uniform(0.4, 1.8)
        o.scale = (s, s, s)
        start = HIT_AT + Vector((0, 0, 0.02))
        C.key(o, 1, location=start)
        C.key(o, burst - 1, location=start)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=burst)
        for dt in (0.15, 0.5, 1.2, 2.5, (n - burst) / T.FPS):     # thrown, then slowing as if the air were thick
            k = 1.0 - math.exp(-dt / 0.9)
            reach = 2.2 if towards else 0.9                     # the ones coming at us fly on past the camera
            p = start + v * reach * k + Vector((0, 0, -0.03 * dt * dt))
            C.key(o, min(n, burst + int(dt * T.FPS)), location=p)
    bpy.data.objects.remove(proto)
    # light: a key from above for the falling drop, and a core at the impact that pulses with every thump
    key = bpy.data.lights.new("key", "SPOT"); key.spot_size = C.deg(25); key.spot_blend = 0.6; key.energy = 400
    key.color = (0.8, 0.88, 1.0); key.shadow_soft_size = 0.3
    ko = C.link(bpy.data.objects.new("key", key), sc); C.aim(ko, (1.2, 1.5, 5.0), (0, 0, 1.0))
    for f, en in [(1, 0.0), (f_of(t0 + 0.9), 400.0)]:      # out of the dark: the light comes up, it does not switch on
        key.energy = en; key.keyframe_insert("energy", frame=f)
    core = bpy.data.lights.new("core", "POINT"); core.color = (1.0, 0.8, 0.55); core.shadow_soft_size = 0.2
    co = C.link(bpy.data.objects.new("core", core), sc); co.location = (0, 0, 0.35); core.shadow_soft_size = 0.35
    core.specular_factor = 0.0                    # no mirror image of the light itself in the black glass
    keys = [(1, 0), (hit - 1, 0), (hit, 90), (hit + 10, 6)]
    for t in T.THUMPS:
        f = f_of(t)
        keys += [(f - 1, 6), (f, 60 if t < T.BURST else 45), (f + 8, 8)]
    keys.append((n, 3))
    for f, en in sorted(keys):
        core.energy = en; core.keyframe_insert("energy", frame=max(1, f))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1, 2))
    hz = bpy.context.object; hz.scale = (20, 20, 8)
    hz.data.materials.append(C.volume("mist", density=0.003, anisotropy=0.5)[0])
    # camera: low, looking across the glass at the landing point; a jolt on the landing and the burst
    home = (0.0, -3.6, 0.75)
    cam = C.camera(sc, home, (0, 0, 0.8), lens=32)
    C.key(cam, 1, location=home)
    for t, a in [(T.HIT, 0.03)] + [(t, 0.012) for t in T.RINGS] + [(T.BURST, 0.06)]:
        f = f_of(t)
        C.key(cam, f, location=(home[0] + rnd.uniform(-a, a), home[1] + rnd.uniform(-a, a), home[2] + rnd.uniform(-a, a)))
        C.key(cam, f + 3, location=home)
    C.key(cam, n, location=(home[0], home[1] + 0.6, home[2] + 0.1))
