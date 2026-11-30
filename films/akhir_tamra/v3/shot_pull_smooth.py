"""SMOOTH PULL TEST (3 s) — re-animation of the spoon tug with continuous curves.
Original header follows:
Spoon tug (5 s) — Ali's puppets appended from Last_Date.blend into Blender 4.0 + painted Basra kitchen.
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
FPS, DUR = 24, 3.0; NF = int(FPS * DUR)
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


# ====================================================================== expression overlays (pupil in-betweens + faces)
H_ART = bpy.data.objects['Filfil - Artwork']; R_ART = bpy.data.objects['Dahroor - Artwork']
def tex_mat(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    tex = nt_.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    em = nt_.nodes.new('ShaderNodeEmission'); tr = nt_.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt_.nodes.new('ShaderNodeMixShader'); out = nt_.nodes.new('ShaderNodeOutputMaterial'); L = nt_.links.new
    L(tex.outputs['Color'], em.inputs['Color']); L(tex.outputs['Alpha'], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED'; m.shadow_method = 'NONE'; return m
EXPR = {}
for n in ('Filfil_toe1', 'Filfil_toe2', 'Filfil_toe3', 'Filfil_surprised'):
    o = H_ART.copy(); o.data = H_ART.data.copy(); o.name = 'Filfil ' + n
    o.data.materials[0] = tex_mat(n, os.path.join(HERE, 'assets_expr', n + '.png'))
    o.location = H_ART.location + Vector((0, -.03, 0)); o.hide_render = True
    (CH if SPLIT else sc.collection).objects.link(o); EXPR[n] = o
def face(name):
    for k, o in EXPR.items(): o.hide_render = (k != name)

# ====================================================================== smooth-curve toolkit
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def spl(t, keys):
    """cubic Hermite through (time, value) keys with Catmull-Rom tangents: velocity is continuous through
    every key, so nothing stops dead at a key pose. First/last keys ease in/out."""
    ts = [k[0] for k in keys]; vs = [k[1] for k in keys]
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    t0, t1 = ts[i], ts[i + 1]; v0, v1 = vs[i], vs[i + 1]; h = t1 - t0
    def tan(j):
        if j == 0 or j == len(ts) - 1: return 0.
        return (vs[j + 1] - vs[j - 1]) / (ts[j + 1] - ts[j - 1])
    m0, m1 = tan(i) * h, tan(i + 1) * h; u = (t - t0) / h
    return ((2 * u ** 3 - 3 * u * u + 1) * v0 + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * v1 + (u ** 3 - u * u) * m1)
def spring(t, t0, amp, freq, damp):
    """damped settle after an impact"""
    if t < t0: return 0.
    x = t - t0; return amp * math.exp(-damp * x) * math.cos(2 * math.pi * freq * x)
def lag(fn, t, d): return fn(t - d)          # overlapping action: a part follows the driver with a delay
def lerp(a, b, x): return a + (b - a) * x
def rot2(v, deg, pivot):
    a = math.radians(deg); d = v - pivot
    return Vector((pivot.x + d.x * math.cos(a) - d.z * math.sin(a), v.y, pivot.z + d.x * math.sin(a) + d.z * math.cos(a)))
def brot(rig, name, deg):
    pb = rig.pose.bones[name]; ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
def bmove(rig, name, dx=0., dz=0.):
    pb = rig.pose.bones[name]; pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, dz)) / rig.scale.x
def spoon_at(bowl, rot, dist):
    a = math.radians(rot + 180); return Vector((bowl.x + math.cos(a) * dist, 0, bowl.z + math.sin(a) * dist))

# ====================================================================== grip solver
K = {'pull': 1.0}                      # global amplitude of the body pull (shortened if the arms can't reach)
def ev():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); return dg
def shoulder_and_reach(dg, side='Far'):
    h = hedge.evaluated_get(dg); a = h.pose.bones['Arm.' + side]; p = h.pose.bones['Paw.' + side]
    L = (a.bone.length + p.bone.length) * abs(hedge.scale.z)
    return h.matrix_world @ a.head, L
def paw_tip(dg, side='Far'):
    h = hedge.evaluated_get(dg); return h.matrix_world @ h.pose.bones['Paw.' + side].tail
GRIP_NEAR_OFF = Vector((-.07, 0, -.025))
# feet stay flat on the table: each foot bone aims at a toe target (heel = ankle IK target, toe = this one)
for side, k in (('L', 'toe_L'), ('R', 'toe_R')):
    e = bpy.data.objects.new('T_' + k, None); (CH if SPLIT else sc.collection).objects.link(e); T[k] = e
    c = hedge.pose.bones['Foot.' + side].constraints.new('IK'); c.target = e; c.chain_count = 1; c.use_stretch = False
apply_rest_toes = True
# elbows bend up and out (pole target above him), never down onto the belly
POLE = bpy.data.objects.new('T_elbow_pole', None); (CH if SPLIT else sc.collection).objects.link(POLE)
for b in ('Paw.Far', 'Paw.Near'):
    c = hedge.pose.bones[b].constraints[0]; c.pole_target = POLE; c.pole_angle = math.radians(90)

# ====================================================================== the 3 s performance
REL = 1.96            # spoon lets go (after the toe is up)
LAND = 2.30           # feet touch the table again
# --- driver curves (each body part gets its own timing / weight) ---
hips_down = lambda t: spl(t, [(0, 0.), (.35, 0.), (.62, -.05), (.9, -.085), (1.4, -.11), (1.9, -.125)])      # knees bend
hips_back = lambda t: spl(t, [(0, 0.), (.55, 0.), (.9, -.03), (1.3, -.075), (1.75, -.11), (1.95, -.12)])     # pelvis drives back
lean_c    = lambda t: spl(t, [(0, 0.), (.5, 0.), (.75, -3.), (1.05, 8.), (1.45, 17.), (1.95, 24.)])           # small anticipation, then back
spine_c   = lambda t: spl(t, [(0, 0.), (.7, 0.), (1.1, 4.), (1.5, 9.), (1.95, 13.)])                           # back arches (heavier: lags)
head_c    = lambda t: spl(t, [(0, 0.), (.12, -4.), (.35, -10.), (.6, -9.), (1.0, -12.), (1.5, -15.), (1.95, -17.)]) # eyes lead, head follows to the toe
heel_dig  = lambda t: spl(t, [(0, 0.), (.4, 0.), (.6, -.025), (.75, -.02), (1.95, -.02)])                     # heels press in (tiny), then stay planted

def apply(t):
    # ---------------- Filfil
    if t < REL:
        trem = math.sin(t * 50) * 1.4 * clamp((t - 1.35) / .5) + math.sin(t * 33) * .6 * clamp((t - 1.5) / .4)
        lean = lean_c(t) * K['pull'] + trem
        brot(hedge, 'Body', lean); bmove(hedge, 'Body', hips_back(t) * K['pull'], hips_down(t) * K['pull'])
        brot(hedge, 'Spines', lag(spine_c, t, .08)); brot(hedge, 'Head', lag(head_c, t, .04))
        hedge.pose.bones['Body'].scale = (1, 1, 1)
        hedge.location = H0.copy(); hedge.rotation_euler = (0, 0, 0)
        for k in ('heel_L', 'heel_R'): T[k].location = REST[k] + Vector((0, 0, heel_dig(t) * .3))     # heels press, never slide
        for k in ('toe_L', 'toe_R'): T[k].location = REST[k].copy()
        bowl = BOWL.copy(); srot = SPOON_ROT + math.sin(t * 60) * .25 * clamp((t - 1.3) / .5)
        # eyes: pupils travel down to his toe through painted in-betweens, then his own strained face takes over
        face('Filfil_toe1' if t < .14 else 'Filfil_toe2' if t < .24 else 'Filfil_toe3' if t < .62 else None)
    else:
        # recoil: short arc back, still clutching the spoon; stretch in the air, squash on landing, knees absorb, spines sway
        u = clamp((t - REL) / (LAND - REL))
        air = t < LAND
        dx = -.42 * (1 - (1 - u) ** 2.2)                         # fast out, slowing as gravity takes over
        dz = .24 * math.sin(math.pi * u) if air else 0.
        tilt = (16 * math.sin(math.pi * u) * (1 - .3 * u)) if air else spring(t, LAND, -5., 2.2, 5.)
        pivot = HEEL + Vector((dx, 0, dz))
        hedge.location = rot2(H0 + Vector((dx, 0, dz)), tilt, pivot); hedge.location.y = H0.y
        hedge.rotation_euler = (0, -math.radians(tilt), 0)
        if air:
            lean = lerp(24 * K['pull'], 6, u); drop = lerp(-.125 * K['pull'], -.02, min(1, u * 1.6)); back = lerp(-.12 * K['pull'], -.02, u)
            sq = 1 + .08 * math.sin(math.pi * u)                  # stretch in flight
        else:
            lean = 6 + spring(t, LAND, 6., 1.6, 4.); back = -.02
            drop = -.16 * math.exp(-6 * (t - LAND)) * math.cos(2 * math.pi * 1.7 * (t - LAND))   # knees take the shock, then recover
            sq = 1 - .1 * math.exp(-9 * (t - LAND))               # squash on contact
        brot(hedge, 'Body', lean); bmove(hedge, 'Body', back, drop)
        hedge.pose.bones['Body'].scale = (1 / math.sqrt(sq), sq, 1 / math.sqrt(sq))
        spines = (lerp(13, -6, u) if air else -6 * math.exp(-4 * (t - LAND)) + spring(t, LAND, 9., 3.0, 4.5))   # spines whip and sway
        brot(hedge, 'Spines', spines); brot(hedge, 'Head', (lerp(-17, 8, u) if air else spring(t, LAND, -10., 2.4, 5.)))
        for k in ('heel_L', 'heel_R'):
            v = REST[k] + Vector((dx, 0, dz + (.1 * math.sin(math.pi * u) if air else 0)))
            T[k].location = rot2(v, tilt, pivot)
        for k in ('toe_L', 'toe_R'):
            v = REST[k] + Vector((dx, 0, dz + (.1 * math.sin(math.pi * u) if air else 0)))
            T[k].location = rot2(v, tilt, pivot)
        # the spoon stays in his fists: it rides rigidly with him
        b0 = BOWL + Vector((dx, 0, dz)); bowl = rot2(b0, tilt, pivot); srot = SPOON_ROT + tilt
        face('Filfil_surprised' if t < LAND + .35 else None)
    P['spoon'].location = (bowl.x, .7, bowl.z); P['spoon'].rotation_euler = (0, -math.radians(srot), 0)
    T['paw_far'].location = spoon_at(bowl, srot, HANDLE_LEN)
    T['paw_near'].location = spoon_at(bowl, srot, HANDLE_LEN)               # both fists on the same point of the handle
    for k in ('paw_far', 'paw_near'): T[k].location.y = H0.y           # same drawing plane as the arms (IK stays flat)
    POLE.location = (H0.x + .45, H0.y, H0.z + 3.0)
    # ---------------- Dahroor: eye on him the whole time (head tracks his hips), toe up at the peak, follows the fall
    track = spl(t, [(0, 0.), (.4, 2.), (1.0, 4.), (1.6, 7.), (1.95, 8.), (2.2, 14.), (2.5, 17.), (3.0, 16.)])
    brot(rooster, 'Head', lag(lambda x: track, t, 0)); brot(rooster, 'Neck', spl(t, [(0, 0.), (1.95, 2.), (2.4, 6.), (3.0, 5.)]))
    lift = spl(t, [(0, 0.), (1.72, 0.), (1.84, .45), (1.95, 1.), (2.6, 1.), (2.95, .2)])
    T['r_front'].location = REST['r_front'] + Vector((.03 * lift, 0, .2 * lift))
    brot(rooster, 'Foot.L', -20 * lift)
    bmove(rooster, 'Chest', 0, math.sin(t * 2.2) * .01)
    brot(rooster, 'Tail', math.sin(t * 2.0) * 3); brot(rooster, 'Wing', math.sin(t * 2.2) * 1.5)

if SPLIT: sc.view_layers[0].layer_collection.children['CHARS'].exclude = False   # characters evaluated while solving
def _rest_toes():
    for b in hedge.pose.bones: b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
    for k in ('toe_L', 'toe_R'): T[k].location = (0, 0, -50)          # far away + chain 1: harmless while measuring
    dg = ev(); he = hedge.evaluated_get(dg)
    for side, k in (('L', 'toe_L'), ('R', 'toe_R')):
        REST[k] = he.matrix_world @ he.pose.bones['Foot.' + side].tail
_rest_toes()
def fit_grip():
    global H0
    x0 = H0.x
    def worst(xx):
        global H0
        H0 = Vector((xx, H0.y, H0.z)); apply(0.); dg = ev(); r_ = 0.
        for side, tk in (('Far', 'paw_far'), ('Near', 'paw_near')):
            Sx, Lx = shoulder_and_reach(dg, side); r_ = max(r_, Vector((T[tk].location.x - Sx.x, 0, T[tk].location.z - Sx.z)).length / Lx)
        return r_
    worst(x0); S0, _ = shoulder_and_reach(ev(), 'Far')
    lo_, hi_ = x0 - .6, x0 + (T['paw_far'].location.x - .05 - S0.x)   # shoulder stays behind (left of) the grip: ratio is monotonic here
    for _ in range(24):
        mid = (lo_ + hi_) / 2
        if worst(mid) > .66: lo_ = mid
        else: hi_ = mid
    shift = hi_ - x0
    H0 = Vector((x0 + shift, H0.y, H0.z)); hedge.location = H0.copy()
    for k in ('heel_L', 'heel_R'): REST[k] = REST[k] + Vector((shift, 0, 0))
    globals()['HEEL'] = HEEL + Vector((shift, 0, 0))
    # largest pull amplitude that keeps both arms connected (max extension 97 %)
    lo, hi = 0., 1.
    def ok(k):
        K['pull'] = k
        for f in range(0, int(REL * FPS) + 1, 2):
            apply(f / FPS); dg = ev()
            for side, tk in (('Far', 'paw_far'), ('Near', 'paw_near')):
                Sx, Lx = shoulder_and_reach(dg, side)
                d_ = Vector((T[tk].location.x - Sx.x, 0, T[tk].location.z - Sx.z)).length
                if d_ > .96 * Lx: return False
        return True
    if ok(1.): K['pull'] = 1.
    else:
        for _ in range(9):
            mid = (lo + hi) / 2
            if ok(mid): lo = mid
            else: hi = mid
        K['pull'] = lo
    print('GRIP shift %.3f  pull amplitude %.2f' % (shift, K['pull']))
fit_grip()

def bake():
    last = {}
    f_rel = int(math.ceil(REL * FPS))
    held = {}
    for f in range(NF):
        t = f / FPS
        apply(t)
        if f >= f_rel:
            if not held:     # freeze the arms in their evaluated (IK) pose, hand the spoon to the paw
                apply(REL); dg = ev(); he = hedge.evaluated_get(dg)
                for b in ('Arm.Far', 'Paw.Far', 'Arm.Near', 'Paw.Near'):
                    pb = hedge.pose.bones[b]
                    mb = hedge.convert_space(pose_bone=pb, matrix=he.pose.bones[b].matrix, from_space='POSE', to_space='LOCAL')
                    held[b] = mb.to_quaternion()
                paw_w = he.matrix_world @ he.pose.bones['Paw.Far'].matrix
                held['spoon_rel'] = paw_w.inverted() @ P['spoon'].matrix_world
                apply(t)
            for b in ('Arm.Far', 'Paw.Far', 'Arm.Near', 'Paw.Near'):
                hedge.pose.bones[b].rotation_quaternion = held[b]
            for b in ('Paw.Far', 'Paw.Near'): hedge.pose.bones[b].constraints[0].influence = 0.
            dg = ev(); he = hedge.evaluated_get(dg)
            mw = he.matrix_world @ he.pose.bones['Paw.Far'].matrix @ held['spoon_rel']
            P['spoon'].matrix_world = mw
        else:
            for b in ('Paw.Far', 'Paw.Near'): hedge.pose.bones[b].constraints[0].influence = 1.
        for o in [P['spoon'], hedge] + list(T.values()):
            for prop in ('location', 'rotation_euler', 'scale'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if True: o.keyframe_insert(prop, frame=f); last[k] = v
        for o in EXPR.values():
            k = (o.name, 'h'); v = o.hide_render
            if True: o.keyframe_insert('hide_render', frame=f); last[k] = v
        for rig in (hedge, rooster):
            for pb in rig.pose.bones:
                for prop in ('location', 'rotation_quaternion', 'scale'):
                    v = tuple(round(x, 5) for x in getattr(pb, prop)); k = (rig.name, pb.name, prop)
                    if True: pb.keyframe_insert(prop, frame=f); last[k] = v
                for c in pb.constraints:
                    k = (rig.name, pb.name, 'inf'); v = round(c.influence, 3)
                    if True: c.keyframe_insert('influence', frame=f); last[k] = v
    for o in bpy.data.objects:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kf in fc.keyframe_points: kf.interpolation = 'LINEAR'
    for o in [hedge]:
        for fc in o.animation_data.action.fcurves:
            if 'influence' in fc.data_path:
                for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT'

bake()
if SPLIT: sc.view_layers[0].layer_collection.children['CHARS'].exclude = True    # render layer split restored
if '--save' in ARGS: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'pull_smooth_test.blend'))
i = 0
while i < len(ARGS):
    if ARGS[i] == '--still':
        t = float(ARGS[i + 1]); sc.frame_set(int(round(t * FPS)))
        r.resolution_percentage = int(os.environ.get('PCT', '40'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'p_%04.2f.png' % t); bpy.ops.render.render(write_still=True); i += 2; continue
    if ARGS[i] == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f'); r.image_settings.file_format = 'PNG'
        bpy.ops.render.render(animation=True)
    i += 1
