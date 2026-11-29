"""Space (79.2-87 s): out of the top of the cloud layer and up to the edge of space. The sun, set at sea level, rises
again over the Earth's curved edge at SUN_CREST (from high enough, it does). At DIVE the camera turns down
towards the dark Earth and the picture fades into the dive home.

The sky, the thin glowing layers at the limb and the colour of the sun come from Blender's multiple-scattering sky
model at the altitude keyed below; the cloud layer we leave falls away under us."""
import math
import bpy
from mathutils import Vector
import common as C
from common import T
from scenes import parts as P

CYCLES = dict(volume_bounces=1, volume_step=8.0)
R_EARTH = 6371000.0
LAYER = (1300.0, 1900.0)


def dip(h):
    return math.degrees(math.acos(R_EARTH / (R_EARTH + h)))


def altitude(t):
    """Metres: out of the cloud top, then a rocket's climb to about 40 km, easing off as the sun comes up."""
    a = T.SCENES["space"][0]
    x = P.smooth((t - (a + 0.5)) / (T.SUN_CREST - (a + 0.5)))
    h = LAYER[0] + 300 + (36000.0 - LAYER[0]) * x ** 1.4
    return h + 600.0 * max(0.0, t - T.SUN_CREST)


def sun_el(t):
    """Below the horizon until SUN_CREST, then just clear of it and slowly rising."""
    return -dip(altitude(t)) - 0.35 + 0.35 * P.smooth((t - T.SUN_CREST + 0.6) / 0.6) + 0.25 * max(0.0, t - T.SUN_CREST)


def build(sc):
    a, b, _ = T.SCENES["space"]
    n = C.scene_frames("space")
    tf = lambda f: a + (f - 1) / T.FPS
    fr = lambda t: T.scene_frame("space", t)
    sky, bg = P.sky_model(sc, altitude=LAYER[0], sun_elev=-2.0, sun_heading=0.0, strength=0.3, sun_intensity=0.006)
    P.key_node(sky, "altitude", [(f, min(60000.0, altitude(tf(f)))) for f in range(1, n + 1, 3)])
    P.key_node(sky, "sun_elevation", [(f, math.radians(sun_el(tf(f)))) for f in range(1, n + 1, 3)])
    C.linear_all(sky.id_data)
    # the cloud layer we come out of: thins away as we climb (it would be a flat sheet from 40 km)
    key = [(1, 1.0), (fr(a + 0.8), 1.0), (fr(T.SUN_CREST - 0.8), 0.0), (n, 0.0)]
    P.slab(sc, "layer", LAYER[0], LAYER[1], 9000, P.cloud_material("layer", density=0.03, color=(0.8, 0.82, 0.9), scale=0.0025, contrast=3.0, key=key, glow=((0.95, 0.78, 0.75), 0.0007)))
    cam = C.camera(sc, (0, 0, LAYER[0] + 200), (0, 4, LAYER[0] + 210), lens=28)

    def pos(f):
        t = tf(f)
        return Vector((0.0, 8.0 * (t - a), LAYER[0] + 200 + 700 * P.smooth((t - a) / 1.6) ** 0.7))

    def look(f):
        t = tf(f)
        level = -dip(altitude(t)) + 3.5                               # the edge of the Earth a little below centre
        up = math.radians(70.0 * (1 - P.smooth((t - a) / 1.8)) + level * P.smooth((t - a) / 1.8))
        down = math.radians(-80.0)
        el = up + (down - up) * P.smooth((t - T.DIVE[0]) / (T.DIVE[1] - T.DIVE[0] - 0.4))
        return pos(f) + Vector((0.0, math.cos(el), math.sin(el))) * 50.0
    P.look_along(cam, sc, pos, look, n)
