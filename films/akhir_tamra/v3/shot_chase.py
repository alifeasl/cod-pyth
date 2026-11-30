"""Teapot chase (5 s) — same smooth method as the approved spoon pull (see ../ANIMATION_NOTES.md).
blender -b --python shot_chase.py -- [--still T ...] [--anim] [--save] [--check]      env: OUT, PCT

Beats (locked-off camera, everything reads with the sound off)
 0.00-1.55  Filfil, curled into a ball with the date, rolls left and shoots UNDER the teapot handle.
 0.10-2.10  Dahroor runs after him (planted feet on every contact, push-off, lift, body bob, forward lean),
            dives his head after him -> head goes INTO the handle loop and jams (2.10).
 2.10-3.10  he doesn't notice: legs keep running two strides in the air (body tipped up, pivoting on the stuck head),
            the back leg stops first (2.75), then the front one (3.05).
 3.10-3.65  dead pause, legs dangling, tail settles.
 3.65-4.05  two embarrassed blinks.
 4.15-5.00  eyes pop: he realises he's stuck.
Teapot is mirrored so its handle faces the chase (characters run right->left, as Dahroor is drawn).
"""
import bpy, math, os, sys, json
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'v2'))
import lib
from lib import gobj, stroke, cr, ell, boil, INK

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 5.0; NF = int(FPS * DUR)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1

# ====================================================================== set
lib.build_set(); P = lib.build_props()
for k in ('plate', 'date', 'spoon', 'glass'): P[k].scale = (0, 1, 0)
TEA_X = 0.0
teapot = gobj('teapot', None, x=TEA_X, d=1.2)
stroke(teapot, cr([(-1.25, .05), (-1.45, .85), (-1.15, 1.6), (-.45, 1.95), (.45, 1.95), (1.15, 1.6), (1.45, .85), (1.25, .05)], 6), line=INK, fill='#D6D2C6', w=30)
lid = gobj('teaLid', None, x=TEA_X, d=1.15)
stroke(lid, cr([(-.55, 1.95), (-.45, 2.2), (0, 2.3), (.45, 2.2), (.55, 1.95)], 5, False), line=INK, fill='#BDB8AA', w=26)
stroke(lid, ell(0, 2.42, .15, .12, 14), line=INK, fill='#9A958A', w=22)
boil(lid, .03)
stroke(teapot, cr([(1.35, 1.0), (1.95, 1.35), (2.3, 1.95), (2.15, 2.05), (1.85, 1.55), (1.3, 1.35)], 5), line=INK, fill='#C9C4B6', w=26)
stroke(teapot, cr([(-.8, 1.45), (-.55, 1.7), (-.25, 1.78)], 4, False), line='#FFFFFF', w=60, closed=False, la=.8)
stroke(teapot, ell(0, .9, .55, .32, 30), line=None, fill='#5E9AC0', w=0, fa=.6)
boil(teapot, .03)
handle = gobj('teaHandle', None, x=TEA_X, d=-1.1)
hp = [(-1.2, 1.6), (-2.05, 1.7), (-2.45, 1.35), (-2.2, .95), (-1.38, .98)]
stroke(handle, cr(hp, 6, False), line=INK, w=110, closed=False, taper=False)
stroke(handle, cr(hp, 6, False), line='#B7B2A4', w=72, closed=False, taper=False)
TS = 1.3                                                       # teapot scale: the handle loop sits at Dahroor's head height
for o in (teapot, handle, lid): o.scale = (-TS, 1, TS)              # mirrored: handle on the right, facing the chase
HOLE = Vector((TEA_X + 1.78 * TS, 0, 1.30 * TS))               # centre of the handle loop (world)
speed = gobj('speed', None, d=-1.0)
for k in range(3): stroke(speed, [(.1 + k * .05, -.18 + k * .18), (.75 + k * .1, -.18 + k * .18)], line='#8E6A48', w=18, closed=False, la=.7)
dustpuff = gobj('dust', None, d=-1.0)
for k in range(4): stroke(dustpuff, ell(k * .12, .03 * (k % 2), .08 + .02 * k, .06 + .015 * k, 12), line='#B89A78', fill='#E9D8BC', w=10, fa=.8)
dustpuff.scale = (0, 1, 0)
FRONT_OBJS = {handle, speed, dustpuff}

