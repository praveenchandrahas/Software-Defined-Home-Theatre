"""Pieces shared by the continuous-shot scenes (rise, sky, sea, space): cloud, rain, the drop, the sky model.

Joins between scenes happen inside a cloud, so the cloud material is the same everywhere: a scene that ends in cloud
and the next that starts in it render the same grey, and the crossfade between them cannot be seen."""
import math
import random
import bpy
from mathutils import Vector
import common as C


def cloud_material(name="cloud", density=0.06, color=(0.78, 0.8, 0.86), scale=0.004, contrast=1.0, key=None, glow=None):
    """A layer of cloud: noisy density (thicker in the middle of the layer), lit by whatever lights are in the scene.
    'scale' is the noise's frequency per metre. 'key' = [(frame, density multiplier)] fades the layer in or out."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.35; ramp.inputs["From Max"].default_value = 0.65
    ramp.inputs["To Min"].default_value = 0.25; ramp.inputs["To Max"].default_value = 1.0 + contrast
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
    d = C.math_node(nt, "MULTIPLY", ramp.outputs[0], density)
    if key:
        k = C.value_node(nt, key)
        d = C.math_node(nt, "MULTIPLY", d, k.outputs[0])
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*color, 1); v.inputs["Anisotropy"].default_value = 0.5
    nt.links.new(d, v.inputs["Density"])
    if glow:                                   # (colour, strength): light the cloud carries from the sky around it
        v.inputs["Emission Color"].default_value = (*glow[0], 1)
        g = C.math_node(nt, "MULTIPLY", d, glow[1] / max(density, 1e-6))
        nt.links.new(g, v.inputs["Emission Strength"])
    nt.links.new(v.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def slab(sc, name, z0, z1, size, mat, center=(0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(center[0], center[1], (z0 + z1) / 2))
    o = bpy.context.object; o.name = name
    o.scale = (size, size, z1 - z0)
    o.data.materials.append(mat)
    return o


def underside(sc, z, size, energy):
    """The soft light a storm cloud's underside throws down (the cloud slab blocks the world light from above)."""
    li = bpy.data.lights.new("underside", "AREA"); li.shape = "SQUARE"; li.size = size; li.energy = energy
    li.color = (0.82, 0.86, 0.95)
    o = C.link(bpy.data.objects.new("underside", li), sc)
    o.location = (0, 0, z); o.rotation_euler = (0, 0, 0)          # area lights shine down -Z
    o.visible_camera = False
    return o, li


def rain(sc, n, half, z0, z1, speed, frames, center=(0.0, 0.0), length=0.6, strength=0.25, seed=1):
    """Rain: n thin vertical streaks in a box, all falling together at 'speed' m/s (the box wraps by being tall)."""
    rnd = random.Random(seed)
    verts, faces = [], []
    w = 0.004
    for i in range(n):
        x = center[0] + rnd.uniform(-half, half); y = center[1] + rnd.uniform(-half, half); z = rnd.uniform(z0, z1)
        k = len(verts)
        verts += [(x - w, y, z), (x + w, y, z), (x + w, y, z + length), (x - w, y, z + length)]
        faces.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("rain"); me.from_pydata(verts, [], faces); me.update()
    o = C.link(bpy.data.objects.new("rain", me), sc)
    m, e = C.emissive("rainlight", (0.7, 0.8, 0.95), strength)
    o.data.materials.append(m)
    o.visible_shadow = False
    f0, f1 = frames
    C.key(o, f0, location=(0, 0, 0))
    C.key(o, f1, location=(0, 0, -speed * (f1 - f0) / C.FPS))
    C.linear_all(o)
    return o, e


def drop(sc, radius=0.02, strength=30.0, color=(0.75, 0.88, 1.0)):
    """The drop: a small bright point, the same one we follow through the film."""
    gm, ge = C.emissive("drop", color, strength)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=16, ring_count=8)
    g = bpy.context.object; g.name = "drop"; g.data.materials.append(gm)
    return g, ge


def sky_model(sc, altitude=0.0, sun_elev=2.0, sun_heading=0.0, strength=1.0, sun_intensity=1.0):
    """Blender's multiple-scattering sky: the colours of sky and sun come from the physics, at any altitude.
    sun_heading 0 = straight ahead (+y). Returns the sky node, to animate altitude and sun elevation."""
    w = sc.world; nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"
    sky.altitude = altitude; sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_heading)          # 0 = +y; 90 = +x (checked by test render)
    sky.sun_size = math.radians(0.545); sky.sun_intensity = sun_intensity; sky.ground_albedo = 0.08
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    return sky, bg


