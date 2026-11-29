"""Shot: the spoon tug (5 s). blender -b --python shot_spoon.py -- [--still T ...] [--anim] [--save]
Beats
 0.00-0.55  light tug: Falfel tugs casually, the spoon does not budge
 0.55-1.05  surprise: eyes pop, small recoil, looks at the spoon
 1.05-1.45  eye-line travels down the handle to Dahrour's toe (camera follows the look)
 1.45-1.95  suspicion: squint, brows down, head pushed forward
 1.95-2.45  plants his feet (stomp, stomp), shoulder wiggle, deep breath
 2.45-3.50  full-weight heave: back arched, cheeks puffed, teeth gritted, one eye shut, trembling; paws stay on the same spot
 3.30-3.62  Dahrour, eyes on him all along, lifts his toe slowly and politely
 3.60-4.35  release: Falfel snaps back, curls, rolls away left; the spoon drops
 3.65-4.45  Dahrour's eye follows him ... beat ... 4.45-5.0 grin
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import pose, show

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 5.0; NF = int(FPS * DUR)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
lib.build_set(); P = lib.build_props(); H = lib.build_hedgehog(); R = lib.build_rooster()

cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
world = bpy.data.worlds.new('W'); sc.world = world; world.color = lib.lin('#E2B77E')
r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y = 1920, 1080
sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'Standard'

# ---------------------------------------------------------------- timing helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def P_(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
EASE = {'io': lambda x: 3 * x * x - 2 * x * x * x, 'in': lambda x: x * x * x, 'out': lambda x: 1 - (1 - x) ** 3,
        'lin': lambda x: x, 'back': lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2}
def kp(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]; t1, v1 = keys[i][0], keys[i][1]
            e = EASE[keys[i][2] if len(keys[i]) > 2 else 'io'](P_(t, t0, t1))
            if isinstance(v0, tuple): return tuple(a + (b - a) * e for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * e
    return keys[-1][1]
def lerp(a, b, x): return a + (b - a) * x
def rot2(x, z, deg):
    a = math.radians(deg); return x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)

# ---------------------------------------------------------------- layout (table top z=0)
PLATE = (0.25, .06); DATE = (0.05, .16)
BOWL = (1.12, .26); SPOON_ROT = -7.5          # handle rises up-left toward the hedgehog
GRIP_LOCAL = (-1.6, .09)                    # point on the handle the paws hold
HX = -.98                                     # hedgehog feet (on the plate rim)
HS = 1.35                                     # hedgehog scale
RX = 2.02                                     # rooster hip x
P['plate'].location = (PLATE[0], 1.0, PLATE[1])
P['date'].location = (DATE[0], .6, DATE[1])
P['glass'].location = (3.55, .9, .0)

def spoon_world(local, bowl, rot):
    x, z = rot2(local[0], local[1], rot); return bowl[0] + x, bowl[1] + z

def cam_at(x, z, s): cam.location = (x, -30, z); cam_d.ortho_scale = s

def apply(t):
    # ---------------- camera: follows the acting, pushes in on reactions
    cam_at(.05, 1.2, 5.9)        # locked-off camera: the whole action reads in one frame

    # ---------------- spoon (pinned until the toe lifts)
    rel = P_(t, 3.6, 4.0)
    bowl = (BOWL[0] - .35 * EASE['out'](rel), BOWL[1] - .06 * rel)
    srot = SPOON_ROT + 9 * EASE['out'](rel) + (math.sin(t * 60) * .25 if 2.6 < t < 3.55 else 0)   # strains, then drops flat
    P['spoon'].location = (bowl[0], .7, bowl[1]); P['spoon'].rotation_euler = (0, -math.radians(srot), 0)
    G = spoon_world(GRIP_LOCAL, bowl, srot)

    # ---------------- Falfel
    lean = kp(t, [(0, 0.), (.2, 0.), (.38, 9.), (.55, 2.), (.62, -6., 'out'), (.8, 0.), (1.45, 0.), (1.7, -10.), (1.95, -8.),
                  (2.45, -4.), (2.58, -10.), (2.85, 30., 'out'), (3.55, 32.)])
    lean += (math.sin(t * 55) * 1.6 * P_(t, 2.85, 3.4)) if t < 3.6 else 0          # trembling grows
    squash = kp(t, [(1.95, 1.), (2.05, .92), (2.15, 1.), (2.25, .93), (2.33, 1.), (2.4, 1.06), (2.5, 1.0)])
    arch = 1 if 2.7 < t < 3.6 else 0
    if t < 3.6:
        pose(H['root'], x=HX, z=.04); H['root'].scale = (HS, 1, HS)
        crouch = kp(t, [(0, 0.), (.25, 0.), (.38, -.03), (.55, 0.), (1.95, 0.), (2.05, -.06), (2.15, -.02), (2.25, -.06), (2.45, -.04),
                        (2.58, -.02), (2.85, -.08, 'out'), (3.55, -.09)])
        pose(H['body'], rot=lean, z=crouch); H['body'].scale = (1 / math.sqrt(squash), 1, squash)
        show(H['mane'], 1 - arch); show(H['maneArch'], arch); show(H['ball'], 0)
        for tag in ('B', 'F'): show(H['foot' + tag], 1)
        # stomp stomp
        H['footB'].location.z = .07 * math.sin(P_(t, 1.95, 2.08) * math.pi)
        H['footF'].location.z = .07 * math.sin(P_(t, 2.1, 2.23) * math.pi)
        head_tilt = kp(t, [(1.45, 0.), (1.7, -12.), (1.95, -10.), (2.1, 0.), (2.85, 8.)]) + (math.sin(t * 30) * 4 if 2.25 < t < 2.45 else 0)
        pose(H['head'], rot=head_tilt, x=.14 + (.03 if 1.5 < t < 1.95 else 0))
        # face replacements per beat
        if t < .55:   eyes, mouth, look = 'open', 'smile', (1, -.2)
        elif t < 1.05: eyes, mouth, look = 'wide', 'o', (kp(t, [(.6, .2), (.8, 1.)]), kp(t, [(.6, .6), (.8, -.6)]))
        elif t < 1.45: eyes, mouth, look = 'wide', 'o', (1., kp(t, [(1.05, -.6), (1.4, -.2)]))
        elif t < 1.95: eyes, mouth, look = 'squint', 'frown', (1, 0)
        elif t < 2.6:  eyes, mouth, look = 'open', 'frown', (1, -.3)
        else:          eyes, mouth, look = 'strain', 'grit', (0, 0)
        cheek = kp(t, [(2.6, 1.), (2.85, 1.55, 'back')])
        lib.hedgehog_face(H, eyes, mouth, look, cheek=cheek, spike=kp(t, [(1.6, 0.), (1.8, 1.)]) if t < 2.7 else .4,
                          sweat=1 if 3.0 < t < 3.6 else 0)
        H['sweat'].location.z = .26 - .1 * P_(t, 3.0, 3.6)
        # arms + paws locked on the handle
        shx, shz = rot2(.16, .4, lean); shz = shz * squash + crouch
        S = (HX + shx * HS, .04 + shz * HS)
        # legs: hips ride with the body, feet stay planted -> knees bend (IK)
        for tag, hip_l in (('B', (-.08, .17)), ('F', (.1, .15))):
            hx_, hz_ = rot2(hip_l[0], hip_l[1], lean); hp = (HX + hx_ * HS, .04 + (hz_ * squash + crouch) * HS)
            ft = (HX + H['foot' + tag].location.x * HS, .04 + (H['foot' + tag].location.z + .04) * HS)
            L = .13 * HS
            a1, a2, a3 = lib.ik(hp[0], hp[1], ft[0], ft[1], L, L, knee_fwd=False)
            th = math.radians(a1 - 90); kx, kz = hp[0] + math.cos(th) * L, hp[1] + math.sin(th) * L
            for seg, A, B in (('thigh', hp, (kx, kz)), ('shin', (kx, kz), ft)):
                o = H[seg + tag]; o.location = (A[0], o.location.y, A[1])
                o.rotation_euler = (0, -math.atan2(B[1] - A[1], B[0] - A[0]), 0); o.scale = (math.hypot(B[0] - A[0], B[1] - A[1]), 1, HS)
        dx, dz = G[0] - S[0], G[1] - S[1]
        H['arm'].location = (S[0], -.53, S[1]); H['arm'].rotation_euler = (0, -math.atan2(dz, dx), 0)
        H['arm'].scale = (math.hypot(dx, dz), 1, HS)
        H['paws'].location = (G[0], -.56, G[1]); H['paws'].rotation_euler = (0, -math.radians(srot), 0); H['paws'].scale = (HS, 1, HS)
        show(H['paws'], 1)
    else:
        # snaps back: curls into a ball and rolls out of frame to the left
        k = P_(t, 3.6, 4.35)
        x = lerp(HX, HX - 3.6, EASE['out'](k))
        pose(H['root'], x=x, z=math.sin(min(1, k * 1.6) * math.pi) * .3)
        show(H['body'], 0); show(H['ball'], 1); show(H['arm'], 0); show(H['paws'], 0)
        for tag in ('B', 'F'): show(H['thigh' + tag], 0); show(H['shin' + tag], 0)
        for tag in ('B', 'F'): show(H['foot' + tag], 0)
        pose(H['ball'], rot=(x - HX) / .4 * 57.3)
    if t < 3.6: show(H['body'], 1); show(H['arm'], 1)

    # ---------------- Dahrour: never budges, watches him the whole time
    toe = kp(t, [(3.3, 0.), (3.62, 38., 'io'), (4.2, 38.), (4.5, 0.)])
    gl = kp(t, [(3.05, 0.), (3.2, 1.), (3.32, 1.), (3.45, 0.)])                       # glance down at his own toe
    if t < 3.62:   look = (lerp(-1., -.2, gl), lerp(-.8, -1., gl))
    else:          look = (kp(t, [(3.62, -1.), (4.35, -1.)]), kp(t, [(3.62, -.8), (4.35, -.5)]))
    follow = P_(t, 3.62, 4.35)
    nk = kp(t, [(0, 22.), (1.0, 24.), (2.8, 30.), (3.5, 31.), (4.35, 36.), (4.6, 20.)])
    hd = kp(t, [(0, 18.), (2.8, 24.), (3.5, 22.), (4.35, 30.), (4.6, 4.)])
    grin = t > 4.5
    breath = math.sin(t * 2.2) * .012
    rooster_feet = ((.16, 0), (BOWL[0] - RX + .05, .28))
    lib.rooster_pose(R, RX, rooster_feet, hipz=.93 + breath, lean=4, neck=nk + 4 * follow, head=hd, look=look,
                     eye='grin' if grin else 'smug', beak='open' if grin else 'closed', toe=toe,
                     tail=math.sin(t * 2.0) * 3, wing=math.sin(t * 2.2) * 1.5)

def animated():
    objs = [cam, P['spoon'], P['date']] + list(R.values()) + list(H.values())
    return list(dict.fromkeys(objs))

def bake():
    objs = animated(); last = {}
    for f in range(NF):
        apply(f / FPS)
        for o in objs:
            for prop in ('location', 'rotation_euler', 'scale'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if f == 0 or last.get(k) != v: o.keyframe_insert(prop, frame=f); last[k] = v
        v = round(cam_d.ortho_scale, 5)
        if f == 0 or last.get('os') != v: cam_d.keyframe_insert('ortho_scale', frame=f); last['os'] = v
    for o in objs + [cam_d]:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

bake()
if '--save' in ARGS: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'shot_spoon.blend'))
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