# ====================================================================== puppets
SRC = os.path.join(HERE, 'Last_Date.blend')
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in ('Dahroor - Pose', 'Dahroor - Artwork')]
for o in dst.objects: sc.collection.objects.link(o)
rooster = bpy.data.objects['Dahroor - Pose']; R_ART = bpy.data.objects['Dahroor - Artwork']
def tex_mat(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial'); L = nt.links.new
    L(tex.outputs['Color'], em.inputs['Color']); L(tex.outputs['Alpha'], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED'; m.shadow_method = 'NONE'; return m
R_ART.data.materials[0] = tex_mat('Dahroor paint', os.path.join(HERE, 'assets_clean', 'Dahroor.png'))
for pb in rooster.pose.bones: pb.rotation_mode = 'QUATERNION'
EXPR = {}
for n in ('Dahroor_proud', 'Dahroor_surprised'):
    o = R_ART.copy(); o.data = R_ART.data.copy(); o.name = 'Dahroor ' + n; sc.collection.objects.link(o)
    o.data.materials[0] = tex_mat(n, os.path.join(HERE, 'assets_expr', n + '.png')); o.location = R_ART.location + Vector((0, -.03, 0))
    o.hide_render = True; EXPR[n] = o
bpy.ops.mesh.primitive_plane_add(size=1); ball = bpy.context.object; ball.name = 'Filfil ball'
ball.rotation_euler = (math.pi / 2, 0, 0); ball.data.materials.append(tex_mat('ball', os.path.join(HERE, 'assets_expr', 'Filfil_ball.png')))
BALL_D = .66; ball.scale = (BALL_D, BALL_D, 1)      # small enough to pass through the handle loop

def sheet(box, s):
    left, top, right, bottom = box
    return lambda x, y: Vector(((x - left) * s, 0, (bottom - y) * s))
r_pt = sheet((272, 0, 760, 427), .013)
SR = .5; R_Z = -(427 - 398) * .013 * SR; RY = .2
rooster.scale = (SR, SR, SR); rooster.location = (0, RY, R_Z)
bpy.context.view_layer.update()
def local(v): return rooster.matrix_world.inverted() @ (rooster.matrix_world @ v)
# rest points (rig-local) used by the gait
HIP = {'L': r_pt(479, 312), 'R': r_pt(550, 314)}               # L = front leg (sheet left), R = back leg
ANK = {'L': r_pt(429, 385), 'R': r_pt(585, 392)}
TOE = {'L': r_pt(382, 394), 'R': r_pt(635, 398)}
HEAD = r_pt(380, 132)                                          # middle of the head, used to aim it into the handle loop

# ====================================================================== IK (ankles + flat feet)
def target(name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.empty_display_size = .05; return e
T = {}
for s_ in ('L', 'R'):
    T['ank' + s_] = target('T_ank' + s_); T['toe' + s_] = target('T_toe' + s_)
POLE = target('T_unused')
# analytic two-bone leg solve (exact, no IK convergence issues): rest angles/lengths from the armature
def _ang(v): return math.degrees(math.atan2(v.z, v.x))
LEG = {}
for s_ in ('L', 'R'):
    b1, b2, b3 = (rooster.data.bones[n + '.' + s_] for n in ('Leg', 'Shin', 'Foot'))
    LEG[s_] = dict(a1=_ang(b1.tail_local - b1.head_local), a2=_ang(b2.tail_local - b2.head_local), a3=_ang(b3.tail_local - b3.head_local),
                   L1=b1.length * SR, L2=b2.length * SR,
                   bend=1 if ((b1.tail_local - b1.head_local).x * (b2.tail_local - b1.head_local).z - (b1.tail_local - b1.head_local).z * (b2.tail_local - b1.head_local).x) > 0 else -1)
def solve_legs(body_deg):
    """body_deg = world rotation of the Chest (rig tip + chest lean). Sets Leg/Shin/Foot so the ankle hits T_ank and the foot points at T_toe."""
    for s_ in ('L', 'R'):
        for n in ('Leg', 'Shin', 'Foot'): brot(n + '.' + s_, 0.)
    dg = ev(); re = rooster.evaluated_get(dg)
    for s_ in ('L', 'R'):
        d = LEG[s_]; hip = re.matrix_world @ re.pose.bones['Leg.' + s_].head
        ank = T['ank' + s_].location; toe = T['toe' + s_].location
        dx, dz = ank.x - hip.x, ank.z - hip.z; D = max(1e-4, min(math.hypot(dx, dz), d['L1'] + d['L2'] - 1e-4))
        base = math.degrees(math.atan2(dz, dx))
        cosA = max(-1, min(1, (d['L1'] ** 2 + D * D - d['L2'] ** 2) / (2 * d['L1'] * D)))
        th1 = base + d['bend'] * math.degrees(math.acos(cosA))          # thigh keeps the drawn bend side
        k = Vector((hip.x + math.cos(math.radians(th1)) * d['L1'], 0, hip.z + math.sin(math.radians(th1)) * d['L1']))
        th2 = math.degrees(math.atan2(ank.z - k.z, ank.x - k.x))
        th3 = math.degrees(math.atan2(toe.z - ank.z, toe.x - ank.x))
        r1 = th1 - d['a1'] - body_deg; r2 = th2 - d['a2'] - body_deg - r1; r3 = th3 - d['a3'] - body_deg - r1 - r2
        brot('Leg.' + s_, r1); brot('Shin.' + s_, r2); brot('Foot.' + s_, r3)

# ====================================================================== camera / layers
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0); cam.location = (TEA_X + 2.6, -30, 2.2); cam_d.ortho_scale = 11.8      # locked off: whole teapot + run-up in frame
world = bpy.data.worlds.new('W'); sc.world = world; world.color = lib.lin('#E2B77E')
r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y = 1920, 1080
sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'Standard'; r.film_transparent = True
CHAR = {rooster, R_ART, ball} | set(EXPR.values()) | set(T.values()) | {POLE}
cols = {n: bpy.data.collections.new(n) for n in ('SET', 'CHARS', 'FRONT')}
for c in cols.values(): sc.collection.children.link(c)
for o in list(sc.collection.objects):
    if o == cam: continue
    cols['CHARS' if o in CHAR else ('FRONT' if o in FRONT_OBJS else 'SET')].objects.link(o); sc.collection.objects.unlink(o)
layers = {}
for i, n in enumerate(('SET', 'CHARS', 'FRONT')):
    vl = sc.view_layers[0] if i == 0 else sc.view_layers.new(n); vl.name = n; layers[n] = vl
sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
rl = {n: nt.nodes.new('CompositorNodeRLayers') for n in layers}
for n, node in rl.items(): node.layer = n
a1 = nt.nodes.new('CompositorNodeAlphaOver'); a2 = nt.nodes.new('CompositorNodeAlphaOver'); outn = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl['SET'].outputs['Image'], a1.inputs[1]); nt.links.new(rl['CHARS'].outputs['Image'], a1.inputs[2])
nt.links.new(a1.outputs['Image'], a2.inputs[1]); nt.links.new(rl['FRONT'].outputs['Image'], a2.inputs[2]); nt.links.new(a2.outputs['Image'], outn.inputs['Image'])
def ev():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); return dg

