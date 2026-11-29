"""Spoon tug (5 s) — Ali's puppets appended from Last_Date.blend into Blender 4.0 + painted Basra kitchen.
blender -b --python shot_spoon.py -- [--still T ...] [--anim] [--save]      env: OUT, PCT

4.0 fix (found by test_import.py): the 4.3 file relies on EEVEE-Next, which handles alpha without a blend
mode; legacy EEVEE renders the art OPAQUE (black boxes). We set blend_method='CLIP' (clean edges, no white
fringe). Rigs, weights and packed artwork transfer unchanged.

Acting
 0.00-0.50  light tug, nothing moves
 0.50-1.00  surprise: head jerks back, small recoil
 1.00-1.45  looks down the handle at Dahroor's foot
 1.45-1.90  suspicion: leans in, head forward
 1.90-2.40  settles: heels fixed, sinks into his knees, shuffles his weight
 2.40-3.40  heave: body drops and drives back from knees + hips, back arches, trembling;
            paws stay on the handle, handle runs under his chin (teeth & cheeks stay visible)
 3.28-3.45  Dahroor's foot leaves the spoon FIRST
 3.45-4.30  only then Filfil recoils, still clutching the spoon, and lands on his back
 3.50-5.00  Dahroor's head follows him, then a chuckle bob
"""
import bpy, math, os, sys
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'v2'))
import lib

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 5.0; NF = int(FPS * DUR)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
lib.build_set(); P = lib.build_props()

# ---------------------------------------------------------------- append Ali's puppets (unchanged rigs + art)
SRC = os.path.join(HERE, 'Last_Date.blend')
want = ['Dahroor - Pose', 'Dahroor - Artwork', 'Filfil - Pose', 'Filfil - Artwork']
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in want]
for o in dst.objects:
    sc.collection.objects.link(o)
    if o.type == 'MESH':
        for m in o.data.materials:
            m.blend_method = os.environ.get('BLEND', 'HASHED'); m.alpha_threshold = .5; m.shadow_method = 'NONE'
            for nd in m.node_tree.nodes:      # same art, edge-decontaminated copy (assets_clean/, see clean_edges.py)
                if nd.type == 'TEX_IMAGE' and os.environ.get('CLEAN', '1') == '1':
                    nd.image = bpy.data.images.load(os.path.join(HERE, 'assets_clean', nd.image.name.split('.png')[0] + '.png'))
rooster = bpy.data.objects['Dahroor - Pose']; hedge = bpy.data.objects['Filfil - Pose']
for rig in (rooster, hedge):
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'

def sheet(box, s):
    left, top, right, bottom = box
    return lambda x, y: Vector(((x - left) * s, 0, (bottom - y) * s))
r_pt = sheet((272, 0, 760, 427), .013); h_pt = sheet((0, 100, 274, 427), .011)
SR, SH = .5, .42
rooster.scale = (SR,) * 3; hedge.scale = (SH,) * 3
rooster.location = (.25, .2, -(427 - 398) * .013 * SR)          # feet on the table
hedge.location = (-2.0, -.5, -(427 - 404) * .011 * SH)
bpy.context.view_layer.update()
def W(rig, v): return rig.matrix_world @ v

# spoon geometry: bowl under Dahroor's front toes, handle up to Filfil's fists, ending just past them
toe = W(rooster, r_pt(382, 394))
BOWL = Vector((toe.x + .22, 0, .17))
fist = W(hedge, h_pt(254, 281))
HANDLE_LEN = 1.74          # handle ends just behind his fists
dz = fist.z - .13 - BOWL.z    # grip lowered: the handle runs under his chin
dxn = math.sqrt(HANDLE_LEN ** 2 - dz * dz)
hedge.location.x += (BOWL.x - dxn) - fist.x + .16                # arms start bent, so they can straighten as he heaves back
bpy.context.view_layer.update()
GRIP = Vector((BOWL.x - dxn, 0, BOWL.z + dz))
SPOON_ROT = math.degrees(math.atan2(dz, -dxn)) - 180
P['plate'].location = (BOWL.x - 1.25, 1.0, .05); P['date'].location = (BOWL.x - 1.2, .6, .16)
P['glass'].location = (BOWL.x + 3.0, .9, 0)

