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
LAYER = (900.0, 1500.0)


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
    sky, bg = P.sky_model(sc, altitude=LAYER[0], sun_elev=-2.0, sun_heading=0.0, strength=0.3, sun_intensity=0.0017)
    P.key_node(sky, "altitude", [(f, min(60000.0, altitude(tf(f)))) for f in range(1, n + 1, 3)])
    P.key_node(sky, "sun_elevation", [(f, math.radians(sun_el(tf(f)))) for f in range(1, n + 1, 3)])
    C.linear_all(sky.id_data)
    # the cloud layer we come out of: thins away as we climb (it would be a flat sheet from 40 km)
    key = [(1, 1.0), (fr(a + 0.8), 1.0), (fr(T.SUN_CREST - 0.8), 0.0), (n, 0.0)]
    P.cumulus(sc, "layer", LAYER[0], LAYER[1], 12000, density=0.025, color=(0.85, 0.85, 0.92), coverage=0.5, scale=0.0012,
              glow=((0.55, 0.45, 0.5), 0.0003), key=key, core=((0.0, 0.0, LAYER[0] + 200), 160.0))
    earth(sc, n, tf, pos_of=lambda t: Vector((0.0, 8.0 * (t - a), LAYER[0] + 200 + 700 * P.smooth((t - a) / 1.6) ** 0.7)))
    cam = C.camera(sc, (0, 0, LAYER[0] + 200), (0, 4, LAYER[0] + 210), lens=28)
    cam.data.clip_start = 0.5; cam.data.clip_end = 2.0e7                # the Earth's edge is about 670 km away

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


def earth(sc, n, tf, pos_of):
    """The Earth at its real size under the camera, sinking away as the sky model's altitude climbs: dark sea and land,
    clouds that catch the low sun near the edge (the sun lamp follows the sky model's sun), the blue of the air
    thickening towards the edge, and a sprinkle of city lights on the night side. It hides the sky model's own flat
    ground, which is all one blue."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R_EARTH, segments=768, ring_count=384)
    e = bpy.context.object; e.name = "earth"
    for p in e.data.polygons:
        p.use_smooth = True
    for f in range(1, n + 1, 3):
        t = tf(f)
        c = pos_of(t)
        e.location = (c.x, c.y, c.z - altitude(t) - R_EARTH)
        e.keyframe_insert("location", frame=f)
    C.linear_all(e)
    m = bpy.data.materials.new("earth"); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.6
    pos = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    cl = nt.nodes.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 1.0 / 60000.0          # weather systems tens of km across
    cl.inputs["Detail"].default_value = 12; cl.inputs["Roughness"].default_value = 0.62
    nt.links.new(pos, cl.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.48; cr.inputs["From Max"].default_value = 0.6
    nt.links.new(cl.outputs["Fac"], cr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(cr.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (0.012, 0.018, 0.03, 1); mix.inputs[7].default_value = (0.65, 0.65, 0.68, 1)
    nt.links.new(mix.outputs[2], bs.inputs["Base Color"])
    # the air seen edge-on: blue, thickening towards the limb
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    haze = C.math_node(nt, "POWER", lw.outputs["Facing"], 6.0)
    bs.inputs["Emission Color"].default_value = (0.05, 0.12, 0.35, 1)
    city = nt.nodes.new("ShaderNodeTexNoise"); city.inputs["Scale"].default_value = 1.0 / 2500.0
    nt.links.new(pos, city.inputs["Vector"])
    lights = C.math_node(nt, "MULTIPLY", C.math_node(nt, "GREATER_THAN", city.outputs["Fac"], 0.74),
                         C.math_node(nt, "LESS_THAN", cr.outputs[0], 0.2))
    em = C.math_node(nt, "ADD", C.math_node(nt, "MULTIPLY", haze, 0.05), C.math_node(nt, "MULTIPLY", lights, 0.004))
    nt.links.new(em, bs.inputs["Emission Strength"])
    e.data.materials.append(m)
    # the sun, following the sky model's sun
    li = bpy.data.lights.new("sun", "SUN"); li.energy = 4.0; li.color = (1.0, 0.78, 0.6); li.angle = math.radians(0.53)
    so = C.link(bpy.data.objects.new("sun", li), sc)
    for f in range(1, n + 1, 3):
        el = math.radians(sun_el(tf(f)))
        d = Vector((0.0, math.cos(el), math.sin(el)))
        so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); so.keyframe_insert("rotation_euler", frame=f)
    C.linear_all(so)
    return e