# ====================================================================== curve toolkit (same as the spoon pull)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def spl(t, keys):
    ts = [k[0] for k in keys]; vs = [k[1] for k in keys]
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t); t0, t1 = ts[i], ts[i + 1]; v0, v1 = vs[i], vs[i + 1]; h = t1 - t0
    def tan(j): return 0. if j in (0, len(ts) - 1) else (vs[j + 1] - vs[j - 1]) / (ts[j + 1] - ts[j - 1])
    m0, m1 = tan(i) * h, tan(i + 1) * h; u = (t - t0) / h
    return (2 * u ** 3 - 3 * u * u + 1) * v0 + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * v1 + (u ** 3 - u * u) * m1
def spring(t, t0, amp, freq, damp):
    if t < t0: return 0.
    x = t - t0; return amp * math.exp(-damp * x) * math.cos(2 * math.pi * freq * x)
def lerp(a, b, x): return a + (b - a) * x
def rot2(v, deg, pivot):
    a = math.radians(deg); d = v - pivot
    return Vector((pivot.x + d.x * math.cos(a) - d.z * math.sin(a), v.y, pivot.z + d.x * math.sin(a) + d.z * math.cos(a)))
def brot(name, deg):
    pb = rooster.pose.bones[name]; ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
def bmove(name, dx=0., dz=0.):
    pb = rooster.pose.bones[name]; pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, dz)) / SR