def key_node(node, prop, pairs):
    """Keyframe a node property: pairs of (frame, value)."""
    for f, v in pairs:
        setattr(node, prop, v)
        node.keyframe_insert(prop, frame=f)


def sun_lamp(sc, elev, heading, energy, color=(1.0, 0.92, 0.8)):
    li = bpy.data.lights.new("sun", "SUN"); li.energy = energy; li.color = color; li.angle = math.radians(0.53)
    o = C.link(bpy.data.objects.new("sun", li), sc)
    d = Vector((math.sin(math.radians(heading)) * math.cos(math.radians(elev)),
                math.cos(math.radians(heading)) * math.cos(math.radians(elev)), math.sin(math.radians(elev))))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return o, li


def screen_fill(cam, name, color, keys, dist=0.2):
    """A card right in front of the lens that fills the frame (spray, haze). keys = [(frame, strength)]; at 0 the
    card is fully see-through, above 0 it is opaque and glows at that strength (1.0 = 100 nits)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=2.0)
    p = bpy.context.object; p.name = name; p.data.materials.append(m)
    p.parent = cam; p.location = (0, 0, -dist); p.scale = (dist * 3, dist * 3, 1)
    p.visible_shadow = False
    for f, s in keys:
        e.inputs["Strength"].default_value = s
        e.inputs["Strength"].keyframe_insert("default_value", frame=f)
        mix.inputs[0].default_value = min(1.0, s / 0.05)
        mix.inputs[0].keyframe_insert("default_value", frame=f)
    return p, e


def look_along(cam, sc, pos_fn, look_fn, n, step=2):
    """Key a camera along pos_fn(frame) looking at look_fn(frame) (both return Vectors)."""
    tgt = C.link(bpy.data.objects.new("look_" + cam.name, None), sc)
    for f in list(range(1, n + 1, step)) + [n]:
        cam.location = pos_fn(f); cam.keyframe_insert("location", frame=f)
        tgt.location = look_fn(f); tgt.keyframe_insert("location", frame=f)
    tr = cam.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    C.linear_all(cam); C.linear_all(tgt)
    return tgt


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def valley_terrain(sc, river_x, half=1500.0, step=6.0, far=8000.0):
    """Land on both sides of a river: banks dropping into the water, valley sides rising away from it, rolling
    ground (fractal noise) and a material of field patches, woods (thicker along the river) and muddy banks.
    The river's centreline is x = river_x(y); the water itself is a separate strip at z = 0."""
    import numpy as np
    from mathutils import noise
    n = int(2 * half / step) + 1
    xs = np.linspace(-half, half, n)
    verts, dist = [], []
    for y in xs:
        cx = river_x(y)
        for x in xs:
            d = abs(x - cx)
            if d < 16:
                h = -1.2
            elif d < 34:
                h = -1.2 + 3.0 * smooth((d - 16) / 18)
            else:
                h = 1.8 + min(55.0, 0.05 * (d - 34) ** 1.15)
            h += 12.0 * noise.fractal((x / 420.0, y / 420.0, 0.3), 0.6, 2.0, 4) * smooth((d - 30) / 120)
            verts.append((x, y, h)); dist.append(d)
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new("valley"); me.from_pydata(verts, [], faces); me.update()
    at = me.attributes.new("river_dist", "FLOAT", "POINT"); at.data.foreach_set("value", dist)
    for p in me.polygons:
        p.use_smooth = True
    o = C.link(bpy.data.objects.new("valley", me), sc)
    o.data.materials.append(land_material())
    bpy.ops.mesh.primitive_plane_add(size=far, location=(0, 0, -2.0))      # beyond the detailed valley, under it
    outer = bpy.context.object; outer.data.materials.append(o.data.materials[0])
    oa = outer.data.attributes.new("river_dist", "FLOAT", "POINT"); oa.data.foreach_set("value", [1000.0] * len(outer.data.vertices))
    return o