# ---------------------------------------------------------------- IK
def target(name, pos):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = pos; e.empty_display_size = .05; return e
def ik(rig, bone, tgt):
    c = rig.pose.bones[bone].constraints.new('IK'); c.target = tgt; c.chain_count = 2; c.use_stretch = False; return c
T = {'paw_far': target('T_paw_far', GRIP), 'paw_near': target('T_paw_near', GRIP),
     'heel_L': target('T_heel_L', W(hedge, h_pt(116, 400))), 'heel_R': target('T_heel_R', W(hedge, h_pt(187, 394))),
     'r_front': target('T_r_front', W(rooster, r_pt(429, 385)) + Vector((0, 0, .04))), 'r_back': target('T_r_back', W(rooster, r_pt(585, 392)))}
REST = {k: v.location.copy() for k, v in T.items()}
ik(hedge, 'Paw.Far', T['paw_far']); ik(hedge, 'Paw.Near', T['paw_near'])
ik(hedge, 'Shin.L', T['heel_L']); ik(hedge, 'Shin.R', T['heel_R'])
ik(rooster, 'Shin.L', T['r_front']); ik(rooster, 'Shin.R', T['r_back'])
HEEL = (W(hedge, h_pt(116, 400)) + W(hedge, h_pt(187, 394))) / 2
H0 = hedge.location.copy()

# ---------------------------------------------------------------- camera / render
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.location = ((HEEL.x - .9 + BOWL.x + 2.6) / 2, -30, 1.3); cam_d.ortho_scale = 6.9       # locked off
world = bpy.data.worlds.new('W'); sc.world = world; world.color = lib.lin('#E2B77E')
r = sc.render; r.engine = os.environ.get('ENGINE', 'BLENDER_EEVEE'); r.resolution_x, r.resolution_y = 1920, 1080
sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'Standard'
sc.cycles.samples = 16; sc.cycles.use_denoising = False

# ---------------------------------------------------------------- layers: painted set (Grease Pencil) behind, puppets on top
# Blender 4.0 draws Grease Pencil over meshes regardless of depth (and Cycles adds GP as an overlay), so the puppets
# render in their own view layer on a transparent film and the compositor lays them over the kitchen.
SPLIT = os.environ.get('SPLIT', '1') == '1'
if os.environ.get('FILFIL_REST') == '1': hedge.data.pose_position = 'REST'
if os.environ.get('PINK') == '1':
    pink = bpy.data.materials.new('debug pink'); pink.use_nodes = True; nt_ = pink.node_tree; nt_.nodes.clear()
    em_ = nt_.nodes.new('ShaderNodeEmission'); em_.inputs['Color'].default_value = (1, .05, .6, 1)
    o_ = nt_.nodes.new('ShaderNodeOutputMaterial'); nt_.links.new(em_.outputs[0], o_.inputs['Surface'])
    bpy.data.objects['Filfil - Artwork'].data.materials[0] = pink
CH = bpy.data.collections.new('CHARS'); ST = bpy.data.collections.new('SET')
if SPLIT:
    sc.collection.children.link(CH); sc.collection.children.link(ST)
    char_objs = {rooster, hedge, bpy.data.objects['Dahroor - Artwork'], bpy.data.objects['Filfil - Artwork']} | set(T.values())
    for o in list(sc.collection.objects):
        if o == cam: continue
        (CH if o in char_objs else ST).objects.link(o); sc.collection.objects.unlink(o)
    vl_set = sc.view_layers[0]; vl_set.name = 'Set'
    vl_ch = sc.view_layers.new('Chars')
    vl_set.layer_collection.children['CHARS'].exclude = True
    vl_ch.layer_collection.children['SET'].exclude = True
    r.film_transparent = True
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    n_set = nt.nodes.new('CompositorNodeRLayers'); n_set.layer = 'Set'
    n_ch = nt.nodes.new('CompositorNodeRLayers'); n_ch.layer = 'Chars'
    ao = nt.nodes.new('CompositorNodeAlphaOver'); out = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(n_set.outputs['Image'], ao.inputs[1]); nt.links.new(n_ch.outputs['Image'], ao.inputs[2]); nt.links.new(ao.outputs['Image'], out.inputs['Image'])