def face(name):
    for k, o in EXPR.items(): o.hide_render = (k != name)
def W(v, loc, deg=0., pivot=None):
    """rig-local rest point -> world, for a rig at loc (rotated by deg around pivot)"""
    p = Vector((loc.x + v.x * SR, RY, loc.z + v.z * SR))
    return rot2(p, deg, pivot) if deg else p

# ====================================================================== timing
X0 = TEA_X + 7.6            # Dahroor starts off the right of frame
T_JAM = 2.10
HOP0, HOP_MID, HOP1 = .98, 1.26, 1.58      # Filfil's hop: take-off, inside the handle loop (hangs there a beat), landing
# the run: accelerate, full speed, dive at the end (rig origin x); x at the jam is solved below so the head lands in the loop
def run_x(t, xj):
    return spl(t, [(-.4, X0 + 1.3), (0, X0 + .35), (.45, X0 - .75), (1.2, X0 - 2.9), (1.8, X0 - 4.55), (T_JAM, xj), (T_JAM + .1, xj - .45)])   # full speed INTO the impact
STRIDE = .48                # distance travelled per step (one foot's contact)
DIVE0 = 1.86                # last push-off: from here both feet leave the table
STANCE = .42                # fraction of a foot's cycle on the ground (running)

EVENTS = {'steps': [], 'air_steps': [], 'jam': T_JAM, 'lid': [T_JAM, T_JAM + .2, T_JAM + .34], 'legs_stop': [2.98, 3.22], 'roll': [0.0, 2.2], 'hop': [.98, 1.26, 1.58], 'blinks': [3.72, 3.98], 'realise': 4.3}

def solve_jam():
    """rig x at the jam so the head sits in the handle loop (pose evaluated at the jam)"""
    pose_upper(T_JAM, 0.)
    rooster.location = (0, RY, R_Z); rooster.rotation_euler = (0, 0, 0)
    dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
    hd = re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD)
    return HOLE.x - hd.x, HOLE.z - hd.z

BODY = {'deg': 0.}
NECK_BASE = {'neck': 0., 'head': 0.}
FOLD_LOG = {}
def pin_head():
    """the neck folds (extra bend) so the head stays exactly in the loop while the body keeps moving behind it;
    the head counter-rotates so it keeps its angle in the handle"""
    def head_x(extra):
        brot('Neck', NECK_BASE['neck'] + extra); brot('Head', NECK_BASE['head'] - extra)
        dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
        return (re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD)).x
    lo, hi = -70., 70.
    s_lo = head_x(lo) - HEAD_W.x; s_hi = head_x(hi) - HEAD_W.x
    for _ in range(16):
        mid = (lo + hi) / 2; v = head_x(mid) - HEAD_W.x
        if (v > 0) == (s_lo > 0): lo, s_lo = mid, v
        else: hi = mid
    head_x((lo + hi) / 2); NECK_BASE['extra'] = (lo + hi) / 2

def pin_head_xz():
    for _ in range(3):        # fold the neck for x, then lift/lower the body for the small z error, repeat
        pin_head()
        dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
        hz = (re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD)).z
        rooster.location.z += HEAD_W.z - hz
