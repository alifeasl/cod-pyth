"""Spoon tug (5 s) with Ali's painted puppets (assets/Dahroor.png, assets/Filfil.png) in the painted Basra kitchen.
blender -b --python shot_spoon_puppets.py -- [--still T ...] [--anim] [--save]
Puppets are built exactly like build_characters.py (bones from the design sheet, dense deform grid,
distance-weighted skin) but inside this scene, scaled to the table, with IK so that:
  * Filfil's paws stay locked on the same spot of the spoon handle while he pulls,
  * his feet stay planted, so crouching/leaning bends the knees,
  * Dahroor's front foot stays on the spoon until he lifts it.
Camera is locked off so the whole action reads in one frame.
"""
import bpy, math, os, sys
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'v2'))
import lib                                                     # painted set + props (Grease Pencil)

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 5.0; NF = int(FPS * DUR)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
lib.build_set(); P = lib.build_props()

# ---------------------------------------------------------------- puppets (same bone layout as build_characters.py)
ROOSTER = [("Chest", None, (518, 303), (484, 216)), ("Neck", "Chest", (484, 216), (507, 99)), ("Head", "Neck", (507, 99), (349, 121)),
           ("Wing", "Chest", (518, 217), (633, 260)), ("Tail", "Chest", (579, 180), (674, 68)),
           ("Leg.L", "Chest", (479, 312), (453, 350)), ("Shin.L", "Leg.L", (453, 350), (429, 385)), ("Foot.L", "Shin.L", (429, 385), (382, 394)),
           ("Leg.R", "Chest", (550, 314), (568, 353)), ("Shin.R", "Leg.R", (568, 353), (585, 392)), ("Foot.R", "Shin.R", (585, 392), (635, 398))]
HEDGEHOG = [("Body", None, (155, 369), (147, 269)), ("Head", "Body", (147, 269), (154, 188)), ("Spines", "Body", (111, 284), (73, 223)),
            ("Arm.Far", "Body", (170, 259), (212, 269)), ("Paw.Far", "Arm.Far", (212, 269), (254, 281)),
            ("Arm.Near", "Body", (151, 269), (176, 282)), ("Paw.Near", "Arm.Near", (176, 282), (210, 292)),
            ("Thigh.L", "Body", (146, 349), (134, 377)), ("Shin.L", "Thigh.L", (134, 377), (116, 400)), ("Foot.L", "Shin.L", (116, 400), (148, 405)),
            ("Thigh.R", "Body", (186, 350), (194, 372)), ("Shin.R", "Thigh.R", (194, 372), (187, 394)), ("Foot.R", "Shin.R", (187, 394), (215, 399))]