def land_material():
    """Farmland under a storm. Fields are laid out in strips cut into fields of mixed lengths, on a turned and slightly
    warped plan, each with its own crop colour and brightness, soil texture inside it, and on most fields crop rows
    along or across the field. Hedges are thin, broken and of varying width; woods where a slow noise is high and
    along the river, with a canopy texture; muddy banks. Colours stay dull: this is under a storm."""
    m = bpy.data.materials.new("land"); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.9
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    N = nt.nodes.new

    def noise(scale, detail=4, vec=pos):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        nt.links.new(vec, n.inputs["Vector"])
        return n

    def vmath(op, a_, b_=None, scale=None):
        v = N("ShaderNodeVectorMath"); v.operation = op
        nt.links.new(a_, v.inputs[0])
        if b_ is not None:
            nt.links.new(b_, v.inputs[1])
        if scale is not None:
            v.inputs["Scale"].default_value = scale
        return v.outputs[0]

    def rgb_mul(col, fac):
        mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        nt.links.new(col, mx.inputs[6])
        f = N("ShaderNodeCombineXYZ")
        for i in range(3):
            nt.links.new(fac, f.inputs[i])
        nt.links.new(f.outputs[0], mx.inputs[7])
        return mx.outputs[2]

    # the plan of the fields, warped by up to about 30 m
    warp = noise(1 / 260.0, 2)
    half = N("ShaderNodeCombineXYZ"); half.inputs[0].default_value = half.inputs[1].default_value = 0.5
    centred = vmath("SUBTRACT", warp.outputs["Color"], half.outputs[0])
    warped = vmath("ADD", pos, vmath("SCALE", centred, scale=35.0))
    # Fields as farmland is actually laid out: strips 50-90 m deep, cut across into fields 50-250 m long, each strip
    # with its own field lengths and offset; the whole plan turned and gently warped. (Voronoi cells read as a mosaic.)
    mp = N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, 0.38)
    nt.links.new(warped, mp.inputs["Vector"])
    xyz = N("ShaderNodeSeparateXYZ"); nt.links.new(mp.outputs[0], xyz.inputs[0])
    px, py = xyz.outputs[0], xyz.outputs[1]
    M = lambda op, a_, b_=None: C.math_node(nt, op, a_, b_)
    row_h = 70.0
    row = M("FLOOR", M("DIVIDE", py, row_h))
    rn = N("ShaderNodeTexWhiteNoise"); rn.noise_dimensions = "1D"; nt.links.new(row, rn.inputs["W"])
    rr = rn.outputs["Value"]
    width = M("ADD", 50.0, M("MULTIPLY", rr, 200.0))
    xs = M("DIVIDE", M("ADD", px, M("MULTIPLY", rr, 977.0)), width)
    col = M("FLOOR", xs)
    cid = N("ShaderNodeCombineXYZ"); nt.links.new(col, cid.inputs[0]); nt.links.new(row, cid.inputs[1])
    cn = N("ShaderNodeTexWhiteNoise"); cn.noise_dimensions = "3D"; nt.links.new(cid.outputs[0], cn.inputs["Vector"])
    cell = N("ShaderNodeSeparateColor"); nt.links.new(cn.outputs["Color"], cell.inputs[0])
    fx = M("FRACT", xs); fy = M("FRACT", M("DIVIDE", py, row_h))
    edge = M("MINIMUM", M("MULTIPLY", M("MINIMUM", fx, M("SUBTRACT", 1.0, fx)), width),
             M("MULTIPLY", M("MINIMUM", fy, M("SUBTRACT", 1.0, fy)), row_h))          # metres to the field's border
    crop = N("ShaderNodeValToRGB"); cr = crop.color_ramp; cr.interpolation = "CONSTANT"
    cols = [(0.042, 0.056, 0.026), (0.058, 0.062, 0.032), (0.052, 0.047, 0.030), (0.038, 0.052, 0.025), (0.062, 0.058, 0.036)]
    cr.elements[0].color = (*cols[0], 1); cr.elements[1].position = 0.2; cr.elements[1].color = (*cols[1], 1)
    for i, c in enumerate(cols[2:]):
        e = cr.elements.new(0.4 + 0.2 * i); e.color = (*c, 1)
    nt.links.new(cn.outputs["Value"], crop.inputs["Fac"])
    # each field a little lighter or darker; soil and growth uneven inside it
    field_var = C.math_node(nt, "ADD", 0.8, C.math_node(nt, "MULTIPLY", cell.outputs[1], 0.4))
    soil = noise(1 / 14.0, 5)
    inside = C.math_node(nt, "ADD", 0.72, C.math_node(nt, "MULTIPLY", soil.outputs["Fac"], 0.56))
    # crop rows about 5 m apart, each field turned its own way; about two fields in three have them
    rot = N("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"
    nt.links.new(pos, rot.inputs["Vector"])                       # rows run along the field or across it
    nt.links.new(C.math_node(nt, "ADD", 0.38, C.math_node(nt, "MULTIPLY", C.math_node(nt, "GREATER_THAN", cell.outputs[0], 0.5), 1.5708)), rot.inputs["Angle"])
    rx = N("ShaderNodeSeparateXYZ"); nt.links.new(rot.outputs[0], rx.inputs[0])
    wave = C.math_node(nt, "SINE", C.math_node(nt, "MULTIPLY", rx.outputs[0], 1.2566))
    has_rows = C.math_node(nt, "GREATER_THAN", cell.outputs[2], 0.33)
    rows = C.math_node(nt, "ADD", 1.0, C.math_node(nt, "MULTIPLY", C.math_node(nt, "MULTIPLY", wave, has_rows), 0.06))
    fields = rgb_mul(rgb_mul(rgb_mul(crop.outputs[0], field_var), inside), rows)
    # hedges: thin, of varying width, with gaps
    hw = noise(1 / 40.0, 3)
    hedge_w = C.math_node(nt, "ADD", 0.3, C.math_node(nt, "MULTIPLY", hw.outputs["Fac"], 2.2))   # 0.3-2.5 m each side
    gaps = C.math_node(nt, "GREATER_THAN", noise(1 / 90.0, 2).outputs["Fac"], 0.42)
    hedge = C.math_node(nt, "MULTIPLY", C.math_node(nt, "LESS_THAN", edge, hedge_w), gaps)
    # woods: a slow noise, plus a band along the river
    wn = noise(1 / 300.0, 6)
    attr = N("ShaderNodeAttribute"); attr.attribute_name = "river_dist"
    near = C.math_node(nt, "LESS_THAN", attr.outputs["Fac"], 70.0)
    woods = C.math_node(nt, "MAXIMUM", C.math_node(nt, "GREATER_THAN", wn.outputs["Fac"], 0.58), near)
    trees = C.math_node(nt, "MAXIMUM", woods, hedge)
    canopy = noise(1 / 5.0, 4)
    leaf_rgb = N("ShaderNodeRGB"); leaf_rgb.outputs[0].default_value = (0.014, 0.025, 0.011, 1)
    leaf = rgb_mul(leaf_rgb.outputs[0], C.math_node(nt, "ADD", 0.55, canopy.outputs["Fac"]))
    mix1 = N("ShaderNodeMix"); mix1.data_type = "RGBA"
    nt.links.new(trees, mix1.inputs[0]); nt.links.new(fields, mix1.inputs[6]); nt.links.new(leaf, mix1.inputs[7])
    bank = C.math_node(nt, "LESS_THAN", attr.outputs["Fac"], 26.0)
    mix2 = N("ShaderNodeMix"); mix2.data_type = "RGBA"
    nt.links.new(bank, mix2.inputs[0]); nt.links.new(mix1.outputs[2], mix2.inputs[6]); mix2.inputs[7].default_value = (0.05, 0.042, 0.032, 1)
    nt.links.new(mix2.outputs[2], bs.inputs["Base Color"])
    bn = noise(1 / 3.0, 8)
    bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 1.5
    tall = C.math_node(nt, "ADD", C.math_node(nt, "ADD", bn.outputs["Fac"], C.math_node(nt, "MULTIPLY", trees, 1.5)),
                       C.math_node(nt, "MULTIPLY", canopy.outputs["Fac"], trees))
    nt.links.new(tall, bump.inputs["Height"]); nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    return m


def ripples(mat, strength=0.25):
    """Give a water material a fine ripple, stretched along the flow (y), so it does not read as flat grey."""
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 1.2, 1 / 5.0, 1.0)
    nt.links.new(pos, mp.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Detail"].default_value = 6; n.inputs["Scale"].default_value = 1.0
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = 0.2
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    return mat


def underwater(cam, sc, f_hit, n, fps):
    """The plunge: a white splash for a few frames, then green-blue water lit from above (brighter towards the top
    of the frame) with bubbles streaming past towards the surface, brightening as we come up."""
    # the water: a card 3 m ahead, gradient from deep green-blue below to light above
    m = bpy.data.materials.new("murk"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sx.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(sx.outputs["Y"], mix.inputs[0])
    mix.inputs[6].default_value = (0.02, 0.07, 0.065, 1); mix.inputs[7].default_value = (0.35, 0.55, 0.5, 1)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mix.outputs[2], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=2.0)
    card = bpy.context.object; card.name = "murk"; card.data.materials.append(m)
    card.parent = cam; card.location = (0, 0, -3.0); card.scale = (4.5, 4.5, 1); card.visible_shadow = False
    under = f_hit + 2
    for f, opaque, s in [(1, 0, 0), (under - 1, 0, 0), (under, 1, 0.12), (under + int(0.3 * fps), 1, 0.2), (n, 1, 1.1)]:
        ms.inputs[0].default_value = opaque; ms.inputs[0].keyframe_insert("default_value", frame=f)
        em.inputs["Strength"].default_value = s; em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    # bubbles between the lens and the water card, streaming up (towards the camera's top-back) as we turn up
    rnd = random.Random(11)
    bm, _ = C.emissive("bubble", (0.8, 0.95, 0.95), 0.9)
    for i in range(90):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.003, 0.012), segments=10, ring_count=6)
        b = bpy.context.object; b.data.materials.append(bm); b.parent = cam
        x, y, z0 = rnd.uniform(-0.9, 0.9), rnd.uniform(-0.6, 0.6), rnd.uniform(-2.6, -0.6)
        t0 = under + rnd.randint(0, int(0.4 * fps))
        for f, dy, dz in [(1, -3, 0), (t0 - 1, -3, 0), (t0, 0, 0), (n, 1.6, 0.9)]:
            b.location = (x, y + dy if f >= t0 else 50.0, z0 + dz)
            b.keyframe_insert("location", frame=f)
    # the splash: white, opaque for a few frames at the impact
    screen_fill(cam, "splash", (0.9, 0.95, 1.0), [(1, 0), (f_hit - 1, 0), (f_hit + 1, 0.9), (under + 1, 0.9), (under + 4, 0)], dist=0.15)