def pose_upper(t, spd):
    """lean, neck, head, wing, tail: driven by speed + dive (overlapping timing)"""
    dive = clamp((t - 1.75) / (T_JAM - 1.75))
    lean = 9 * spd + 26 * dive * dive
    brot('Chest', lean); BODY['lean'] = lean; BODY['deg'] = lean
    NECK_BASE['neck'] = spl(t, [(0, 0.), (.4, -6.), (1.5, -8.), (1.8, -6.), (T_JAM, -16.)]); brot('Neck', NECK_BASE['neck'])
    NECK_BASE['head'] = spl(t, [(0, 0.), (.4, -4.), (1.5, -6.), (1.8, -2.), (T_JAM, -10.)]); brot('Head', NECK_BASE['head'])
    brot('Wing', spl(t, [(0, 0.), (.3, -18.), (1.9, -16.), (T_JAM, -26.), (T_JAM + .25, -6.), (3.2, -4.)]) + (math.sin(t * 19) * 9 * spd))
    brot('Tail', math.sin(t * 2.0 - .6) * 4 + 6 * spd)

# precompute distance -> gait phase table (feet are driven by distance, so contacts lock to the table)
DT = 1 / 240.
def build_table(xj):
    tab = []; ph = 0.; prev = run_x(0, xj)
    t = 0.
    while t <= DUR + DT:
        x = run_x(t, xj) if t <= T_JAM else run_x(T_JAM, xj)
        d = abs(x - prev)
        if t > T_JAM: d = air_speed(t) * DT          # legs keep running in the air (phantom speed), then stop
        ph += d / (2 * STRIDE); prev = x; tab.append((t, ph)); t += DT
    return tab
def air_speed(t):
    return max(0., spl(t, [(T_JAM, 2.6), (2.6, 2.4), (2.8, 1.7), (3.05, 1.1), (3.35, 0.)]))   # pedalling slows: full step, shorter step, stop
def phase(t):
    i = min(len(TAB) - 1, max(0, int(t / DT))); return TAB[i][1]
def time_of_phase(p):
    lo, hi = 0, len(TAB) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if TAB[m][1] < p: lo = m + 1
        else: hi = m
    return TAB[lo][0]

OFF = {'L': 0., 'R': .5}
STOP = {'R': 2.98, 'L': 3.22}         # back leg stops first, then the front one
def foot_world(s_, t, xj):
    """ankle + toe world targets. On the ground: planted (locked) during stance; swing: lift + forward arc.
    In the air (after the jam): the same cycle around the hip, amplitude dying out when that leg stops."""
    p = phase(t) + OFF[s_]; c = p - math.floor(p); n = math.floor(p)
    if t <= T_JAM:
        if c < STANCE:                               # planted: where the hip put it when contact began
            tp = time_of_phase(n - OFF[s_])
            x_contact = run_x(min(tp, T_JAM), xj)
            ank = W(ANK[s_], Vector((x_contact - STRIDE * STANCE, 0, R_Z))); toe = W(TOE[s_], Vector((x_contact - STRIDE * STANCE, 0, R_Z)))
            if t > DIVE0:      # the dive: he pushes off this foot and both legs leave the table, kicking back
                u = clamp((t - DIVE0) / (T_JAM - DIVE0)); e = u * u * (3 - 2 * u)
                kick = W(ANK[s_], Vector((run_x(t, xj) + .35, 0, R_Z + .25)))
                ank = ank.lerp(kick, e); toe = toe.lerp(kick + (toe - ank), e) + Vector((0, 0, .08 * e))
                return ank, toe, u < .02
            return ank, toe, True
        u = (c - STANCE) / (1 - STANCE)              # swing: from the last plant to the next plant
        t_lift = time_of_phase(n - OFF[s_]); t_next = time_of_phase(n + 1 - OFF[s_])
        xa = run_x(min(t_lift, T_JAM), xj) - STRIDE * STANCE; xb = run_x(min(t_next, T_JAM), xj) - STRIDE * STANCE
        e = u * u * (3 - 2 * u)
        x = lerp(xa, xb, e); lift = .34 * math.sin(math.pi * u) ** .8
        loc = Vector((x, 0, R_Z + lift))
        ank = W(ANK[s_], loc); toe = W(TOE[s_], loc) + Vector((0, 0, .1 * math.sin(math.pi * u)))   # toes trail, then reach
        return ank, toe, False
    return None, None, False