# ---------------------------------------------------------------- helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def PP(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
EASE = {'io': lambda x: 3 * x * x - 2 * x * x * x, 'in': lambda x: x * x * x, 'out': lambda x: 1 - (1 - x) ** 3, 'lin': lambda x: x}
def kp(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]; t1, v1 = keys[i][0], keys[i][1]
            return v0 + (v1 - v0) * EASE[keys[i][2] if len(keys[i]) > 2 else 'io'](PP(t, t0, t1))
    return keys[-1][1]
def rot2(v, deg, pivot):
    a = math.radians(deg); d = v - pivot
    return Vector((pivot.x + d.x * math.cos(a) - d.z * math.sin(a), v.y, pivot.z + d.x * math.sin(a) + d.z * math.cos(a)))
def brot(rig, name, deg):
    pb = rig.pose.bones[name]
    ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
def bmove(rig, name, dx=0., dz=0.):
    pb = rig.pose.bones[name]
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, dz)) / rig.scale.x
def spoon_at(bowl, rot, dist):
    a = math.radians(rot + 180); return Vector((bowl.x + math.cos(a) * dist, 0, bowl.z + math.sin(a) * dist))

def apply(t):
    # ---------------- Filfil body: drops and drives back from knees and hips
    lean = kp(t, [(0, 0.), (.2, 0.), (.38, 5.), (.5, 1.), (.58, 8., 'out'), (.8, 3.), (1.0, -3.), (1.45, -3.), (1.7, -9.), (1.9, -7.),
                  (2.4, -2.), (2.55, -6.), (2.85, 12., 'out'), (3.4, 14.)])
    lean += math.sin(t * 55) * 1.5 * PP(t, 2.85, 3.3) if t < 3.45 else 0
    drop = kp(t, [(0, 0.), (.25, 0.), (.38, -.02), (.5, 0.), (1.9, 0.), (2.05, -.04), (2.2, -.02), (2.3, -.045), (2.4, -.04),
                  (2.55, -.03), (2.85, -.08, 'out'), (3.4, -.09)])
    back = kp(t, [(0, 0.), (2.4, 0.), (2.55, .03), (2.85, -.07, 'out'), (3.4, -.08)])
    head = kp(t, [(0, 0.), (.5, 0.), (.58, 14., 'out'), (.8, 6.), (1.0, -10.), (1.45, -12.), (1.7, -16.), (1.9, -12.), (2.4, -6.),
                  (2.85, -16.), (3.4, -18.)])            # head stays forward over the handle so the face reads
    head += math.sin(t * 28) * 4 if 2.2 < t < 2.4 else 0
    spines = kp(t, [(2.55, 0.), (2.85, 8., 'out'), (3.4, 9.)])
    brot(hedge, 'Body', lean); bmove(hedge, 'Body', back, drop)
    brot(hedge, 'Head', head); brot(hedge, 'Spines', spines)
    # heels stay planted (small weight shuffle only)
    T['heel_L'].location = REST['heel_L'] + Vector((0, 0, .05 * math.sin(PP(t, 2.0, 2.12) * math.pi)))
    T['heel_R'].location = REST['heel_R'] + Vector((0, 0, .05 * math.sin(PP(t, 2.15, 2.27) * math.pi)))

    # ---------------- spoon + recoil
    rel = PP(t, 3.45, 4.3)                                 # Filfil only flies back AFTER the foot is off
    fall = 72 * EASE['out'](PP(t, 3.45, 3.95))              # tips onto his back (pivot at the heels)
    slide = -1.25 * EASE['out'](rel)
    hop = math.sin(min(1, rel * 1.4) * math.pi) * .25
    tremble = math.sin(t * 60) * .25 if 2.6 < t < 3.45 else 0
    bowl = BOWL.copy(); srot = SPOON_ROT + tremble
    if t >= 3.45:   # spoon travels rigidly with Filfil (he is still holding it)
        b2 = rot2(BOWL, fall, HEEL) + Vector((slide, 0, hop)); bowl = b2; srot = SPOON_ROT + fall
        hedge.location = rot2(H0, fall, HEEL) + Vector((slide, 0, hop)); hedge.rotation_euler = (0, -math.radians(fall), 0)
        for k in ('heel_L', 'heel_R'):
            T[k].location = rot2(REST[k], fall, HEEL) + Vector((slide, 0, hop))
    else:
        hedge.location = H0.copy(); hedge.rotation_euler = (0, 0, 0)
    P['spoon'].location = (bowl.x, .7, bowl.z); P['spoon'].rotation_euler = (0, -math.radians(srot), 0)
    T['paw_far'].location = spoon_at(bowl, srot, HANDLE_LEN)
    T['paw_near'].location = spoon_at(bowl, srot, HANDLE_LEN - .0) + rot2(Vector((-.12, 0, -.06)), srot - SPOON_ROT, Vector((0, 0, 0)))

    # ---------------- Dahroor: foot leaves the spoon first, head follows Filfil, chuckle
    lift = kp(t, [(3.28, 0.), (3.45, 1., 'out'), (4.4, 1.), (4.7, 0.)])
    T['r_front'].location = REST['r_front'] + Vector((.04 * lift, 0, .22 * lift))
    brot(rooster, 'Foot.L', -18 * lift)
    T['r_back'].location = REST['r_back']
    breath = math.sin(t * 2.2) * .01
    chuckle = abs(math.sin((t - 4.45) * 18)) * .03 * PP(t, 4.45, 4.6) * (1 - PP(t, 4.9, 5.0)) if t > 4.45 else 0
    bmove(rooster, 'Chest', 0, breath + chuckle)
    watch = kp(t, [(0, 0.), (2.85, 4.), (3.4, 6.), (3.5, 6.), (4.3, 16.), (4.45, 10.), (5.0, 8.)])     # follows him down-left
    brot(rooster, 'Neck', kp(t, [(0, 0.), (3.5, 2.), (4.3, 8.), (4.6, 3.)])); brot(rooster, 'Head', watch)
    brot(rooster, 'Tail', math.sin(t * 2.0) * 3); brot(rooster, 'Wing', math.sin(t * 2.2) * 1.5)

def bake():
    last = {}
    objs = [P['spoon'], hedge] + list(T.values())
    for f in range(NF):
        apply(f / FPS)
        for o in objs:
            for prop in ('location', 'rotation_euler'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if f == 0 or last.get(k) != v: o.keyframe_insert(prop, frame=f); last[k] = v
        for rig in (hedge, rooster):
            for pb in rig.pose.bones:
                for prop in ('location', 'rotation_quaternion'):
                    v = tuple(round(x, 5) for x in getattr(pb, prop)); k = (rig.name, pb.name, prop)
                    if f == 0 or last.get(k) != v: pb.keyframe_insert(prop, frame=f); last[k] = v
    for o in objs + [rooster]:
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
        r.filepath = os.path.join(os.environ.get('OUT', HERE), os.environ.get('TAG', '') + 's_%04.2f.png' % t); bpy.ops.render.render(write_still=True); i += 2; continue
    if ARGS[i] == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f'); r.image_settings.file_format = 'PNG'
        r.use_overwrite = False; r.use_placeholder = True
        bpy.ops.render.render(animation=True)
    i += 1