def cumulus(sc, name, z0, z1, size, density=0.03, color=(0.9, 0.85, 0.85), coverage=0.45, scale=0.0022,
            glow=None, key=None, core=None, center=(0.0, 0.0)):
    """A field of broken cumulus between z0 and z1: flat bases, tops that narrow and bump upwards, sky between.
    'core' = (point, radius): a cloud guaranteed around that point (a join happens inside it)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sx.inputs[0])
    z = sx.outputs["Z"]
    cut = C.math_node(nt, "MULTIPLY_ADD", z, 0.22, 1.0 - coverage)              # tops narrow as they rise
    v = C.math_node(nt, "SUBTRACT", nz.outputs["Fac"], cut)
    v = C.math_node(nt, "DIVIDE", v, 0.06)
    v = C.math_node(nt, "MINIMUM", C.math_node(nt, "MAXIMUM", v, 0.0), 1.0)
    base = C.math_node(nt, "MINIMUM", C.math_node(nt, "DIVIDE", z, 0.03), 1.0)  # flat bases
    d = C.math_node(nt, "MULTIPLY", C.math_node(nt, "MULTIPLY", v, base), density)
    if core:
        p0, r = core
        vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "DISTANCE"
        nt.links.new(geo.outputs["Position"], vm.inputs[0]); vm.inputs[1].default_value = tuple(p0)
        c = C.math_node(nt, "DIVIDE", C.math_node(nt, "SUBTRACT", r, vm.outputs["Value"]), 0.3 * r)
        c = C.math_node(nt, "MINIMUM", C.math_node(nt, "MAXIMUM", c, 0.0), 1.0)
        d = C.math_node(nt, "MAXIMUM", d, C.math_node(nt, "MULTIPLY", c, density))
    if key:
        d = C.math_node(nt, "MULTIPLY", d, C.value_node(nt, key).outputs[0])
    vp = nt.nodes.new("ShaderNodeVolumePrincipled")
    vp.inputs["Color"].default_value = (*color, 1); vp.inputs["Anisotropy"].default_value = 0.6
    nt.links.new(d, vp.inputs["Density"])
    if glow:
        vp.inputs["Emission Color"].default_value = (*glow[0], 1)
        nt.links.new(C.math_node(nt, "MULTIPLY", d, glow[1] / max(density, 1e-6)), vp.inputs["Emission Strength"])
    nt.links.new(vp.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return slab(sc, name, z0, z1, size, m, center=center)