def apply(t):
    xj, zj = JAM
    spd = clamp(abs(run_x(t + .02, xj) - run_x(t - .02, xj)) / .04 / 2.6) if t < T_JAM else 0.
    # ---------------- Filfil's ball: rolls left, straight under the handle, out of frame
    # roll -> squash (wind-up) -> short hop arcing THROUGH the middle of the handle loop -> land -> roll out of frame
    bx = spl(t, [(-.3, X0 - .2), (0, X0 - 1.1), (.8, HOLE.x + 1.25), (HOP0, HOLE.x + .95), (HOP_MID - .07, HOLE.x + .1), (HOP_MID + .07, HOLE.x - .1), (HOP1, HOLE.x - 1.1), (1.9, HOLE.x - 2.6), (2.3, TEA_X - 5.5)])
    R_ = BALL_D / 2
    if t < HOP0:
        bz = R_; k = clamp((t - (HOP0 - .2)) / .2); sq = 1 - .36 * math.sin(math.pi * k * .5) ** 2    # clear squash before take-off
    elif t < HOP1:
        u = (t - HOP0) / (HOP1 - HOP0); w = 2 * u - 1; u = .5 + .5 * math.copysign(abs(w) ** 1.7, w)     # slow near the apex: hangs in the loop
        bz = R_ + (HOLE.z - R_) * 4 * u * (1 - u)                                                      # arc, apex = loop centre
        sq = 1 + .12 * math.sin(math.pi * u) if u < .25 or u > .75 else 1.0                            # stretch on the way up/down
    else:
        k = clamp((t - HOP1) / .14); bz = R_; sq = 1 - .22 * math.sin(math.pi * k)                     # land
    ball.location = (bx, -.55, bz - R_ * (1 - sq)); ball.scale = (BALL_D * (2 - sq), BALL_D * sq, 1)
    ball.rotation_euler = (math.pi / 2, (X0 - 1.1 - bx) / R_, 0)
    ball.hide_render = not (-1. <= t < 2.3)
    speed.scale = (1, 1, 1) if (.1 < t < HOP0 - .15 or HOP1 + .1 < t < 2.2) else (0, 1, 0); speed.location = (bx + .45, -1.0, .35)
    # ---------------- Dahroor
    pose_upper(t, spd)
    if t <= T_JAM:
        rooster.pose.bones['Chest'].scale = (1, 1, 1)
        lid.location.z = 0; lid.rotation_euler = (0, 0, 0)
        x = run_x(t, xj)
        p = phase(t); crouch = -.2                                                    # running on bent knees (legs are drawn straight)
        bob = -.045 * math.cos(4 * math.pi * p) * spd + crouch                  # down on each contact, up on push-off
        dive_z = zj * clamp((t - 1.75) / (T_JAM - 1.75)) ** 2
        rooster.location = (x, RY, R_Z + bob + dive_z); rooster.rotation_euler = (0, 0, 0)
        for s_ in ('L', 'R'):
            ank, toe, planted = foot_world(s_, t, xj)
            T['ank' + s_].location = ank + Vector((0, 0, bob + dive_z if not planted else 0)); T['toe' + s_].location = toe
        POLE.location = (x + 3.0, RY, R_Z + 1.0)
        face(None)
    else:
        # IMPACT: head pinned in the loop; the chest keeps going ~3 frames (neck compresses, tail whips up),
        # rebounds a little, then the body tips up behind the stuck head and the legs keep running in the air
        d = spl(t, [(T_JAM - .1, .45), (T_JAM, 0.), (T_JAM + .12, -.11), (T_JAM + .3, .05), (T_JAM + .48, -.015), (T_JAM + .7, 0.)])   # > ~.12 folds the neck past ~12 deg and tears the tail edge
        tip = spl(t, [(T_JAM, 0.), (T_JAM + .14, 2.), (T_JAM + .36, 34.), (3.1, 32.), (3.45, 28.), (5.0, 28.)]) + spring(t, T_JAM + .3, 4., 3., 6.)
        base = Vector((xj + d, RY, R_Z + zj))
        rooster.location = rot2(base, tip, HEAD_W); rooster.location.y = RY
        rooster.rotation_euler = (0, -math.radians(tip), 0)
        squash = clamp(-d / .11)                                   # 1 at full compression
        squash *= 0 if os.environ.get('NO_CHEST') else 1
        brot('Chest', BODY['lean'] + 7 * squash); BODY['deg'] = BODY['lean'] + 7 * squash + tip
        rooster.pose.bones['Chest'].scale = (1 + .1 * squash, 1 - .1 * squash, 1 + .1 * squash)   # body squashes against the stuck neck
        brot('Tail', math.sin(t * 2.0 - .6) * 4 + spring(t, T_JAM + .04, 0. if os.environ.get('NO_TAIL') else 16., 2.0, 3.5))      # tail whips up, settles (>~18 deg folds the tail mesh)
        lid.location.z = max(0., math.sin(math.pi * clamp((t - T_JAM) / .2)) * .16) + max(0., math.sin(math.pi * clamp((t - T_JAM - .24) / .1)) * .04)
        lid.rotation_euler = (0, -math.radians(spring(t, T_JAM, 6., 5., 9.)), 0)
        if not os.environ.get('NO_FOLD'): pin_head_xz()
        FOLD_LOG[round(t, 3)] = NECK_BASE.get('extra', 0.)
        for s_ in ('L', 'R'):
            amp = clamp(1 - (t - STOP[s_]) / .3) * spl(t, [(T_JAM, 1.), (2.62, 1.), (2.8, .6), (3.0, .55)])   # 2nd step shorter; each leg winds down as it stops
            p = phase(t) + OFF[s_]; c = p - math.floor(p)
            dx = -math.cos(2 * math.pi * c) * STRIDE * .55 * amp; dz = max(0., math.sin(2 * math.pi * c)) * .3 * amp
            hang = (1 - amp) * .06                         # then the legs just hang
            loc = Vector((xj + dx, 0, R_Z + zj + dz - hang - .12))
            T['ank' + s_].location = rot2(W(ANK[s_], loc), tip, HEAD_W)
            T['toe' + s_].location = rot2(W(TOE[s_], loc) + Vector((0, 0, -.06 * (1 - amp))), tip, HEAD_W)
        POLE.location = rot2(Vector((xj + 3.0, RY, R_Z + zj + 1.0)), tip, HEAD_W)
        blink = 3.72 <= t < 3.84 or 3.98 <= t < 4.08         # dead pause after the 2nd leg stops (3.45), then embarrassed blinks
        face('Dahroor_proud' if blink else ('Dahroor_surprised' if t >= 4.3 else None))   # eyes pop only at the very end
        if t >= 4.3:   # realisation: little jolt of the whole body
            rooster.location.z += spring(t, 4.3, .05, 4., 7.)
    bmove('Chest', 0, 0)
    solve_legs(BODY['deg'])

