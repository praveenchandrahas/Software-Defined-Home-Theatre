"""Rise (19.2-30.4 s): above the room's ceiling, the drop leads us up through the dark, rain falling past, into
the base of the storm cloud. It starts as the echo scene ends (looking up, the drop near the centre, black around it)
and ends inside the cloud, where the sky scene begins."""
import math
import bpy
from mathutils import Vector
import common as C
from common import T
from scenes import parts as P

CYCLES = dict(volume_bounces=1, volume_step=4.0)
BASE = 600.0          # cloud base, metres above the start


def cam_z(t):
    """Slow at first (lifting out of the room), then faster: reaches the cloud base at CLOUD_BASE_AT."""
    x = (t - T.SCENES["rise"][0]) / (T.CLOUD_BASE_AT - T.SCENES["rise"][0])
    return BASE * max(0.0, x) ** 2.2


def build(sc):
    a, b, _ = T.SCENES["rise"]
    n = C.scene_frames("rise")
    tf = lambda f: a + (f - 1) / T.FPS
    w = sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = (0.1, 0.11, 0.13, 1)          # dim grey daylight under a storm
    sun, _ = P.sun_lamp(sc, 70, 20, 3.0, (0.85, 0.9, 1.0))         # daylight above the cloud, mostly blocked by it
    P.slab(sc, "cloudbase", BASE, BASE + 900, 6000, P.cloud_material(density=0.05))
    ul, uli = P.underside(sc, BASE - 5, 8000, 2.0e8)
    # out of the dark above the room's ceiling: the daylight under the storm comes up over the first seconds
    up = T.scene_frame("rise", a + 3.0)
    for f, k in [(1, 0.0), (T.scene_frame("rise", a + 0.5), 0.0), (up, 1.0)]:
        w.inputs["Strength"].default_value = k; w.inputs["Strength"].keyframe_insert("default_value", frame=f)
        uli.energy = 2.0e8 * k; uli.keyframe_insert("energy", frame=f)
    ro, re = P.rain(sc, 30000, 14, -30, BASE + 40, 9.0, (1, n), length=0.7, strength=0.18)
    for f, s in [(1, 0.0), (T.scene_frame("rise", a + 0.5), 0.0), (up, 0.18)]:
        re.inputs["Strength"].default_value = s; re.inputs["Strength"].keyframe_insert("default_value", frame=f)
    g, ge = P.drop(sc, 0.03, 30.0)

    def drop_at(t):
        return Vector((0.0, 0.35 + 0.4 * P.smooth((t - a) / 6), cam_z(t) + 2.8 + 1.5 * P.smooth((t - a) / 4)))
    for f in range(1, n + 1, 2):
        g.location = drop_at(tf(f))
        g.keyframe_insert("location", frame=f)
    C.linear_all(g)
    cam = C.camera(sc, (0, 0, 0), (0, 0.3, 10), lens=16)
    cam.data.clip_start = 0.1; cam.data.clip_end = 1.0e6
    lens = cam.data
    for f, L in [(1, 16.0), (int(6 * T.FPS), 24.0)]:
        lens.lens = L; lens.keyframe_insert("lens", frame=f)

    def pos(f):
        return Vector((0.0, 0.0, cam_z(tf(f))))

    def look(f):
        t = tf(f)
        k = P.smooth((t - a - 2.0) / 6.0)                             # from nearly straight up to about 65 deg up
        d = drop_at(t) - pos(f)
        return pos(f) + d.normalized() * 0.6 + Vector((0.0, 0.08 + 0.4 * k, 0.6))
    P.look_along(cam, sc, pos, look, n)