def paint(name):
    img = bpy.data.images.load(os.path.join(HERE, 'assets', name + '.png'), check_existing=True)
    m = bpy.data.materials.new(name + ' cel paint'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'CLIP'
    em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    L = nt.links.new
    L(tex.outputs['Color'], em.inputs['Color']); L(tex.outputs['Alpha'], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    m.blend_method = 'BLEND'; m.shadow_method = 'NONE'; m.show_transparent_back = False
    return m

def puppet(name, box, scale, bones, obj_scale, loc):
    left, top, right, bottom = box
    def point(x, y): return ((x - left) * scale, 0, (bottom - y) * scale)
    arm = bpy.data.armatures.new(name + ' skeleton')
    rig = bpy.data.objects.new(name + ' - Pose', arm); sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for label, parent, a, b in bones:
        eb = arm.edit_bones.new(label); eb.head, eb.tail = point(*a), point(*b); eb.roll = 0
        if parent: eb.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    nx, ny = math.ceil((right - left) / 6), math.ceil((bottom - top) / 6)
    samples = [(left + (right - left) * i / nx, bottom - (bottom - top) * j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    faces = []
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i; faces.append((k, k + 1, k + nx + 2, k + nx + 1))
    me = bpy.data.meshes.new(name + ' deformation grid'); me.from_pydata([point(x, y) for x, y in samples], [], faces); me.update()
    art = bpy.data.objects.new(name + ' - Artwork', me); sc.collection.objects.link(art); art.parent = rig
    uv = me.uv_layers.new(name='Paint UV')
    for lp in me.loops:
        x, y = samples[lp.vertex_index]; uv.data[lp.index].uv = ((x - left) / (right - left), (bottom - y) / (bottom - top))
    art.data.materials.append(paint(name))
    segs = [(label, Vector(a), Vector(b) - Vector(a)) for label, _, a, b in bones]
    groups = {label: art.vertex_groups.new(name=label) for label, _, _ in segs}
    for idx, xy in enumerate(samples):
        p = Vector(xy); ws = []
        for label, a, d in segs:
            t = max(0, min(1, (p - a).dot(d) / d.length_squared)); dist = (p - a - d * t).length
            ws.append((1 / (12 + dist) ** 5, label))
        best = sorted(ws, reverse=True)[:4]; tot = sum(w for w, _ in best)
        for w, label in best: groups[label].add([idx], w / tot, 'REPLACE')
    md = art.modifiers.new('Paint deformation', 'ARMATURE'); md.object = rig; md.use_deform_preserve_volume = True
    rig.scale = (obj_scale, obj_scale, obj_scale); rig.location = loc
    rig.select_set(False)
    return rig, point

# scale & place on the table (table top z = 0)
SR, SH = .5, .42
rooster, r_pt = puppet('Dahroor', (272, 0, 760, 427), .013, ROOSTER, SR, (.2, .2, -.35 * SR * 0 - (427 - 398) * .013 * SR))
hedge, h_pt = puppet('Filfil', (0, 100, 274, 427), .011, HEDGEHOG, SH, (-1.82, -.5, -(427 - 404) * .011 * SH))

def W(rig, local):          # sheet-local -> world
    return rig.matrix_world @ Vector(local)

# ---------------------------------------------------------------- IK targets
def target(name, pos):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = pos; e.empty_display_size = .05; return e
def ik(rig, bone, tgt, chain=2):
    c = rig.pose.bones[bone].constraints.new('IK'); c.target = tgt; c.chain_count = chain; c.use_stretch = False; return c

bpy.context.view_layer.update()
# spoon: bowl under Dahroor's front toes, handle rising to Filfil's fists
toe_front = W(rooster, r_pt(382, 394)); ankle_front = W(rooster, r_pt(429, 385))
fist_far = W(hedge, h_pt(254, 281)); fist_near = W(hedge, h_pt(210, 292))
BOWL = Vector((toe_front.x + .2, 0, .17))
grip_far = Vector((fist_far.x - .03, 0, fist_far.z - .02))
dx, dz = grip_far.x - BOWL.x, grip_far.z - BOWL.z
HANDLE_LEN = math.hypot(dx, dz)
SPOON_ROT = math.degrees(math.atan2(dz, dx)) - 180            # spoon's handle points along local -x
P['plate'].location = (BOWL.x - 1.35, 1.0, .05)
P['date'].location = (BOWL.x - 1.25, .6, .16)
P['glass'].location = (3.9, .9, 0)

T = {}
T['hpaw_far'] = target('T_paw_far', grip_far); T['hpaw_near'] = target('T_paw_near', grip_far)
T['hfoot_L'] = target('T_hfoot_L', W(hedge, h_pt(116, 400))); T['hfoot_R'] = target('T_hfoot_R', W(hedge, h_pt(187, 394)))
T['rfoot_L'] = target('T_rfoot_L', ankle_front + Vector((0, 0, .05))); T['rfoot_R'] = target('T_rfoot_R', W(rooster, r_pt(585, 392)))
ik(hedge, 'Paw.Far', T['hpaw_far']); ik(hedge, 'Paw.Near', T['hpaw_near'])
ik(hedge, 'Shin.L', T['hfoot_L']); ik(hedge, 'Shin.R', T['hfoot_R'])
ik(rooster, 'Shin.L', T['rfoot_L']); ik(rooster, 'Shin.R', T['rfoot_R'])
grip_near_off = HANDLE_LEN - .16          # second fist a little further down the handle

# ---------------------------------------------------------------- camera / world / render
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.location = (.55, -30, 1.25); cam_d.ortho_scale = 6.6          # locked off: whole action in frame
world = bpy.data.worlds.new('W'); sc.world = world; world.color = lib.lin('#E2B77E')
r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y = 1920, 1080
sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'Standard'
r.film_transparent = False

# ---------------------------------------------------------------- helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def PP(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
EASE = {'io': lambda x: 3 * x * x - 2 * x * x * x, 'in': lambda x: x * x * x, 'out': lambda x: 1 - (1 - x) ** 3,
        'lin': lambda x: x, 'back': lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2}
def kp(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]; t1, v1 = keys[i][0], keys[i][1]
            e = EASE[keys[i][2] if len(keys[i]) > 2 else 'io'](PP(t, t0, t1))
            return v0 + (v1 - v0) * e
    return keys[-1][1]
def lerp(a, b, x): return a + (b - a) * x

def brot(rig, name, deg):
    """rotate a bone in the picture plane; + = counter-clockwise on screen"""
    pb = rig.pose.bones[name]; pb.rotation_mode = 'QUATERNION'
    ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
def bmove(rig, name, dx=0., dz=0.):
    """translate a root bone in world-ish units (converted to bone space)"""
    pb = rig.pose.bones[name]
    v = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, dz)) / rig.scale.x
    pb.location = v
def bscale(rig, name, sx=1., sz=1.):
    rig.pose.bones[name].scale = (sx, sz, 1) if False else (sx, sz, sx)

def spoon_point(bowl, rot, dist):
    a = math.radians(rot + 180)
    return Vector((bowl.x + math.cos(a) * dist, 0, bowl.z + math.sin(a) * dist))

HX0, HZ0 = hedge.location.x, hedge.location.z

def apply(t):
    # ---------------- Filfil acting beats
    lean = kp(t, [(0, 0.), (.2, 0.), (.38, 8.), (.55, 2.), (.62, -7., 'out'), (.8, -2.), (1.05, -4.), (1.45, -2.), (1.7, -12.),
                  (1.95, -9.), (2.45, -5.), (2.58, -12.), (2.85, 26., 'out'), (3.55, 29.)])
    lean += math.sin(t * 55) * 1.8 * PP(t, 2.85, 3.4) if t < 3.6 else 0                           # trembling grows
    crouch = kp(t, [(0, 0.), (.25, 0.), (.38, -.03), (.55, 0.), (1.95, 0.), (2.05, -.07), (2.15, -.02), (2.25, -.07), (2.45, -.05),
                    (2.58, -.02), (2.85, -.11, 'out'), (3.55, -.12)])
    head = kp(t, [(0, 0.), (.55, 0.), (.62, 10., 'out'), (.8, -14.), (1.05, -18.), (1.4, -8.), (1.5, -4.), (1.7, -16.), (1.95, -14.),
                  (2.1, 0.), (2.85, 12.), (3.55, 14.)])
    head += math.sin(t * 30) * 5 if 2.25 < t < 2.45 else 0                                       # shoulder/head wiggle
    spines = kp(t, [(2.58, 0.), (2.85, 14., 'out'), (3.55, 16.)])                                   # back arches with effort
    puff = kp(t, [(2.0, 1.), (2.35, 1.06), (2.45, 1.0), (2.85, 1.07)])                              # deep breath / puffing up
    # spoon: pinned until the toe lifts at 3.32-3.6, then springs back with him and drops
    rel = PP(t, 3.6, 4.0)
    bowl = Vector((BOWL.x - .55 * EASE['out'](rel), 0, BOWL.z - .02 * rel))
    srot = SPOON_ROT + (11 - SPOON_ROT if False else (-SPOON_ROT - 1)) * EASE['out'](rel) + (math.sin(t * 60) * .3 if 2.6 < t < 3.55 else 0)
    P['spoon'].location = (bowl.x, .7, bowl.z); P['spoon'].rotation_euler = (0, -math.radians(srot), 0)
    gf = spoon_point(bowl, srot, HANDLE_LEN); gn = spoon_point(bowl, srot, grip_near_off)

    if t < 3.6:
        hedge.location = (HX0, -.5, HZ0); hedge.rotation_euler = (0, 0, 0)
        brot(hedge, 'Body', lean); bmove(hedge, 'Body', 0, crouch)
        hedge.pose.bones['Body'].scale = (puff, 1 / puff, puff)
        brot(hedge, 'Head', head); brot(hedge, 'Spines', spines)
        # stomp, stomp: feet lift and plant (IK targets move)
        fL = W(hedge, h_pt(116, 400)) if False else Vector(T['hfoot_L']['rest'])
        fR = Vector(T['hfoot_R']['rest'])
        T['hfoot_L'].location = fL + Vector((0, 0, .09 * math.sin(PP(t, 1.95, 2.08) * math.pi)))
        T['hfoot_R'].location = fR + Vector((0, 0, .09 * math.sin(PP(t, 2.1, 2.23) * math.pi)))
        # paws locked on the handle; light tug moves nothing
        T['hpaw_far'].location = gf; T['hpaw_near'].location = gn
        for c in ('Paw.Far', 'Paw.Near'): hedge.pose.bones[c].constraints[0].influence = 1
    else:
        # released: snaps back onto his back and tumbles away to the left
        k = PP(t, 3.6, 4.4)
        for c in ('Paw.Far', 'Paw.Near'): hedge.pose.bones[c].constraints[0].influence = 1 - PP(t, 3.6, 3.7)
        x = HX0 - 3.4 * EASE['out'](k)
        tumble = 80 * EASE['out'](PP(t, 3.6, 3.8)) + 360 * EASE['out'](PP(t, 3.75, 4.4))
        hedge.location = (x, -.5, HZ0 + math.sin(min(1, k * 1.5) * math.pi) * .35)
        hedge.rotation_euler = (0, -math.radians(tumble), 0)
        brot(hedge, 'Body', 20); brot(hedge, 'Head', 20); brot(hedge, 'Spines', 0)
        hedge.pose.bones['Body'].scale = (1, 1, 1); bmove(hedge, 'Body', 0, 0)
        T['hpaw_far'].location = gf; T['hpaw_near'].location = gn
        T['hfoot_L'].location = Vector(T['hfoot_L']['rest']) + Vector((x - HX0, 0, .3))
        T['hfoot_R'].location = Vector(T['hfoot_R']['rest']) + Vector((x - HX0, 0, .3))
    # ---------------- Dahroor: never budges, watches him; lifts the toe slowly, follows him with his eyes, grins wider
    breath = math.sin(t * 2.2) * .012
    bmove(rooster, 'Chest', 0, breath)
    follow = PP(t, 3.62, 4.35)
    neck = kp(t, [(0, 0.), (2.8, 4.), (3.5, 5.), (4.35, 10.), (4.6, 4.)])
    hd = kp(t, [(0, 0.), (1.0, 3.), (2.8, 6.), (3.2, 10.), (3.35, 12.), (3.5, 6.), (4.35, 14.), (4.6, -4.), (5.0, -2.)])
    brot(rooster, 'Neck', neck); brot(rooster, 'Head', hd)
    brot(rooster, 'Tail', math.sin(t * 2.0) * 3); brot(rooster, 'Wing', math.sin(t * 2.2) * 1.5)
    lift = kp(t, [(3.3, 0.), (3.62, 1., 'io'), (4.2, 1.), (4.5, 0.)])
    T['rfoot_L'].location = Vector(T['rfoot_L']['rest']) + Vector((.03 * lift, 0, .07 * lift))
    brot(rooster, 'Foot.L', -32 * lift)                                     # toes rise politely
    T['rfoot_R'].location = Vector(T['rfoot_R']['rest'])

for k in ('hfoot_L', 'hfoot_R', 'rfoot_L', 'rfoot_R'): T[k]['rest'] = tuple(T[k].location)

def animated():
    return [P['spoon'], hedge, rooster] + list(T.values())

def bake():
    last = {}
    for f in range(NF):
        apply(f / FPS)
        for o in animated():
            for prop in ('location', 'rotation_euler', 'scale'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if f == 0 or last.get(k) != v: o.keyframe_insert(prop, frame=f); last[k] = v
        for rig in (hedge, rooster):
            for pb in rig.pose.bones:
                for prop in ('location', 'rotation_quaternion', 'scale'):
                    v = tuple(round(x, 5) for x in getattr(pb, prop)); k = (rig.name, pb.name, prop)
                    if f == 0 or last.get(k) != v: pb.keyframe_insert(prop, frame=f); last[k] = v
                for c in pb.constraints:
                    k = (rig.name, pb.name, 'inf'); v = round(c.influence, 4)
                    if f == 0 or last.get(k) != v: c.keyframe_insert('influence', frame=f); last[k] = v
    for o in animated() + [hedge, rooster]:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

bake()
if '--save' in ARGS: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'Last_Date_spoon_shot.blend'))
i = 0
while i < len(ARGS):
    if ARGS[i] == '--still':
        t = float(ARGS[i + 1]); sc.frame_set(int(round(t * FPS)))
        r.resolution_percentage = int(os.environ.get('PCT', '50'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 's_%04.2f.png' % t); bpy.ops.render.render(write_still=True); i += 2; continue
    if ARGS[i] == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f'); r.image_settings.file_format = 'PNG'
        r.use_overwrite = False; r.use_placeholder = True
        bpy.ops.render.render(animation=True)
    i += 1