# ---------------------------------------------------------------- solve, bake, check
sc.view_layers[0].layer_collection.children['CHARS'].exclude = False            # evaluate the rig while solving
JAM = (0., 0.)
dxj, dzj = solve_jam(); JAM = (dxj, dzj)
TAB = build_table(dxj)
rooster.location = (dxj, RY, R_Z + dzj); pose_upper(T_JAM, 0.)
dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
HEAD_W = re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD)
print('JAM rig x %.3f z %.3f  head at %.3f %.3f (hole %.3f %.3f)' % (dxj, dzj, HEAD_W.x, HEAD_W.z, HOLE.x, HOLE.z))
# footstep events: each new contact before the jam, and the air-steps after it
for s_ in ('L', 'R'):
    last = None
    for f in range(NF):
        t = f / FPS; p = phase(t) + OFF[s_]; n = math.floor(p); c = p - n
        if t <= T_JAM and c < STANCE and n != last and f > 0: EVENTS['steps'].append(round(t, 3)); last = n
        if T_JAM < t < STOP[s_] and c < .1 and n != last: EVENTS['air_steps'].append(round(t, 3)); last = n
json.dump(EVENTS, open(os.path.join(HERE, 'chase_events.json'), 'w'), indent=1)

def bake():
    for f in range(NF):
        apply(f / FPS)
        for o in [rooster, ball, speed, lid] + list(T.values()) + [POLE]:
            for prop in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(prop, frame=f)
        for o in [ball] + list(EXPR.values()): o.keyframe_insert('hide_render', frame=f)
        for pb in rooster.pose.bones:
            for prop in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(prop, frame=f)
    for o in bpy.data.objects:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT' if 'hide' in fc.data_path else 'LINEAR'
