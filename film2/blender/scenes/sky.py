"""Sky (26.8-44 s): inside the storm cloud, lit from within by the five strikes (each light sits in the direction its
thunder comes from). The drop forms beside us, grows heavy and falls; the camera falls with it out of the cloud base,
the river far below rushing up; at DROP_HIT the drop hits the water and the camera plunges after it (spray fills the
frame: the join to the gorge)."""
import math
import random
import bpy
from mathutils import Vector
import common as C
from common import T
from scenes import parts as P

CYCLES = dict(volume_bounces=1, volume_step=4.0)
BASE = 600.0
Z_IN = 650.0          # where the camera is in the cloud (rise ends here)


def river_x(y):
    return 40.0 * math.sin(y / 260.0) + 12.0 * math.sin(y / 90.0 + 0.7) - 12.0 * math.sin(0.7)


def cam_z(t):
    f0, hit = T.DROP_FALL[0], T.DROP_HIT
    if t < f0:
        return Z_IN + 4.0 * (t - T.SCENES["sky"][0])                 # drifting up in the cloud
    top = Z_IN + 4.0 * (f0 - T.SCENES["sky"][0])
    x = (t - f0) / (hit - f0)
    z = top - (top - 1.5) * (x ** 1.6)                               # accelerating fall, ending just above the water
    return max(z, -3.0) if t <= hit else 1.5 - 30.0 * (t - hit)     # then plunging in


