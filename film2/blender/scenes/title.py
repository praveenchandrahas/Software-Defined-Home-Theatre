"""Title (98.4-109 s): the last droplets of the burst are drawn into one point of light - the drop, home. A held
breath. The point stretches into a thin horizon line, warm at the centre and deep blue at its ends (the Earth's
edge at sunrise, from earlier in the film). WAVEFRONT rises out of the line, lit from below by it; the subtitle,
then the tagline. At the end the line draws back into the point, and the point goes out.

Everything here is light on black: emission only, no set, so the join from the landing (droplets on black) is clean."""
import math
import os
import random
import bpy
from mathutils import Vector
import common as C
from common import T

CYCLES = dict(volume_bounces=0)
FONTS = "/usr/share/fonts/opentype/inter/"
LINE_Z = 0.0
HALF_W = 3.2                    # half-length of the line at full stretch (the frame is about 5.2 m wide at the text)


def font(name):
    p = os.path.join(FONTS, name)
    return bpy.data.fonts.load(p) if os.path.exists(p) else None


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def key_strength(node, pairs):
    for f, s in pairs:
        node.inputs["Strength"].default_value = s
        node.inputs["Strength"].keyframe_insert("default_value", frame=f)


def masked_emission(name, color, keys, above=None, glow_from_line=0.0):
    """Emission that can be hidden below a height (so text appears to rise out of the line) and brightened near
    the line (lit from below by it). keys = [(frame, strength)]."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(pos, sz.inputs[0])
    z = sz.outputs["Z"]
    vis = C.math_node(nt, "GREATER_THAN", z, LINE_Z + 0.004) if above else None
    nt.links.new(vis if vis is not None else C.value_node(nt, [(1, 1.0)]).outputs[0], mix.inputs[0])
    strength = C.value_node(nt, keys).outputs[0]
    if glow_from_line:
        near = C.math_node(nt, "EXPONENT", C.math_node(nt, "MULTIPLY", C.math_node(nt, "SUBTRACT", z, LINE_Z), -14.0))
        strength = C.math_node(nt, "MULTIPLY", strength, C.math_node(nt, "MULTIPLY_ADD", near, glow_from_line, 1.0))
    nt.links.new(strength, em.inputs["Strength"])
    return m


def text(sc, body, size, z, fnt, mat, spacing):
    cu = bpy.data.curves.new(body, "FONT"); cu.body = body; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.size = size; cu.space_character = spacing
    if fnt:
        cu.font = fnt
    o = C.link(bpy.data.objects.new(body, cu), sc)
    o.location = (0, 0, z); o.rotation_euler = (C.deg(90), 0, 0)
    cu.materials.append(mat)
    return o


def build(sc):
    a, b, _ = T.SCENES["title"]
    n = C.scene_frames("title")
    fr = lambda t: T.scene_frame("title", t)
    tf = lambda f: a + (f - 1) / T.FPS
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)

    # --- the droplets: points of light drifting as the landing left them, then drawn into the centre
    rnd = random.Random(31)
    dm = bpy.data.materials.new("droplet"); dm.use_nodes = True
    dn = dm.node_tree; dn.nodes.remove(dn.nodes["Principled BSDF"])
    de = dn.nodes.new("ShaderNodeEmission"); de.inputs["Color"].default_value = (0.95, 0.93, 0.88, 1)
    dn.links.new(de.outputs[0], dn.nodes["Material Output"].inputs["Surface"])
    key_strength(de, [(1, 6.0), (fr(T.GATHER[0]), 6.0), (fr(T.POINT) - 2, 14.0), (fr(T.POINT), 0.0)])
    g0, g1 = fr(T.GATHER[0]), fr(T.POINT)
    for i in range(140):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.006, 0.014), segments=10, ring_count=6)
        o = bpy.context.object; o.data.materials.append(dm)
        p0 = Vector((rnd.uniform(-2.6, 2.6), rnd.uniform(-1.5, 2.5), rnd.uniform(-1.2, 1.4)))
        drift = Vector((rnd.uniform(-0.05, 0.05), 0.0, -rnd.uniform(0.08, 0.2)))
        lag = rnd.uniform(0.0, 0.35)                                    # not all at once: the far ones come later
        curl = rnd.uniform(-0.6, 0.6)
        for f in list(range(1, n + 1, 2)):
            t = tf(f)
            p = p0 + drift * (t - a)
            if f >= g0:
                k = smooth((t - T.GATHER[0] - lag) / (T.POINT - T.GATHER[0] - lag))
                k = k ** 1.6
                side = Vector((-(p.z), 0.0, p.x)) * curl * math.sin(math.pi * k) * 0.3   # a gentle spiral inwards
                p = p.lerp(Vector((0.0, 0.0, LINE_Z)), k) + side
            o.location = p; o.keyframe_insert("location", frame=f)
            s = 1.0 if f < g0 else max(0.05, 1.0 - 0.9 * smooth((t - T.GATHER[0]) / (T.POINT - T.GATHER[0])))
            o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)

    # --- the point: born as the droplets arrive, holds, becomes the line's bright centre, and at the end is all that is left
    pm = bpy.data.materials.new("point"); pm.use_nodes = True
    pn = pm.node_tree; pn.nodes.remove(pn.nodes["Principled BSDF"])
    pe = pn.nodes.new("ShaderNodeEmission"); pe.inputs["Color"].default_value = (1.0, 0.92, 0.8, 1)
    pn.links.new(pe.outputs[0], pn.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, segments=24, ring_count=12, location=(0, 0, LINE_Z))
    po = bpy.context.object; po.data.materials.append(pm)
    c0, c1 = fr(T.COLLAPSE[0]), fr(T.COLLAPSE[1])
    key_strength(pe, [(1, 0.0), (fr(T.POINT) - 3, 0.0), (fr(T.POINT), 40.0), (fr(T.POINT) + 8, 22.0),
                      (fr(T.LINE[0]), 26.0), (fr(T.LINE[1]), 14.0), (c0, 14.0), (c1 - 4, 30.0), (c1, 0.0)])

    # --- the line: a thin core and a soft glow either side, warm at the centre, deep blue towards the ends
    def line_material(name, core):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sx.inputs[0])
        u, v = sx.outputs["X"], sx.outputs["Y"]                     # u along the line 0..1, v across it 0..1
        du = C.math_node(nt, "ABSOLUTE", C.math_node(nt, "SUBTRACT", u, 0.5))
        dv = C.math_node(nt, "ABSOLUTE", C.math_node(nt, "SUBTRACT", v, 0.5))
        ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
        cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, 0.86, 0.66, 1)    # centre: warm white
        e = cr.elements.new(0.12); e.color = (1.0, 0.45, 0.16, 1)                       # a thin orange-red
        cr.elements[1].position = 0.5; cr.elements[1].color = (0.06, 0.2, 1.0, 1)       # the ends: deep blue
        nt.links.new(C.math_node(nt, "MULTIPLY", du, 1.0), ramp.inputs["Fac"])
        across = C.math_node(nt, "EXPONENT", C.math_node(nt, "MULTIPLY", C.math_node(nt, "MULTIPLY", dv, dv), -2.0 / (core * core)))
        along = C.math_node(nt, "SUBTRACT", 1.0, C.math_node(nt, "POWER", C.math_node(nt, "MULTIPLY", du, 2.0), 6.0))
        along = C.math_node(nt, "MAXIMUM", along, 0.0)
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        st = C.math_node(nt, "MULTIPLY", across, along)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        return m, em, st, nt

    lines = []
    for name, height, core, peak in [("line_core", 0.012, 0.18, 9.0), ("line_glow", 0.22, 0.14, 0.5)]:
        m, em, st, nt = line_material(name, core)
        hit = fr(T.NAME_HIT)                                            # a swell of light on the hit, then settling
        k = C.value_node(nt, [(1, 0.0), (fr(T.LINE[0]), 0.0), (fr(T.LINE[0]) + 3, peak), (hit - 1, peak), (hit + 1, 2.2 * peak),
                              (hit + 14, peak), (c0, peak), (c1 - 2, 0.6 * peak), (c1, 0.0)])
        nt.links.new(C.math_node(nt, "MULTIPLY", st, k.outputs[0]), em.inputs["Strength"])
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -0.01 if name == "line_glow" else 0.0, LINE_Z))
        o = bpy.context.object; o.name = name; o.rotation_euler = (C.deg(90), 0, 0)
        o.data.materials.append(m)
        for f, w in [(1, 0.001), (fr(T.LINE[0]), 0.001)]:
            o.scale = (w, height, 1); o.keyframe_insert("scale", frame=f)
        for f in range(fr(T.LINE[0]), fr(T.LINE[1]) + 1):
            x = smooth((tf(f) - T.LINE[0]) / (T.LINE[1] - T.LINE[0]))
            o.scale = (0.001 + 2 * HALF_W * (1 - (1 - x) ** 3), height, 1); o.keyframe_insert("scale", frame=f)
        for f in range(c0, c1 + 1):                                     # drawing back into the point
            x = smooth((tf(f) - T.COLLAPSE[0]) / (T.COLLAPSE[1] - T.COLLAPSE[0] - 0.15))
            o.scale = (0.001 + 2 * HALF_W * (1 - x) ** 2, height, 1); o.keyframe_insert("scale", frame=f)
        lines.append(o)

    # --- the words
    name_m = masked_emission("name", (0.96, 0.95, 0.93),
                             [(1, 0.0), (fr(T.NAME[0]), 0.0), (fr(T.NAME[0]) + 4, 1.1), (c0, 1.1), (c1, 0.0)],
                             above=True, glow_from_line=2.5)
    nm = text(sc, T.BRAND, 0.42, LINE_Z - 0.3, font("Inter-ExtraLight.otf"), name_m, 1.55)
    for f in range(fr(T.NAME[0]), fr(T.NAME[1]) + 1):                  # rising out of the line
        x = smooth((tf(f) - T.NAME[0]) / (T.NAME[1] - T.NAME[0]))
        nm.location.z = LINE_Z - 0.3 + (0.3 + 0.28) * (1 - (1 - x) ** 2.2)
        nm.keyframe_insert("location", frame=f)
    sub_m = masked_emission("subtitle", (0.62, 0.68, 0.78), [(1, 0.0), (fr(T.SUB_IN[0]), 0.0), (fr(T.SUB_IN[1]), 0.42), (c0, 0.42), (c1 - 6, 0.0)])
    text(sc, T.SUBTITLE, 0.085, LINE_Z - 0.17, font("Inter-Light.otf"), sub_m, 1.9)
    tag_m = masked_emission("tagline", (0.98, 0.86, 0.72), [(1, 0.0), (fr(T.TAG_IN[0]), 0.0), (fr(T.TAG_IN[1]), 0.55), (c0, 0.55), (c1 - 6, 0.0)])
    text(sc, T.TAGLINE, 0.125, LINE_Z - 0.4, font("Inter-ExtraLightItalic.otf"), tag_m, 1.25)

    # --- the camera: a slow push in; a breath of movement on the hit
    cam = C.camera(sc, (0, -7.6, 0.12), (0, 0, 0.12), lens=50)
    hit = fr(T.NAME_HIT)
    for f, y in [(1, -8.2), (hit, -7.55), (hit + 2, -7.52), (n, -7.2)]:
        cam.location.y = y; cam.keyframe_insert("location", frame=f)
    C.linear_all(cam)