bake()

if '--check' in ARGS:
    # foot lock: a planted foot (ankle + toe) must not slide while it is on the table
    worst = 0.; worst_t = 0.; plants = 0
    for s_ in ('L', 'R'):
        prev = None
        for f in range(int(T_JAM * FPS) + 1):
            t = f / FPS; _, _, planted = foot_world(s_, t, JAM[0])
            sc.frame_set(f); dg = ev(); re = rooster.evaluated_get(dg)
            a = re.matrix_world @ re.pose.bones['Shin.' + s_].tail; o_ = re.matrix_world @ re.pose.bones['Foot.' + s_].tail
            if planted and prev is not None:
                d = max(abs(a.x - prev[0].x), abs(o_.x - prev[1].x)); plants += 1
                if d > worst: worst, worst_t = d, t
            prev = (a, o_) if planted else None
    sc.frame_set(int(T_JAM * FPS) + 2); dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
    hd = re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD)
    print('CHECK planted-foot slide max %.4f at t=%.2f over %d planted frames  -> %s' % (worst, worst_t, plants, 'OK' if worst < .01 else 'FAIL'))
    print('CHECK head vs handle loop after the jam: %.3f (should be < 0.12)' % Vector((hd.x - HOLE.x, 0, hd.z - HOLE.z)).length)
    worst_h = 0.
    for f in range(int(T_JAM * FPS) + 1, NF):
        sc.frame_set(f); dg = ev(); re = rooster.evaluated_get(dg); pb = re.pose.bones['Head']
        hd = re.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ HEAD); worst_h = max(worst_h, ((hd.x - HOLE.x) ** 2 + (hd.z - HOLE.z) ** 2) ** .5)
        if f <= int(T_JAM * FPS) + 8: print('CHECK impact f%d neck fold %.1f deg chest x %.3f head x %.3f' % (f, NECK_BASE.get('extra', 0) if False else 0, (re.matrix_world @ re.pose.bones['Chest'].head).x, hd.x))
    print('CHECK head stays pinned in the loop for the rest of the shot: max drift %.3f -> %s' % (worst_h, 'OK' if worst_h < .03 else 'FAIL'))
    print('CHECK neck fold (deg) after impact:', [(k, round(v, 1)) for k, v in sorted(FOLD_LOG.items()) if k < T_JAM + .6][::2])
    print('CHECK steps', len(EVENTS['steps']), 'air steps', len(EVENTS['air_steps']))
for n_, vl in layers.items():
    for m in ('SET', 'CHARS', 'FRONT'): vl.layer_collection.children[m].exclude = (m != n_)
if '--save' in ARGS: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'chase_test.blend'))
i = 0
while i < len(ARGS):
    if ARGS[i] == '--still':
        t = float(ARGS[i + 1]); sc.frame_set(int(round(t * FPS)))
        r.resolution_percentage = int(os.environ.get('PCT', '40'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'c_%04.2f.png' % t); bpy.ops.render.render(write_still=True); i += 2; continue
    if ARGS[i] == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f'); r.image_settings.file_format = 'PNG'
        bpy.ops.render.render(animation=True)
    i += 1