def build(sc):
    a, b, _ = T.SCENES["sky"]
    n = C.scene_frames("sky")
    tf = lambda f: a + (f - 1) / T.FPS
    fr = lambda t: T.scene_frame("sky", t)
    w = sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = (0.14, 0.15, 0.18, 1)
    P.sun_lamp(sc, 70, 20, 3.0, (0.85, 0.9, 1.0))
    P.slab(sc, "cloud", BASE, BASE + 900, 6000, P.cloud_material(density=0.05))
    P.underside(sc, BASE - 5, 8000, 2.0e8)
    # ground and river, dim grey daylight under the storm; the river picks up the cloud's light
    P.valley_terrain(sc, river_x)
    verts, faces = [], []
    ys = [y for y in range(-2500, 2501, 20)]
    for i, y in enumerate(ys):
        x = river_x(y)
        verts += [(x - 30, y, 0.0), (x + 30, y, 0.0)]
        if i:
            k = 2 * i
            faces.append((k - 2, k - 1, k + 1, k))
    me = bpy.data.meshes.new("river"); me.from_pydata(verts, [], faces); me.update()
    river = C.link(bpy.data.objects.new("river", me), sc)
    river.data.materials.append(P.ripples(C.material("water", (0.03, 0.04, 0.04), roughness=0.04, metallic=0.0, emission=0.0)))
    # lightning: a light inside the cloud in each strike's direction, one flash each
    for i, (ts, az, el) in enumerate(T.STRIKES):
        f0 = fr(ts)
        li = bpy.data.lights.new("strike%d" % i, "POINT"); li.color = (0.85, 0.9, 1.0); li.shadow_soft_size = 20
        lo = C.link(bpy.data.objects.new("strike%d" % i, li), sc)
        lo.location = Vector((0, 0, cam_z(ts))) + Vector(T.polar(az, el, 140.0))
        big = 3.0 if abs(el) > 70 else 1.0
        for f, e in [(f0 - 1, 0), (f0, 4.0e7 * big), (f0 + 2, 1.2e7 * big), (f0 + 7, 0)]:
            li.energy = e; li.keyframe_insert("energy", frame=f)
    # droplets forming in the cloud around us
    rnd = random.Random(5)
    dm, _ = C.emissive("droplet", (0.7, 0.8, 0.95), 0.4)
    for k in range(220):
        p = Vector((rnd.uniform(-4, 4), rnd.uniform(-1, 6), rnd.uniform(-2, 4)))
        if p.length < 1.0:
            continue
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, segments=8, ring_count=4, location=(p.x, p.y, Z_IN + p.z))
        o = bpy.context.object; o.data.materials.append(dm)
        for f in (1, fr(T.DROP_FALL[0])):
            o.location.z = Z_IN + p.z + 4.0 * (f - 1) / T.FPS
            o.keyframe_insert("location", frame=f)
    # rain below the cloud
    P.rain(sc, 30000, 16, -30, BASE + 40, 9.0, (1, n), length=0.7, strength=0.18)
    # the drop: appears beside us, grows, then falls just ahead of the camera and hits the river at DROP_HIT
    g, ge = P.drop(sc, 0.022, 30.0)
    f_form, f_fall, f_hit = fr(T.DROP_FALL[0] - 1.5), fr(T.DROP_FALL[0]), fr(T.DROP_HIT)
    for f, s in [(1, 30), (f_form, 30), (f_fall, 45), (f_hit - 1, 45), (f_hit, 120), (f_hit + 3, 120)]:
        ge.inputs["Strength"].default_value = s; ge.inputs["Strength"].keyframe_insert("default_value", frame=f)
    hit_xy = Vector((river_x(0.0), 0.0))

    def drop_at(t):
        if t < T.DROP_FALL[0]:
            k = P.smooth((t - a) / 2.5)                               # from just above us (where the rise left it)
            return Vector((0.0, 0.75, 4.3)).lerp(Vector((0.0, 3.0, 1.55)), k) + Vector((0.0, 0.0, cam_z(t)))   # to ahead, under the centre
        x = P.smooth((t - T.DROP_FALL[0]) / (T.DROP_HIT - T.DROP_FALL[0]))
        lead = -1.55 + 9.15 * P.smooth((t - T.DROP_FALL[0]) / 1.6)     # from just under the centre to well below us
        xy = Vector((0.0, 3.0)).lerp(hit_xy, x)
        return Vector((xy.x, xy.y, max(0.0, cam_z(t) - lead)))
    for f in range(1, n + 1):
        g.location = drop_at(tf(f)); g.keyframe_insert("location", frame=f)
    cam = C.camera(sc, (0, 0, Z_IN), (0, 10, Z_IN + 6), lens=24)
    cam.data.clip_start = 0.1; cam.data.clip_end = 1.0e6

    def pos(f):
        t = tf(f)
        if t < T.DROP_FALL[0]:
            return Vector((0.0, 0.0, cam_z(t)))
        x = P.smooth((t - T.DROP_FALL[0]) / (T.DROP_HIT - T.DROP_FALL[0]))
        xy = Vector((0.0, 0.0)).lerp(hit_xy + Vector((0.0, -0.8)), x)
        return Vector((xy.x, xy.y, cam_z(t)))

    def look(f):
        """Before the fall: up and forward in the cloud. As it falls: on the drop, so the camera tips over with it.
        Then: down past the drop to the river."""
        t = tf(f)
        start = Vector((0.0, 0.5, 1.0))                               # as the rise ended: up, at the drop
        up = Vector((0.0, 1.0, 0.6))                                  # forward and up, in the cloud
        down = Vector((0.0, 0.35, -1.0))                              # down past the drop to the river
        base = start.lerp(up, P.smooth((t - a) / 2.5)).normalized()
        at_drop = (drop_at(t) - pos(f)).normalized()
        k_on = P.smooth((t - T.DROP_FALL[0] + 0.5) / 0.5)              # swing onto the drop as it lets go
        k_down = P.smooth((t - T.DROP_FALL[0] - 1.6) / 1.2)            # then settle into looking down
        d = base.lerp(at_drop, k_on).lerp(down.normalized(), k_down)
        k_up = P.smooth((t - T.DROP_HIT - 0.12) / 0.75)                 # under water: turn towards the surface
        d = d.lerp(Vector((0.0, 1.0, 0.25)).normalized(), k_up)
        return pos(f) + d
    P.look_along(cam, sc, pos, look, n)
    # the plunge: a splash, then under the water, turning up towards the light (the gorge fades in as we surface)
    P.underwater(cam, sc, f_hit, n, T.FPS)
