"""Sea (58.2-76.6 s): out of the gorge's bright haze, low and fast over open sea towards the setting sun. The camera
slows to a glide as the sun touches the water, then tilts up and climbs with the warm air, faster and faster, into
the cloud layer (the join to the space scene happens inside it).

Starts as the gorge ends: 1.9 m above the water at 24 m/s, heading along +y into haze."""
import math
import bpy
from mathutils import Vector
import common as C
from common import T
from scenes import parts as P

CYCLES = dict(volume_bounces=1, volume_step=8.0, transmission=2)
LAYER = (900.0, 1500.0)       # the cloud layer we climb into (the climb ends at about 1,140 m)


def speed(t):
    s0, s1 = T.SEA_SLOW
    return 24.0 - 18.0 * P.smooth((t - s0) / (s1 - s0))


def build(sc):
    a, b, _ = T.SCENES["sea"]
    n = C.scene_frames("sea")
    tf = lambda f: a + (f - 1) / T.FPS
    # the path: integrate the speed along +y; the climb bends it upwards
    ys, zs, y, z = [], [], 0.0, 1.9
    c0, c1 = T.CLIMB
    for f in range(1, n + 2):
        t = tf(f)
        k = P.smooth((t - c0) / (c1 - c0))
        vz = 4.0 + 420.0 * k ** 2.5 if t > c0 else 0.0                # climbing faster and faster
        ys.append(y); zs.append(z + 2.6 * P.smooth((t - a) / 2.0))          # up from the gorge's 1.9 m to 4.5 m
        y += speed(t) / T.FPS * (1 - 0.6 * k)
        z += vz / T.FPS
    path = lambda f: Vector((0.0, ys[f - 1], zs[f - 1]))
    # the sea
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
    sea = bpy.context.object
    oc = sea.modifiers.new("ocean", "OCEAN")
    oc.geometry_mode = "GENERATE"; oc.spatial_size = 240; oc.resolution = 14; oc.repeat_x = 8; oc.repeat_y = 8
    oc.wave_scale = 0.35; oc.choppiness = 1.2; oc.wind_velocity = 9.0; oc.wave_alignment = 0.3
    sea.location = (-960, -400, 0)
    for f, tm in [(1, 0.0), (n, (b - a))]:
        oc.time = tm; oc.keyframe_insert("time", frame=f)
    C.linear_all(sea)
    wm = bpy.data.materials.new("seawater"); wm.use_nodes = True
    pb = wm.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.01, 0.025, 0.035, 1); pb.inputs["Roughness"].default_value = 0.06
    pb.inputs["IOR"].default_value = 1.33
    sea.data.materials.append(wm)
    # sky and sun: the sun ahead, low, touching the sea at about 67 s; after that it glows from below the horizon
    sky, bg = P.sky_model(sc, altitude=2.0, sun_elev=2.5, sun_heading=0.0, strength=0.12, sun_intensity=0.015)
    sun, li = P.sun_lamp(sc, 2.5, 0.0, 2.0)
    fr = lambda t: T.scene_frame("sea", t)
    P.key_node(sky, "sun_elevation", [(1, math.radians(2.5)), (fr(67.0), math.radians(0.0)), (n, math.radians(-1.6))])
    P.key_node(sky, "altitude", [(fr(c0), 2.0), (n, LAYER[0])])
    # after sunset the lamp stays on, below the horizon: it lights only what faces down - the clouds' undersides
    for f, el, e in [(1, 2.5, 0.7), (fr(67.0), 0.0, 0.2), (fr(68.5), -0.8, 0.35), (n, -1.6, 0.35)]:
        d = Vector((0.0, math.cos(math.radians(el)), math.sin(math.radians(el))))
        sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sun.keyframe_insert("rotation_euler", frame=f)
        li.energy = e; li.keyframe_insert("energy", frame=f)
        li.color = (1.0, 0.85, 0.7) if el >= 0 else (1.0, 0.5, 0.3); li.keyframe_insert("color", frame=f)
    C.linear_all(sky.id_data)
    # the gorge's haze, clearing over the first two seconds of open water
    hm, hv = C.volume("haze", density=0.06, color=(1.0, 0.95, 0.88))
    hv.inputs["Emission Color"].default_value = (1.0, 0.93, 0.82, 1); hv.inputs["Emission Strength"].default_value = 0.03
    hz = P.slab(sc, "haze", -5, 60, 1, hm, center=(0, 30))
    hz.scale = (300, 90, 65)
    # the cloud layer above, warm from the sunset beneath it
    # broken cumulus above, lit from beneath by the sun just below the horizon; we end inside one of them
    P.cumulus(sc, "layer", LAYER[0], LAYER[1], 12000, density=0.025, color=(0.95, 0.88, 0.86), coverage=0.5, scale=0.0012,
              glow=((0.55, 0.45, 0.5), 0.0003), core=(path(n), 160.0), center=(0, 1000))
    cam = C.camera(sc, tuple(path(1)), (0, 40, 1.5), lens=20)
    cam.data.clip_start = 0.1; cam.data.clip_end = 1.0e6
    lens = cam.data
    for f, L in [(1, 20.0), (fr(63.0), 28.0)]:
        lens.lens = L; lens.keyframe_insert("lens", frame=f)

    def look(f):
        t = tf(f)
        k = P.smooth((t - c0) / 4.5)
        return path(f) + Vector((0.0, 1.0, -0.02)).lerp(Vector((0.0, 1.0, 0.62)), k) * 40.0   # about 32 deg up: horizon below, cloud above
    P.look_along(cam, sc, path, look, n)
