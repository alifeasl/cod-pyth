"""«آخر تمرة» — full 45 s film with Ali's painted puppets, Blender 4.0.
blender -b --python film.py -- [--still T ...] [--anim] [--save]        env: OUT, PCT, START, END
Layers (Blender 4.0 draws Grease Pencil over meshes regardless of depth, so we composite):
  SET   painted kitchen + props behind the characters (Grease Pencil)
  CHARS Dahroor, Filfil, their expression overlays, Filfil's ball (meshes, alpha-hashed)
  FRONT props that pass in front of the characters: the upturned istikan, the date, the teapot handle, the table lip
Story beats follow the agreed script (see README in this folder).
"""
import bpy, math, os, sys, json, random
from mathutils import Vector, Quaternion, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'v2'))
import lib
from lib import gobj, empty, stroke, cr, ell, tube, boil, INK

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 45.0; NF = int(FPS * DUR)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
random.seed(3)

# ====================================================================== SET (back layer)
lib.build_set()
P = lib.build_props()
# solid wall-colour fill far behind everything: when the camera tilts down, depth layers slide against each other and could expose gaps
_bf = gobj('backfill', None, d=16.0); stroke(_bf, [(-40, -30), (40, -30), (40, 30), (-40, 30)], line=None, fill='#D9A86C', w=0)
TABLE_L = 0.0                                   # visible left end of the table
end = gobj('table_end', None, d=1.9)            # paints over the long table: wall + floor beyond its left end, leg, end grain
stroke(end, [(-14, .35), (TABLE_L, .35), (TABLE_L, -3.2), (-14, -3.2)], line=None, fill='#C9955C', w=0)
stroke(end, [(-14, -3.2), (TABLE_L + 1, -3.2), (TABLE_L + 1, -7), (-14, -7)], line=None, fill='#8E5E3A', w=0)
for i in range(12):
    z = .3 - random.random() * 3.4; xa = -14 + random.random() * 12
    stroke(end, [(xa + k * .3, z + math.sin(k) * .02) for k in range(9)], line='#B07E4C', w=60, closed=False, la=.25)
stroke(end, [(TABLE_L, .35), (TABLE_L + .25, .35), (TABLE_L + .25, -1.6), (TABLE_L, -1.6)], line=INK, fill='#7E3618', w=22)
stroke(end, [(TABLE_L + .35, -1.6), (TABLE_L + .75, -1.6), (TABLE_L + .68, -3.25), (TABLE_L + .42, -3.25)], line=INK, fill='#6E2E12', w=22)
# teapot body (handle is in FRONT)
TEA_X = 10.2
teapot = gobj('teapot', None, x=TEA_X, d=1.2)
for o_, s_ in ((teapot, 1.0),):
    stroke(o_, cr([(-1.25, .05), (-1.45, .85), (-1.15, 1.6), (-.45, 1.95), (.45, 1.95), (1.15, 1.6), (1.45, .85), (1.25, .05)], 6), line=INK, fill='#D6D2C6', w=30)
    stroke(o_, cr([(-.55, 1.95), (-.45, 2.2), (0, 2.3), (.45, 2.2), (.55, 1.95)], 5, False), line=INK, fill='#BDB8AA', w=26)
    stroke(o_, ell(0, 2.42, .15, .12, 14), line=INK, fill='#9A958A', w=22)
    stroke(o_, cr([(1.35, 1.0), (1.95, 1.35), (2.3, 1.95), (2.15, 2.05), (1.85, 1.55), (1.3, 1.35)], 5), line=INK, fill='#C9C4B6', w=26)   # spout (right)
    stroke(o_, cr([(-.8, 1.45), (-.55, 1.7), (-.25, 1.78)], 4, False), line='#FFFFFF', w=60, closed=False, la=.8)
    stroke(o_, ell(0, .9, .55, .32, 30), line=None, fill='#5E9AC0', w=0, fa=.6)
boil(teapot, .03)
sugar = gobj('sugar', None, x=14.2, d=1.2)
stroke(sugar, cr([(-.6, 0), (-.68, 1.0), (-.48, 1.4), (.48, 1.4), (.68, 1.0), (.6, 0)], 5), line=INK, fill='#E7D3B5', w=28)
stroke(sugar, [(-.56, 1.4), (.56, 1.4), (.5, 1.62), (-.5, 1.62)], line=INK, fill='#B5643A', w=24)
stroke(sugar, ell(0, .75, .28, .2, 16), line=None, fill='#5E9AC0', w=0)
# second istikan instance that stands behind Filfil at the table end (shows the date's reflection)
def make_glass(name, d, scale):
    g = gobj(name, None, d=d)
    stroke(g, cr([(-.32, .02), (-.22, .4), (-.27, .8), (-.36, 1.18), (.36, 1.18), (.27, .8), (.22, .4), (.32, .02)], 5), line='#7A5A36', fill='#F2E8CC', w=14, fa=.3)
    stroke(g, ell(0, 1.18, .36, .06, 30), line='#C99A33', w=18)
    stroke(g, cr([(-.22, 1.0), (-.17, .66), (-.13, .44)], 4, False), line='#FFFFFF', w=26, closed=False, la=.85)
    stroke(g, ell(0, .03, .32, .07, 26), line='#7A5A36', w=12)
    g.scale = (scale, 1, scale); boil(g, .03); return g
P['glass'].scale = (0, 1, 0)                     # lib's glass unused
glass_back = make_glass('glass_back', .9, 1.35)
refl = gobj('reflection', glass_back, 0, .5, -.02)
stroke(refl, ell(0, 0, .1, .07, 16), line='#5A2416', fill='#7A2E1C', w=10, la=.6, fa=.75)
stroke(refl, [(-.05, .025), (.04, .04)], line='#F0B890', w=12, closed=False, la=.8)
refl.scale = (0, 1, 0)
feather = gobj('feather', None, d=.4)
stroke(feather, cr([(0, 0), (.28, .08), (.7, .07), (.95, 0), (.7, -.08), (.28, -.09)], 5), line=INK, fill='#1E7458', w=18)
stroke(feather, [(-.18, 0), (.92, 0)], line='#12523E', w=14, closed=False)
dust = gobj('dust', None, d=.3); stroke(dust, ell(0, 0, .03, .03, 8), line=None, fill='#BBA58A', w=0)

# ====================================================================== FRONT layer
glass_front = make_glass('glass_front', -1.2, 1.35)
date = P['date']; date.location.y = -1.3
handle = gobj('teaHandle', None, x=TEA_X, d=-1.1)          # big arch handle on the LEFT, open underneath
hp = [(-1.2, 1.6), (-2.05, 1.7), (-2.45, 1.35), (-2.2, .95), (-1.38, .98)]
stroke(handle, cr(hp, 6, False), line=INK, w=110, closed=False, taper=False)
stroke(handle, cr(hp, 6, False), line='#B7B2A4', w=72, closed=False, taper=False)
lip = gobj('table_lip', None, d=-1.0)                     # table front used to hide Filfil while he peeks / climbs
stroke(lip, [(-1, .02), (8, .02), (8, -3.3), (-1, -3.3)], line=None, fill='#9A4A22', w=0)
stroke(lip, [(-1, .02), (8, .02), (8, -.05), (-1, -.05)], line=None, fill='#6E2E12', w=0)
for i in range(10):
    z = -.1 - random.random() * 1.5; xa = -1 + random.random() * 8
    stroke(lip, [(xa + k * .3, z + math.sin(k) * .02) for k in range(9)], line=random.choice(['#B25C2C', '#7E3618']), w=40, closed=False, la=.35)
stroke(lip, [(-1, -3.3), (TABLE_L, -3.3), (TABLE_L, .02), (-1, .02)], line=None, fill='#C9955C', w=0)
stroke(lip, [(TABLE_L, .35), (TABLE_L + .25, .35), (TABLE_L + .25, -1.6), (TABLE_L, -1.6)], line=INK, fill='#7E3618', w=22)      # table end + leg on the lip
stroke(lip, [(TABLE_L + .35, -1.6), (TABLE_L + .75, -1.6), (TABLE_L + .68, -3.25), (TABLE_L + .42, -3.25)], line=INK, fill='#6E2E12', w=22)
ring = gobj('ring', None, d=-1.3)
for k in range(3):
    for a0, a1 in ((-55, 55), (125, 235)):
        stroke(ring, ell(0, 0, .3 + k * .14, .3 + k * .14, 30, math.radians(a0), math.radians(a1)), line='#FFF6D8', w=28, closed=False, la=.9)
ring.scale = (0, 1, 0)
speed = gobj('speed', None, d=-1.0)
for k in range(3): stroke(speed, [(-.1 - k * .05, -.18 + k * .18), (-.7 - k * .1, -.18 + k * .18)], line='#8E6A48', w=18, closed=False, la=.7)
speed.scale = (0, 1, 0)
FRONT_OBJS = {glass_front, date, handle, lip, ring, speed}

# ====================================================================== puppets (appended unchanged from Last_Date.blend)
SRC = os.path.join(HERE, 'Last_Date.blend')
want = ['Dahroor - Pose', 'Dahroor - Artwork', 'Filfil - Pose', 'Filfil - Artwork']
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in want]
for o in dst.objects: sc.collection.objects.link(o)
rooster = bpy.data.objects['Dahroor - Pose']; hedge = bpy.data.objects['Filfil - Pose']
R_ART = bpy.data.objects['Dahroor - Artwork']; H_ART = bpy.data.objects['Filfil - Artwork']

def tex_mat(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial'); L = nt.links.new
    L(tex.outputs['Color'], em.inputs['Color']); L(tex.outputs['Alpha'], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED'; m.shadow_method = 'NONE'; return m
# Blender 4.0: alpha-hashed + edge-cleaned copies of the same artwork (white paper fringe removed)
R_ART.data.materials[0] = tex_mat('Dahroor paint', os.path.join(HERE, 'assets_clean', 'Dahroor.png'))
H_ART.data.materials[0] = tex_mat('Filfil paint', os.path.join(HERE, 'assets_clean', 'Filfil.png'))
for rig in (rooster, hedge):
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'

def overlay(art, rig, name):
    """expression overlay: copy of the deform grid with the patch texture, bends with the same bones"""
    o = art.copy(); o.data = art.data.copy(); o.name = art.name + ' ' + name; sc.collection.objects.link(o)
    o.data.materials[0] = tex_mat(name, os.path.join(HERE, 'assets_expr', name + '.png'))
    o.location = art.location + Vector((0, -.03, 0)); o.hide_render = True
    return o
EXPR = {}
for n in ('Dahroor_proud', 'Dahroor_surprised', 'Dahroor_surprised_up'): EXPR[n] = overlay(R_ART, rooster, n)
for n in ('Filfil_sneak', 'Filfil_sneak_back', 'Filfil_smile', 'Filfil_proud', 'Filfil_look_up', 'Filfil_surprised'): EXPR[n] = overlay(H_ART, hedge, n)
# ball
bpy.ops.mesh.primitive_plane_add(size=1); ball = bpy.context.object; ball.name = 'Filfil ball'
ball.rotation_euler = (math.pi / 2, 0, 0); ball.data.materials.append(tex_mat('ball', os.path.join(HERE, 'assets_expr', 'Filfil_ball.png')))
BALL_D = .95; ball.scale = (BALL_D, BALL_D, 1); ball.hide_render = True
# the date as a textured plane (so it sits BETWEEN Filfil's chest and his fingers) + a fingers-only copy of his fist that draws over it
bpy.ops.mesh.primitive_plane_add(size=1); date_m = bpy.context.object; date_m.name = 'date mesh'
date_m.rotation_euler = (math.pi / 2, 0, 0); date_m.data.materials.append(tex_mat('date mesh', os.path.join(HERE, 'assets_expr', 'date.png')))
DATE_M_S = .8; date_m.scale = (.52 * DATE_M_S, .34 * DATE_M_S, 1); date_m.hide_render = True
paw_cover = overlay(H_ART, hedge, 'Filfil_pawcover'); paw_cover.location = H_ART.location + Vector((0, -.2, 0))

def sheet(box, s):
    left, top, right, bottom = box
    return lambda x, y: Vector(((x - left) * s, 0, (bottom - y) * s))
r_pt = sheet((272, 0, 760, 427), .013); h_pt = sheet((0, 100, 274, 427), .011)
SR, SH = .5, .42
R_Z = -(427 - 398) * .013 * SR; H_Z = -(427 - 404) * .011 * SH
rooster.scale = (SR, SR, SR); hedge.scale = (SH, SH, SH)
rooster.location.y = .2; hedge.location.y = -.5

# ====================================================================== layout
PX = 3.6                                   # plate centre
RX_GUARD = PX + .315                       # Dahroor's guard spot (front toes over the spoon bowl, approved shot)
rooster.location = (RX_GUARD, .2, R_Z); hedge.location = (1.0, -.5, H_Z)
bpy.context.view_layer.update()
def W(rig, v): return rig.matrix_world @ v
toe = W(rooster, r_pt(382, 394))
BOWL = Vector((toe.x + .22, 0, .17))
fist = W(hedge, h_pt(254, 281))
HANDLE_LEN = 1.74
dz = fist.z - .13 - BOWL.z; dxn = math.sqrt(HANDLE_LEN ** 2 - dz * dz)
HX_SPOON = 1.0 + (BOWL.x - dxn) - fist.x + .16           # Filfil's spot for the tug (approved)
SPOON_ROT = math.degrees(math.atan2(dz, -dxn)) - 180
P['plate'].location = (PX, 1.0, .05); P['spoon'].location.y = .7
PLATE_RIM_L = Vector((PX - 1.25, 0, .21))                 # see-saw pivot
GLASS_BACK_X = .62; glass_back.location = (GLASS_BACK_X, .95, 0)
APEX_Z = 6.2                                               # top of the date's flight
HUG = tuple(float(v) for v in os.environ.get('HUG', '-30,100').split(','))   # far arm/paw angles that hold the date on his chest
OPEN_TILT = float(os.environ.get('OPEN_TILT', '8')); OPEN_Z = float(os.environ.get('OPEN_Z', '1.0')); LIP_DROP = float(os.environ.get('LIP_DROP', '0.35'))
WAVE_A = float(os.environ.get('WAVE_A', '50'))             # far arm raised to wave at Dahroor
BRAKE_X = .78                                              # Filfil brakes here (rig origin; body centre ≈ 1.15), by the istikan
# rest offsets (relative to each rig origin) for IK targets
hedge.location = (0, -.5, H_Z); rooster.location = (0, .2, R_Z); bpy.context.view_layer.update()
H_OFF = {'heel_L': W(hedge, h_pt(116, 400)), 'heel_R': W(hedge, h_pt(187, 394)), 'fist': W(hedge, h_pt(254, 281)),
         'spike': W(hedge, h_pt(160, 112)), 'chest': W(hedge, h_pt(215, 290))}
R_OFF = {'f_front': W(rooster, r_pt(429, 385)), 'f_back': W(rooster, r_pt(585, 392)), 'beak': W(rooster, r_pt(285, 160)),
         'toe': W(rooster, r_pt(382, 394))}
for k in list(H_OFF): H_OFF[k] = H_OFF[k] - hedge.location
for k in list(R_OFF): R_OFF[k] = R_OFF[k] - rooster.location
CXH = h_pt(150, 300).x * SH            # Filfil body centre from his rig origin
CXR = r_pt(520, 300).x * SR            # Dahroor body centre
H_LOC = {'chest': h_pt(182, 286), 'nfist': h_pt(210, 292), 'fist': h_pt(254, 281), 'spike': h_pt(160, 112), 'mouth': h_pt(206, 236)}   # drawing points in rig-local space
R_LOC = {'beak': r_pt(286, 160), 'head': r_pt(330, 150)}
def mir(v, face, cx):
    v = v.copy()
    if face < 0: v.x = 2 * cx - v.x
    return v

# ====================================================================== IK
def target(name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.empty_display_size = .05; return e
def ikc(rig, bone, tgt):
    c = rig.pose.bones[bone].constraints.new('IK'); c.target = tgt; c.chain_count = 2; c.use_stretch = False; return c
T = {k: target('T_' + k) for k in ('paw_far', 'paw_near', 'heel_L', 'heel_R', 'r_front', 'r_back')}
C = {'paw_far': ikc(hedge, 'Paw.Far', T['paw_far']), 'paw_near': ikc(hedge, 'Paw.Near', T['paw_near']),
     'heel_L': ikc(hedge, 'Shin.L', T['heel_L']), 'heel_R': ikc(hedge, 'Shin.R', T['heel_R']),
     'r_front': ikc(rooster, 'Shin.L', T['r_front']), 'r_back': ikc(rooster, 'Shin.R', T['r_back'])}

# ====================================================================== camera + layers + compositor
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
world = bpy.data.worlds.new('W'); sc.world = world; world.color = lib.lin('#E2B77E')
r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y = 1920, 1080
sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'Standard'; r.film_transparent = True
CHAR_OBJS = {rooster, hedge, R_ART, H_ART, ball, date_m, paw_cover} | set(EXPR.values()) | set(T.values())
cols = {n: bpy.data.collections.new(n) for n in ('SET', 'CHARS', 'FRONT')}
for c in cols.values(): sc.collection.children.link(c)
for o in list(sc.collection.objects):
    if o == cam: continue
    tgt = 'CHARS' if o in CHAR_OBJS else ('FRONT' if (o in FRONT_OBJS or (o.parent in FRONT_OBJS)) else 'SET')
    cols[tgt].objects.link(o); sc.collection.objects.unlink(o)
layers = {}
for i, n in enumerate(('SET', 'CHARS', 'FRONT')):
    vl = sc.view_layers[0] if i == 0 else sc.view_layers.new(n); vl.name = n
    layers[n] = vl
sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
rl = {n: nt.nodes.new('CompositorNodeRLayers') for n in layers}
for n, node in rl.items(): node.layer = n
a1 = nt.nodes.new('CompositorNodeAlphaOver'); a2 = nt.nodes.new('CompositorNodeAlphaOver'); outn = nt.nodes.new('CompositorNodeComposite')
nt.links.new(rl['SET'].outputs['Image'], a1.inputs[1]); nt.links.new(rl['CHARS'].outputs['Image'], a1.inputs[2])
nt.links.new(a1.outputs['Image'], a2.inputs[1]); nt.links.new(rl['FRONT'].outputs['Image'], a2.inputs[2])
nt.links.new(a2.outputs['Image'], outn.inputs['Image'])

# ====================================================================== animation helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def PP(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
EASE = {'io': lambda x: 3 * x * x - 2 * x * x * x, 'in': lambda x: x * x * x, 'out': lambda x: 1 - (1 - x) ** 3, 'lin': lambda x: x,
        'back': lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2}
def kp(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]; t1, v1 = keys[i][0], keys[i][1]
            e = EASE[keys[i][2] if len(keys[i]) > 2 else 'io'](PP(t, t0, t1))
            if isinstance(v0, tuple): return tuple(a + (b - a) * e for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * e
    return keys[-1][1]
def lerp(a, b, x): return a + (b - a) * x
def V(x, z, y=0.): return Vector((x, y, z))
def rot2(v, deg, pivot):
    a = math.radians(deg); d = v - pivot
    return Vector((pivot.x + d.x * math.cos(a) - d.z * math.sin(a), v.y, pivot.z + d.x * math.sin(a) + d.z * math.cos(a)))
def brot(rig, name, deg):
    pb = rig.pose.bones[name]; ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
def bmove(rig, name, dx=0., dz=0.):
    pb = rig.pose.bones[name]; pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, dz)) / abs(rig.scale.z)
def rbone_point(bone, key):
    bpy.context.view_layer.update(); pb = rooster.pose.bones[bone]
    return rooster.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ R_LOC[key])
def bone_point(rig, bone, key):
    """where a point of the drawing is now, carried by one bone (works mirrored too)"""
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    return rig.matrix_world @ (pb.matrix @ pb.bone.matrix_local.inverted() @ H_LOC[key])
def spoon_at(bowl, rot, dist):
    a = math.radians(rot + 180); return Vector((bowl.x + math.cos(a) * dist, 0, bowl.z + math.sin(a) * dist))
def set_spoon(bowl, rot):
    P['spoon'].location = (bowl.x, .7, bowl.z); P['spoon'].rotation_euler = (0, -math.radians(rot), 0)
def cam_at(x, z, s, tilt=0.):
    """locked-off orthographic camera; tilt (deg) looks DOWN onto the table: depth layers shift against each other (parallax),
    so the table top, the whole plate and the feet read as a surface. (x, z) = the point at depth y=.5 that stays centred."""
    cam.rotation_euler = (math.pi / 2 - math.radians(tilt), 0, 0)
    cam.location = (x, -30, z + math.tan(math.radians(tilt)) * 30.5); cam_d.ortho_scale = s
def show_expr(prefix, name):
    for k, o in EXPR.items():
        if k.startswith(prefix): o.hide_render = (k != name)

EVENTS = {'creak': [], 'steps': [], 'rolls': [], 'hits': {}}
DEFER = {}; CUR = {'f': 0}
def later(fn): DEFER.setdefault(CUR['f'], []).append(fn)       # runs in pass 2, after the frame's pose is evaluated
def date_mesh_from(bone, key, dz=0., rot=0., s=1., blend=1.):
    def fn():
        p = bone_point(hedge, bone, key); date_m.hide_render = False
        if blend < 1.: p = bone_point(hedge, 'Paw.Far', 'fist').lerp(p, blend)
        date_m.location = (p.x, -.58, p.z + dz); date_m.rotation_euler = (math.pi / 2, -math.radians(rot), 0)
        date_m.scale = (.52 * DATE_M_S * s, .34 * DATE_M_S * s, 1)
    later(fn)
def date_mesh_up(k, blend=1.):
    """date on the chest (k=0) travelling to just under his mouth (k=1); the paw rides with it"""
    def fn():
        c = bone_point(hedge, 'Body', 'chest'); m = bone_point(hedge, 'Head', 'mouth') + Vector((0, 0, -.12))
        p = c.lerp(m, k)
        if blend < 1.: p = bone_point(hedge, 'Paw.Far', 'fist').lerp(p, blend)
        date_m.hide_render = False; date_m.location = (p.x, -.58, p.z); date_m.rotation_euler = (math.pi / 2, -math.radians(8 - 8 * k), 0)
        date_m.scale = (.52 * DATE_M_S, .34 * DATE_M_S, 1)
    later(fn)
def date_from(bone, key, dz=0., scale=None, rot=None):
    def fn():
        p = bone_point(hedge, bone, key); date.location = (p.x, -1.3, p.z + dz)
        if scale is not None: date.scale = scale
        if rot is not None: date.rotation_euler = (0, -math.radians(rot), 0)
    later(fn)

# ---------------------------------------------------------------------- character appliers
def filfil(t, x, z=0., face=1, lean=0., drop=0., back=0., head=0., spines=0., expr=None, curl=0., roll=0.,
           heels=None, paws=None, arm=None, arm_near=None, tilt=0., hide=False, idle=0.):
    """paws: (far, near) world targets or None (arms free). heels: (L, R) world targets or None (planted under him)."""
    if curl > .5 or hide:
        H_ART.hide_render = True; show_expr('Filfil_', None)
        ball.hide_render = hide or curl <= .5
        ball.location = (x + CXH, -.55, BALL_D / 2 + z); ball.rotation_euler = (math.pi / 2, -math.radians(roll), 0)
        hedge.location = (x - 50, -.5, H_Z)     # parked far away
        return
    ball.hide_render = True; H_ART.hide_render = False
    if idle:
        l_, n_, h_, t_, c_ = life(t + 1.3, idle); drop += c_ * .5; head += h_ * .8; lean += l_ * .5
    show_expr('Filfil_', ('Filfil_' + expr) if expr else None)
    hedge.scale = (SH * face, SH, SH)
    base = V(x + (2 * CXH if face < 0 else 0), H_Z + z, -.5)
    if tilt:
        piv = V(x + CXH, 0); hedge.location = rot2(base, tilt * face, piv); hedge.location.y = -.5
        hedge.rotation_euler = (0, -math.radians(tilt * face), 0)
    else:
        hedge.location = base; hedge.rotation_euler = (0, 0, 0)
    brot(hedge, 'Body', lean); bmove(hedge, 'Body', back * face, drop); brot(hedge, 'Head', head); brot(hedge, 'Spines', spines)
    def off(k): return mir(H_OFF[k], face, CXH)
    if heels is None: heels = (V(x, H_Z + z, -.5) + off('heel_L'), V(x, H_Z + z, -.5) + off('heel_R'))
    T['heel_L'].location, T['heel_R'].location = heels
    if paws is None:
        C['paw_far'].influence = 0; C['paw_near'].influence = 0
        for b in ('Arm.Far', 'Paw.Far', 'Arm.Near', 'Paw.Near'): brot(hedge, b, 0)
        if arm:   # free arm gesture: (arm_far_deg, paw_far_deg)
            brot(hedge, 'Arm.Far', arm[0]); brot(hedge, 'Paw.Far', arm[1])
        if arm_near:
            brot(hedge, 'Arm.Near', arm_near[0]); brot(hedge, 'Paw.Near', arm_near[1])
    else:
        C['paw_far'].influence = 1; C['paw_near'].influence = 1
        T['paw_far'].location, T['paw_near'].location = paws

def life(t, k=1.):
    """idle life: breathing + slow weight sway; neck/head/tail follow later (overlapping action). Returns lean, neck, head, tail, chest offsets"""
    sw = lambda tt: math.sin(tt * 2 * math.pi / 4.6); br = math.sin(t * 2 * math.pi / 2.4)
    return (-3.0 * sw(t) * k, -2.5 * sw(t - .18) * k, (3.5 * sw(t - .40) + 1.5 * br) * k, 6 * sw(t - .55) * k + 2 * math.sin(t * 2 * math.pi / 1.7) * k, .035 * br * k)
def dahroor(t, x, face=1, lean=0., neck=0., head=0., expr=None, feet=None, chest=0., tail=None, wing=0., foot_rot=0., pivot=None, rot=0., z=0., idle=0.):
    """face=1: looks left (as drawn); -1 mirrored to look right. feet=(front, back) world targets or None (stand)."""
    if idle:
        l_, n_, h_, t_, c_ = life(t, idle); lean += l_; neck += n_; head += h_; chest += c_
        if tail is None: tail = t_
    rooster.scale = (SR * face, SR, SR)
    base = V(x + (2 * CXR if face < 0 else 0), R_Z + z, .2)
    if rot:
        pv = pivot if pivot is not None else base
        rooster.location = rot2(base, rot, pv); rooster.location.y = .2; rooster.rotation_euler = (0, -math.radians(rot), 0)
    else:
        rooster.location = base; rooster.rotation_euler = (0, 0, 0)
    brot(rooster, 'Chest', lean); bmove(rooster, 'Chest', 0, chest); brot(rooster, 'Neck', neck); brot(rooster, 'Head', head)
    brot(rooster, 'Tail', (math.sin(t * 2.0) * 3) if tail is None else tail); brot(rooster, 'Wing', wing); brot(rooster, 'Foot.L', foot_rot)
    show_expr('Dahroor_', ('Dahroor_' + expr) if expr else None)
    def off(k): return mir(R_OFF[k], face, CXR)
    dflt = (V(x, R_Z) + off('f_front'), V(x, R_Z) + off('f_back'))
    if feet is None: feet = dflt
    T['r_front'].location = feet[0] if feet[0] is not None else dflt[0]
    T['r_back'].location = feet[1] if feet[1] is not None else dflt[1]

def run_feet(t, x, face, stride=.45, lift=.35, speed=3.4, t0=0., amp=1., air=None):
    ph = (t - t0) * speed * 2 * math.pi
    out = []
    for k, key in ((0, 'f_front'), (math.pi, 'f_back')):
        v = mir(R_OFF[key], face, CXR)
        p = V(x, R_Z) + v + V(-face * math.sin(ph + k) * stride * amp, max(0, math.cos(ph + k)) * lift * amp)
        out.append(p)
    return tuple(out)

# ====================================================================== THE FILM
def apply(t):
    ring.scale = (0, 1, 0); speed.scale = (0, 1, 0); refl.scale = (0, 1, 0); dust.scale = (0, 1, 0); feather.scale = (0, 1, 0)
    glass_front.scale = (0, 1, 0); lip.scale = (0, 1, 0); handle.scale = (1, 1, 1)
    date.scale = (1, 1, 1); date.rotation_euler = (0, 0, 0); date_m.hide_render = True; paw_cover.hide_render = True
    lip.location.z = 0.
    sway = math.sin(t * 2.0) * 3
    # ================================================= 1. 0-6  THE LAST DATE
    if t < 6.0:
        # 0-2.0 WIDE: table top, its edge and part of a leg, plate + istikan, Dahroor guarding the date
        # 2.0-3.7 CUT to the close-up: a feather flicks the dust off the date; 3.7 CUT back to the medium shot
        if t < 2.0:       # WIDE, raised and tilted down: table top + whole plate + Dahroor's feet, front edge low in the frame
            cam_at(2.9, OPEN_Z, 9.4, tilt=OPEN_TILT); lip.location.z = -LIP_DROP
        elif t < 3.7: cam_at(PX, .28, 1.7)
        else: cam_at(PX + .7, 1.35, 7.4)
        date.location = (PX, -1.3, .17)
        if 2.15 < t < 3.7:
            feather.scale = (1, 1, 1)
            fx = kp(t, [(2.15, PX + 1.3), (2.55, PX + .25), (2.8, PX + .4), (3.0, PX + .2), (3.2, PX + .4), (3.7, PX + 1.6, 'in')])
            feather.location = (fx, .4, .42 + math.sin(t * 14) * .03); feather.rotation_euler = (0, -math.radians(-12 + math.sin(t * 14) * 14), 0)
        if 2.9 < t < 3.7:
            kk = PP(t, 2.9, 3.7); dust.scale = (1, 1, 1); dust.location = (PX - .1 - kk * .5, .3, .45 + kk * .35)
        set_spoon(V(PX - .9, .05), 4)                      # spoon lying on the table in front of the plate
        # Dahroor guards with pride (chin up, eyes closed), opens one eye now and then to check
        proud = t < 4.2
        # alive idle: breathing (chest), slow weight sway (lean), neck/head/tail follow it LATER (overlapping action), small chin settle
        sw = lambda tt: math.sin(tt * 2 * math.pi / 4.6)
        breath = math.sin(t * 2 * math.pi / 2.4)
        dahroor(t, RX_GUARD, lean=-3.0 * sw(t - .0) - 1.5, neck=(-4 if proud else 2) - 2.5 * sw(t - .18), head=(-8 if proud else 4) + 3.5 * sw(t - .40) + 1.5 * breath,
                tail=6 * sw(t - .55) + 2 * math.sin(t * 2 * math.pi / 1.7), expr='proud' if proud else None, chest=.035 * breath)
        # Filfil peeks over the table lip, sees the date ... then spots the spoon
        lip.scale = (1, 1, 1)
        rise = kp(t, [(0, -2.6), (3.9, -2.6), (4.35, -.8, 'out'), (4.6, -.95)])                 # peeks over the edge, sees the date (4.6)
        filfil(t, 1.55, z=rise, expr='sneak', head=kp(t, [(4.5, 0.), (5.05, 0.), (5.4, -14.)]))   # ... then spots the spoon (5.3)
        if t > 5.05: show_expr('Filfil_', 'Filfil_sneak_back' if t < 5.25 else 'Filfil_sneak')
        return
    # ================================================= 2. 6-13  THE SPOON (approved shot, strengthened pull)
    if t < 13.0:
        cam_at(PX + .45, 1.3, 8.2)                          # locked off, wide enough to keep his face on the fall
        date.location = (PX, -1.3, .17)
        lip.scale = (1, 1, 1) if t < 6.7 else (0, 1, 0)
        # Filfil climbs up (6.0-6.6), takes the spoon and hooks it behind the date (6.6-7.4)
        hook = kp(t, [(6.6, 0.), (7.4, 1.)])
        lying = (V(PX - .9, .05), 4.)
        bowl = V(lerp(lying[0].x, BOWL.x, hook), lerp(lying[0].z, BOWL.z, hook)); srot = lerp(lying[1], SPOON_ROT, hook)
        # Dahroor puts his toe on the bowl at 7.5
        pin = kp(t, [(7.3, 0.), (7.6, 1.)])
        # ---- Filfil beats
        lean = kp(t, [(7.4, 0.), (7.8, 6.), (8.0, 1.), (8.1, -8.), (8.4, -3.), (9.0, -4.), (9.2, -12.), (9.4, -9.), (9.6, -2.),
                      (9.75, 10.), (10.1, 20., 'out'), (10.85, 23.)])
        drop = kp(t, [(7.4, 0.), (7.8, -.03), (8.0, 0.), (9.4, 0.), (9.55, -.06), (9.7, -.04), (9.75, -.07), (10.1, -.12, 'out'), (10.85, -.13)])
        back = kp(t, [(9.6, 0.), (9.75, .02), (10.1, -.09, 'out'), (10.85, -.1)])
        spines = kp(t, [(9.75, 0.), (10.1, 10., 'out'), (10.85, 11.)])
        head = kp(t, [(7.4, 0.), (8.0, 0.), (8.1, 14., 'out'), (8.3, 4.), (8.6, -14.), (9.0, -12.), (9.2, -18.), (9.4, -14.), (10.1, -16.), (10.85, -18.)])
        tremble = math.sin(t * 55) * 1.6 * PP(t, 10.1, 10.7) if t < 10.85 else 0
        expr = 'sneak' if t < 8.0 else ('surprised' if t < 8.6 else ('sneak' if t < 9.0 else (None if t >= 9.4 else 'sneak')))
        if 9.0 <= t < 9.4: expr = None   # the squint: his own drawn squeezed eye + gritted teeth
        if t < 6.6:
            cz = kp(t, [(6.0, -.95), (6.6, 0., 'out')])
            filfil(t, HX_SPOON - .1, z=cz, expr='sneak', idle=1.)
        elif t < 10.85:
            paws = (spoon_at(bowl, srot, HANDLE_LEN), spoon_at(bowl, srot, HANDLE_LEN) + rot2(V(-.12, -.06), srot - SPOON_ROT, V(0, 0)))
            filfil(t, HX_SPOON, lean=lean + tremble, drop=drop, back=back, head=head, spines=spines, expr=expr, paws=paws)
            if 9.8 < t < 10.85 and int(t * 6) != int((t - 1 / FPS) * 6): EVENTS['creak'].append(round(t, 2))
        else:
            # toe lifts 10.85 -> 11.0 FIRST; then he recoils with the spoon (short, face stays in frame), lands on his back
            rel = PP(t, 11.0, 11.55)
            fall = 70 * EASE['out'](PP(t, 11.0, 11.4)); slide = -.55 * EASE['out'](rel); hop = math.sin(min(1, rel * 1.3) * math.pi) * .18
            heel = V(HX_SPOON + .25, .03)
            bowl2 = rot2(V(BOWL.x, BOWL.z), fall, heel) + V(slide, hop) if t >= 11.0 else BOWL
            srot = SPOON_ROT + (fall if t >= 11.0 else 0)
            bowl = bowl2
            paws = (spoon_at(bowl, srot, HANDLE_LEN), spoon_at(bowl, srot, HANDLE_LEN) + rot2(V(-.12, -.06), srot - SPOON_ROT, V(0, 0)))
            hx = HX_SPOON + slide
            heels = (rot2(V(HX_SPOON, H_Z) + H_OFF['heel_L'], fall, heel) + V(slide, hop), rot2(V(HX_SPOON, H_Z) + H_OFF['heel_R'], fall, heel) + V(slide, hop))
            filfil(t, hx, z=hop, tilt=fall, lean=10, head=-10, expr='surprised', paws=paws if t < 11.55 else None, heels=heels,
                   arm=(-60, -20) if t >= 11.55 else None)
            if t >= 11.55:   # he lets go: the spoon flips and lands balanced on the plate rim (see-saw)
                kk = PP(t, 11.55, 12.05)
                end = V(PLATE_RIM_L.x, PLATE_RIM_L.z); end_rot = 14.0      # bowl down-left, handle up over the plate
                bowl = V(lerp(bowl.x, end.x - .8 * math.cos(math.radians(end_rot)), EASE['out'](kk)), lerp(bowl.z, .07, kk) + math.sin(kk * math.pi) * .7)
                srot = lerp(srot, 180 + end_rot - 360, EASE['out'](kk))
        set_spoon(bowl, srot)
        # ---- Dahroor: pins with his toe, waits, lifts it (10.85-11.0) BEFORE Filfil moves, follows him with his eye, then pride
        lift = kp(t, [(10.85, 0.), (11.0, 1., 'out'), (11.8, 1.), (12.1, 0.)])
        front = V(RX_GUARD, R_Z) + R_OFF['f_front'] + V(.04 * lift - .05 * (1 - pin), .05 * pin + .2 * lift)
        watch = kp(t, [(6.0, 0.), (10.85, 6.), (11.0, 6.), (11.7, 16.), (11.9, 12.)])
        proud = PP(t, 12.0, 12.35)
        dahroor(t, RX_GUARD, neck=lerp(kp(t, [(6, 0.), (11.0, 2.), (11.7, 8.)]), -6, proud), head=lerp(watch, -14, proud),
                expr='proud' if t > 12.2 else None, feet=(front, None), foot_rot=-18 * lift, chest=math.sin(t * 2.2) * .01, idle=1. - lift)
        T['r_back'].location = V(RX_GUARD, R_Z) + R_OFF['f_back']
        return
    # ================================================= 3. 13-21  THE ISTIKAN TRICK
    if t < 21.0:
        LIFT0, LIFT1, ROLL0, ROLL1 = 18.35, 18.75, 18.75, 19.6
        set_spoon(V(PLATE_RIM_L.x - .8 * math.cos(math.radians(14)), .07), 14 - 180)
        in_cu = 15.9 <= t < LIFT1
        if in_cu: cam_at(2.75, 1.0, 4.7)       # both faces in frame: his look, the date, Dahroor's reaction
        else: cam_at(PX + .3, 1.3, 8.2)
        eyes_shut = t < 14.25
        # Filfil gets up (13.0-13.4), tiptoes to the plate (13.4-14.1), snatches the date (14.15)
        if t < 14.6:
            x = kp(t, [(13.0, HX_SPOON - .55), (13.4, HX_SPOON - .55), (14.1, PX - .6, 'io')])
            stepph = (t - 13.4) * 5 if 13.4 < t < 14.1 else 0
            heels = None
            if stepph:
                heels = (V(x, H_Z) + H_OFF['heel_L'] + V(.1 * math.sin(stepph * math.pi), .06 * max(0, math.sin(stepph * math.pi))),
                         V(x, H_Z) + H_OFF['heel_R'] + V(-.1 * math.sin(stepph * math.pi), .06 * max(0, -math.sin(stepph * math.pi))))
            filfil(t, x, lean=kp(t, [(13.0, -30.), (13.4, -10.), (14.1, -8.), (14.25, 4.)]), drop=-.05, head=-10, expr='sneak',
                   heels=heels, arm=(-20, 10))
            if t < 14.15: date.location = (PX, -1.3, .17)
            else:
                date_from('Paw.Far', 'fist')
            if t > 14.3: show_expr('Filfil_', 'Filfil_sneak_back')
        else:
            # under the upturned glass. Story beats (readable muted): Filfil glances sideways at Dahroor (16.0) -> raises the date to his
            # mouth while still watching him (17.3-18.1) -> Dahroor sees the bite coming and lifts the glass in a hurry (LIFT0-LIFT1)
            # -> Filfil squashes (18.45) and rolls away with the date -> Dahroor stays frozen holding the glass, looks at the empty spot,
            # then at the glass in his grip: he let him out himself (chest sags)
            GX = 2.15 - CXH
            sit = PP(t, 14.6, 15.0)
            wave = 16.4 < t < 17.4
            to_mouth = kp(t, [(17.3, 0.), (18.1, 1.)])
            squash = kp(t, [(LIFT0 + .1, 0.), (LIFT1 - .05, 1.)])
            if t < ROLL0:
                filfil(t, GX, drop=-.08 * sit - .16 * squash, lean=-4 + 22 * squash, head=kp(t, [(16.3, 0.), (16.7, 8.), (18.1, 14.)]) - 10 * squash,
                       expr=('surprised' if squash > .5 else ('smile' if 16.0 < t < 16.4 else 'sneak_back')),
                       arm=(lerp(0, WAVE_A, PP(t, 16.3, 16.55)) * (1 - PP(t, 17.3, 17.5)) + (math.sin(t * 15) * 18 if wave else 0),
                            (math.sin(t * 15 + 1.2) * 30 if wave else 0)),                                            # the free paw waves at Dahroor
                       arm_near=(14 + 20 * to_mouth, 18 + 25 * to_mouth))                                                      # this paw carries the date up to his mouth
                date.scale = (0, 1, 0); paw_cover.hide_render = False
                date_mesh_up(to_mouth, blend=PP(t, 14.7, 15.1))      # chest -> just under his mouth (17.3-18.1)
            else:   # curled into a ball (the date inside), rolls right behind Dahroor's back and out of the shot
                kk = PP(t, ROLL0, ROLL1)
                date.scale = (0, 1, 0); date_m.hide_render = True; paw_cover.hide_render = True
                filfil(t, GX + 6.2 * EASE['in'](kk), curl=1, hide=t > ROLL1, roll=-(t - ROLL0) * 700)
            if t < 14.7: date_from('Paw.Far', 'fist')
        # the glass: from the table end, flipped over him (14.45-14.8), lifted in a hurry at LIFT0 and kept aloft in Dahroor's grip
        if 14.45 <= t < 14.8:
            kk = EASE['in'](PP(t, 14.45, 14.8)); glass_front.scale = (1.35, 1, 1.35)
            glass_front.location = (lerp(GLASS_BACK_X, 2.15, kk), -1.2, 1.2 * math.sin(kk * math.pi) + kk * 1.6)
            glass_front.rotation_euler = (0, -math.radians(-180 * kk), 0)
            glass_back.scale = (0, 1, 0)
        elif 14.8 <= t < 21.0:
            up = EASE['out'](PP(t, LIFT0, LIFT1))
            hold = math.sin((t - LIFT1) * 22) * .035 * (1 - PP(t, LIFT1, LIFT1 + .6)) if t > LIFT1 else 0.     # it wobbles when he grabs it
            glass_front.scale = (1.35, 1, 1.35); glass_front.location = (lerp(2.15, 2.8, up), -1.2, 1.6 + 1.0 * up + hold + math.sin((t - 14.8) * 40) * .03 * (1 - PP(t, 14.8, 15.1)))
            glass_front.rotation_euler = (0, -math.radians(-180 + 14 * up), 0); glass_back.scale = (0, 1, 0)
        else:
            glass_back.scale = (1.35, 1, 1.35)
        # Dahroor
        if eyes_shut:
            dahroor(t, RX_GUARD, head=-14, neck=-6, expr='proud', chest=0., idle=1.)
        elif t < 15.0:
            swing = kp(t, [(14.25, 0.), (14.45, 10.), (14.8, -20.), (15.0, 0.)])
            dahroor(t, RX_GUARD, head=swing, neck=swing * .5, expr='surprised' if t < 14.45 else None, lean=-4, idle=.5)
        elif t < LIFT0:
            bend = kp(t, [(15.0, 0.), (15.9, 1.)])
            follow = kp(t, [(17.3, 0.), (18.1, 1.)])                          # his eyes/head follow the date up to Filfil's mouth
            alarm = t > 18.1
            dahroor(t, lerp(RX_GUARD, 3.35, bend), lean=lerp(0, -14, bend), neck=lerp(0, 22, bend) + 4 * follow, head=lerp(0, 16, bend) + 8 * follow + (6 if alarm else 0),
                    expr='surprised' if alarm else None, chest=-.05 * bend + .09 * PP(t, 18.1, 18.3))     # chest puffs as he realises
        elif t < LIFT1:      # the hurried lift: he jerks upright, glass goes up
            k_ = PP(t, LIFT0, LIFT1)
            dahroor(t, 3.35, lean=lerp(-14, 6, EASE['out'](k_)), neck=lerp(26, -8, EASE['out'](k_)), head=lerp(30, -4, k_), expr='surprised', chest=.09)
        else:
            # frozen with the glass up: looks at the empty spot (19.75), then up at the glass in his grip (20.35); the puffed chest sags
            spot = PP(t, 19.5, 19.8) * (1 - PP(t, 20.3, 20.5))
            sag = PP(t, 20.4, 20.85)
            dahroor(t, 3.35, lean=lerp(6, -16, spot) + 4 * sag, neck=lerp(-8, 24, spot) + 6 * sag, head=lerp(-4, 20, spot) - 10 * sag,
                    expr='surprised_up' if t > 20.4 else 'surprised', chest=lerp(.09, -.1, sag))
        return
    # ================================================= 4. 21-31  THE CHASE (teapot)
    if t < 31.0:
        glass_back.scale = (1.35, 1, 1.35)
        set_spoon(V(PLATE_RIM_L.x - .8 * math.cos(math.radians(14)), .07), 14 - 180)
        date.scale = (0, 1, 0)
        STUCK0, STUCK1 = 23.55, 27.9
        RXJ = TEA_X - 2.0 - 2.75            # Dahroor's rig x so his head lands under the handle opening
        if STUCK0 + .15 <= t < STUCK1 + .3: cam_at(TEA_X - 1.4, 1.35, 6.4)            # closer on the stuck head gag
        else: cam_at(5.9, 1.75, 15.4)
        # Filfil: rolls right, through the opening under the handle (x≈8.3), bounces off the sugar jar, rolls back to the table end
        xk = [(21.0, 3.75), (23.3, 8.3, 'in'), (24.6, 13.35, 'lin'), (24.85, 13.15, 'out'), (25.2, 13.15), (30.6, BRAKE_X + .25, 'io')]
        x = kp(t, xk); dirn = 1 if t < 24.7 else -1
        filfil(t, x, curl=1, roll=-(x - 3.75) / (BALL_D / 2) * 57.3)
        speed.scale = (dirn * -1, 1, 1) if abs(kp(t + .05, xk) - x) > .04 else (0, 1, 0)
        speed.location = (x - dirn * .55, -1.0, .45)
        # Dahroor: gives chase to the right, head jams under the handle, legs keep running in the air, stop one by one,
        # pause, embarrassed blink, pulls free, turns and chases back left
        if t < STUCK0:
            kk = PP(t, 21.2, STUCK0)
            rx = lerp(3.35, RXJ, EASE['in'](kk) * .3 + kk * .7)
            feet = run_feet(t, rx, -1, t0=21.2)
            dahroor(t, rx, face=-1, lean=-10, neck=-14, head=-6, feet=feet, chest=-.05 + abs(math.sin((t - 21.2) * 3.4 * math.pi)) * .06,
                    tail=sway * 2 + 8, wing=math.sin(t * 20) * 10, expr='surprised')
            if t > 21.2:
                ph = (t - 21.2) * 3.4
                if int(ph * 2) != int((ph - 3.4 / FPS) * 2): EVENTS['steps'].append(round(t, 2))
        elif t < STUCK1:
            jam = PP(t, STUCK0, STUCK0 + .25)
            rx = RXJ + .25 * jam
            air = kp(t, [(STUCK0, 0.), (STUCK0 + .3, 1.)])
            ampF = 1 - PP(t, 25.55, 25.7); ampB = 1 - PP(t, 26.15, 26.3)            # one leg stops, then the other
            ph = (t - 21.2) * 3.4 * 2 * math.pi
            base = V(rx, R_Z)
            fF = V(rx, R_Z) + mir(R_OFF['f_front'], -1, CXR) + V(-.35 * air + math.sin(ph) * .3 * ampF, .55 * air + math.cos(ph) * .18 * ampF)
            fB = V(rx, R_Z) + mir(R_OFF['f_back'], -1, CXR) + V(-.25 * air - math.sin(ph) * .3 * ampB, .45 * air - math.cos(ph) * .18 * ampB)
            blink = 26.9 < t < 27.05 or 27.2 < t < 27.33
            dahroor(t, rx, face=-1, rot=lerp(0, -26, air), pivot=V(rx + CXR, R_Z + 1.2), lean=-12, neck=lerp(-14, -36, jam), head=lerp(-6, -18, jam),
                    feet=(fF, fB), tail=sway, expr='proud' if blink else 'surprised')
            base_r = rooster.location.copy(); base_t = {k_: T[k_].location.copy() for k_ in ('r_front', 'r_back')}
            def head_fn(jam=jam, base_r=base_r, base_t=base_t):
                rooster.location = base_r; T['r_front'].location = base_t['r_front']; T['r_back'].location = base_t['r_back']
                hd = rbone_point('Head', 'head'); goal = V(TEA_X - 1.62, 1.3)
                d_ = (goal - V(hd.x, hd.z)) * jam                     # offset from the pinned pass-1 pose (never accumulates)
                rooster.location = base_r + d_
                for k_ in ('r_front', 'r_back'): T[k_].location = base_t[k_] + d_
            later(head_fn)
            if t < 26.3 and int(t * 11) != int((t - 1 / FPS) * 11): EVENTS['steps'].append(round(t, 2))
        elif t < 28.35:
            kk = PP(t, STUCK1, STUCK1 + .35)
            rx = lerp(RXJ + .25, RXJ - .35, EASE['out'](kk))
            dahroor(t, rx, face=-1, rot=lerp(-26, 6, EASE['back'](kk)), pivot=V(rx + CXR, R_Z + 1.2), neck=0, head=math.sin(t * 40) * 10 * (1 - PP(t, 28.1, 28.35)),
                    expr='surprised')
        else:
            kk = PP(t, 28.45, 31.0)
            rx = lerp(RXJ - .35, 5.2, EASE['in'](kk) * .25 + kk * .75)
            feet = run_feet(t, rx, 1, t0=28.45) if t > 28.45 else None
            dahroor(t, rx, face=1, lean=-10, neck=-10, head=-4, feet=feet, chest=-.05 + abs(math.sin((t - 28.45) * 3.4 * math.pi)) * .06,
                    tail=sway * 2 + 8, wing=math.sin(t * 20) * 10)
            if t > 28.45:
                ph = (t - 28.45) * 3.4
                if int(ph * 2) != int((ph - 3.4 / FPS) * 2): EVENTS['steps'].append(round(t, 2))
        return
    # ================================================= 5. 31-39  THE DATE TAKES OFF (locked-off camera)
    if t < 39.0:
        if 33.0 <= t < 35.2: pass          # follow-cam on the date (set below, once the date is placed)
        else: cam_at(2.9, 1.55, 7.6)
        glass_back.scale = (1.35, 1, 1.35)
        pivot = V(PLATE_RIM_L.x, PLATE_RIM_L.z)
        flip = kp(t, [(32.65, 0.), (32.75, 1., 'out')])
        srot = lerp(14, -14, flip)
        bowl = pivot + V(-.8 * math.cos(math.radians(srot)), -.8 * math.sin(math.radians(srot)))
        set_spoon(bowl, srot - 180)
        handle_end = pivot + V(.95 * math.cos(math.radians(srot)), .95 * math.sin(math.radians(srot)))
        # Filfil brakes (uncurls) at the table end, the date pops out of his hug and rolls into the bowl
        if t < 31.25:
            filfil(t, BRAKE_X + .25 * (1 - PP(t, 31.0, 31.25)), curl=1, roll=-(BRAKE_X - 3.75) / (BALL_D / 2) * 57.3)
            date.scale = (0, 1, 0)
        else:
            turn = 1 if t > 32.3 else -1
            up = kp(t, [(32.8, 0.), (33.5, 1.)])
            filfil(t, BRAKE_X, face=turn, lean=kp(t, [(31.25, 14.), (31.5, -6.), (31.7, 0.)]), head=lerp(0, 24, up) if turn > 0 else 0,
                   expr='surprised' if t < 32.8 else 'look_up', drop=-.04 * up, idle=.8)
            if t < 31.4:
                date_from('Paw.Far', 'fist')
            elif t < 32.15:
                kk = PP(t, 31.4, 32.15)
                date.location = (lerp(BRAKE_X + .2, bowl.x, EASE['out'](kk)), -1.3, lerp(.5, bowl.z + .08, kk) + math.sin(kk * math.pi) * .45)
                date.rotation_euler = (0, -math.radians(kk * 700), 0)
            elif t < 32.75:
                date.location = (bowl.x, -1.3, bowl.z + .08)
            else:   # launched: rises (ease-out) to the top at 34.3, hangs, starts to fall (35.2); later drops onto his spike at 39.0
                kk = PP(t, 32.75, 39.0)
                if t < 34.3: zz = lerp(bowl.z + .08, APEX_Z, EASE['out'](PP(t, 32.75, 34.3)))
                elif t < 35.2: zz = APEX_Z - .55 * EASE['in'](PP(t, 34.3, 35.2))
                elif t < 38.3: zz = 9.0                                                   # off screen above them
                else: zz = lerp(5.0, 1.45, EASE['in'](PP(t, 38.3, 39.0)))
                date.location = (lerp(bowl.x, BRAKE_X + .2, kk), -1.3, zz); date.rotation_euler = (0, -math.radians(kk * 1500), 0)
                if 33.0 <= t < 35.2: cam_at(date.location.x + .3, zz - .35, 4.2)            # follow the date up
        # Dahroor arrives (31.0-32.45), stomps on the handle end (32.65), then both heads rise together
        if t < 32.45:
            kk = PP(t, 31.0, 32.45)
            rx = lerp(5.2, handle_end.x + .15 - R_OFF['f_front'].x, EASE['out'](kk))
            amp = 1 - PP(t, 32.1, 32.45)
            feet = run_feet(t, rx, 1, t0=28.45, amp=amp)
            dahroor(t, rx, lean=-10 * amp, neck=-10 * amp, feet=feet)
            if int((t - 28.45) * 3.4 * 2) != int((t - 1 / FPS - 28.45) * 3.4 * 2) and amp > .2: EVENTS['steps'].append(round(t, 2))
        else:
            rx = handle_end.x + .15 - R_OFF['f_front'].x
            stomp = kp(t, [(32.45, .35), (32.6, .45), (32.68, 0.)])
            up = kp(t, [(32.85, 0.), (33.6, 1.)]) - .45 * kp(t, [(38.45, 0.), (39.0, 1.)])     # eyes follow it up ... and back down
            front = V(handle_end.x + .12, handle_end.z + stomp)
            dahroor(t, rx, feet=(front, None), neck=lerp(0, -10, up), head=lerp(0, -38, up), expr='surprised_up' if t > 32.8 else None, foot_rot=0, idle=.6)
            T['r_back'].location = V(rx, R_Z) + R_OFF['f_back']
        return
    # ================================================= 6. 39-45  THE PUNCHLINE
    cam_at(lerp(2.9, 2.0, PP(t, 39, 39.6)), lerp(1.55, 1.25, PP(t, 39, 39.6)), lerp(7.6, 5.0, PP(t, 39, 39.6)))
    pivot = V(PLATE_RIM_L.x, PLATE_RIM_L.z)
    bowl = pivot + V(-.8 * math.cos(math.radians(-14)), -.8 * math.sin(math.radians(-14)))
    set_spoon(bowl, -14 - 180)
    glass_back.scale = (1.35, 1, 1.35)
    # Filfil: jolt as it lands (39.0), looks right / left (the date rides along), sees the reflection, ducks (41.4)
    look = kp(t, [(39.3, 1.), (39.65, -1.), (40.1, -1.), (40.3, 1.), (40.6, 1.), (40.75, -1.)])
    face = 1 if look > 0 else -1
    duck = kp(t, [(41.35, 0.), (41.5, 1., 'out'), (42.2, 1.), (42.5, .3)])
    jolt = math.sin(PP(t, 39.0, 39.25) * math.pi)
    proud = PP(t, 43.1, 43.5)
    expr = 'surprised' if t < 39.4 else ('sneak' if t < 40.75 else ('look_up' if t < 41.35 else ('surprised' if t < 42.4 else ('smile' if t < 43.1 else 'proud'))))
    filfil(t, BRAKE_X, face=face, drop=-.05 * jolt - .12 * duck, lean=-30 * duck * face * 0 + 22 * duck, head=lerp(-6 * duck, 26, proud) + 8 * jolt,
           expr=expr, arm=(lerp(0, -70, PP(t, 41.5, 41.7)), -30) if t > 41.5 else None, idle=1. - duck)
    if t < 41.5:
        date_from('Head', 'spike', -.06, rot=12 * face)
    elif t < 41.65:
        kk = PP(t, 41.5, 41.65)
        def slide_fn(kk=kk):
            sp = bone_point(hedge, 'Head', 'spike'); hp_ = bone_point(hedge, 'Paw.Far', 'fist')
            date.location = (lerp(sp.x, hp_.x, kk), -1.3, lerp(sp.z - .06, hp_.z, kk))
        later(slide_fn)
    else:
        if t < 42.6:
            date_from('Paw.Far', 'fist')
        else:     # brought to the corner of his mouth: bite, face stays clear
            date_from('Head', 'mouth', -.02 if t < 42.75 else -.3, scale=(.75, 1, .75) if t < 42.75 else (.5, 1, .6))
    refl.scale = (1, 1, 1) if 40.75 <= t < 41.45 else (0, 1, 0)   # the reflection he spots in the istikan
    # Dahroor reaches for it: wind-up 40.4-41.2, lunge 41.2-41.6 -> beak hits the glass (TINNN) at 41.6
    wind = kp(t, [(40.3, 0.), (41.1, 1.)]); lunge = kp(t, [(41.2, 0.), (41.6, 1., 'in'), (41.95, 1.), (42.6, 0.)])   # hits, then reels back
    hit = t >= 41.6
    vib = math.sin(t * 90) * 5 * (1 - PP(t, 41.6, 42.6)) if hit else 0
    rx = BRAKE_X + 2.35
    dahroor(t, rx, lean=lerp(lerp(0, 8, wind), -26, lunge), neck=lerp(lerp(0, 10, wind), 26, lunge) + vib, head=lerp(lerp(0, -6, wind), 20, lunge),
            expr='surprised' if (40.25 < t < 41.2 or hit) else None, idle=1. - wind)
    if lunge > 0:     # slide him so the beak tip meets the glass wall exactly at the hit (pass 2)
        base_r = rooster.location.copy(); base_f = T['r_front'].location.copy(); base_b = T['r_back'].location.copy()
        def beak_fn(lunge=lunge, base_r=base_r, base_f=base_f, base_b=base_b):
            rooster.location = base_r; T['r_front'].location = base_f; T['r_back'].location = base_b
            tip = rbone_point('Head', 'beak'); dx_ = (GLASS_BACK_X + .42 - tip.x) * lunge; dz_ = (1.05 - tip.z) * lunge
            rooster.location = base_r + V(dx_, dz_); T['r_front'].location = base_f + V(dx_ * .35, 0)
        later(beak_fn)
    if hit:
        kk = PP(t, 41.6, 42.5)
        ring.scale = (lerp(.6, 1.7, kk),) * 3 if kk < 1 else (0, 1, 0); ring.location = (GLASS_BACK_X + .25, -1.3, 1.1)
        glass_back.rotation_euler = (0, -math.radians(math.sin((t - 41.6) * 50) * 6 * (1 - kk)), 0)
        EVENTS['hits'].setdefault('glass', round(t, 4))     # first rendered frame where the beak touches the glass
    else:
        glass_back.rotation_euler = (0, 0, 0)

# ====================================================================== bake
ANIM = None
def anim_objs():
    return [cam, P['spoon'], date, date_m, glass_front, glass_back, refl, ring, speed, feather, dust, lip, handle, ball, hedge, rooster] + list(T.values())
def bake():
    last = {}
    toggles = [H_ART, ball, date_m, paw_cover] + list(EXPR.values())
    for f in range(NF):
        CUR['f'] = f
        apply(f / FPS)
        for o in anim_objs():
            for prop in ('location', 'rotation_euler', 'scale'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if f == 0 or last.get(k) != v: o.keyframe_insert(prop, frame=f); last[k] = v
        v = round(cam_d.ortho_scale, 5)
        if f == 0 or last.get('os') != v: cam_d.keyframe_insert('ortho_scale', frame=f); last['os'] = v
        for o in toggles:
            k = (o.name, 'hide'); v = o.hide_render
            if f == 0 or last.get(k) != v: o.keyframe_insert('hide_render', frame=f); last[k] = v
        for rig in (hedge, rooster):
            for pb in rig.pose.bones:
                for prop in ('location', 'rotation_quaternion'):
                    v = tuple(round(x, 5) for x in getattr(pb, prop)); k = (rig.name, pb.name, prop)
                    if f == 0 or last.get(k) != v: pb.keyframe_insert(prop, frame=f); last[k] = v
        for name, c in C.items():
            k = ('C', name); v = round(c.influence, 3)
            if f == 0 or last.get(k) != v: c.keyframe_insert('influence', frame=f); last[k] = v
    for o in list(bpy.data.objects) + [cam_d]:
        ad = getattr(o, 'animation_data', None)
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT'
    # pass 2: positions that depend on the evaluated pose (date in paws / on the spike, beak tip at the glass)
    ends = [f + 1 for f in DEFER if f + 1 not in DEFER and f + 1 < NF]
    for f in ends:      # restore pass-1 values right after each deferred run, so adjusted keys don't leak forward
        CUR['f'] = -1; apply(f / FPS)
        date_m.keyframe_insert('hide_render', frame=f)
        for o in (date, date_m, rooster, T['r_front'], T['r_back']):
            for prop in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(prop, frame=f)
    for f in sorted(DEFER):
        sc.frame_set(f)
        for fn in DEFER[f]: fn()
        for o in (date, date_m, rooster, T['r_front'], T['r_back']):
            for prop in ('location', 'rotation_euler', 'scale'):
                o.keyframe_insert(prop, frame=f)
                fc = o.animation_data.action.fcurves
        date_m.keyframe_insert('hide_render', frame=f)
        for fc in date_m.animation_data.action.fcurves:
            for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT' if 'hide' in fc.data_path else 'LINEAR'
        for fc in date.animation_data.action.fcurves:
            for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT'
        for o in (rooster, T['r_front'], T['r_back']):
            for fc in o.animation_data.action.fcurves:
                for kf in fc.keyframe_points: kf.interpolation = 'CONSTANT'
        # keep the next frame's own values (re-key it from pass 1 state is already present unless it was a gap)
    sc.frame_set(0)
    json.dump(EVENTS, open(os.path.join(HERE, 'film_events.json'), 'w'), indent=1)

bake()
# layer exclusions only after baking: the script's active view layer must evaluate every rig while we compute poses
for n, vl in layers.items():
    for m in ('SET', 'CHARS', 'FRONT'): vl.layer_collection.children[m].exclude = (m != n)
if '--save' in ARGS:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'Akhir_Tamra_final.blend'))
    print('SAVED')
i = 0
while i < len(ARGS):
    if ARGS[i] == '--still':
        t = float(ARGS[i + 1]); sc.frame_set(int(round(t * FPS)))
        r.resolution_percentage = int(os.environ.get('PCT', '40'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 's_%05.2f.png' % t); bpy.ops.render.render(write_still=True); i += 2; continue
    if ARGS[i] == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f'); r.image_settings.file_format = 'PNG'
        r.use_overwrite = False; r.use_placeholder = True
        sc.frame_start = int(os.environ.get('START', '0')); sc.frame_end = int(os.environ.get('END', str(NF - 1)))
        bpy.ops.render.render(animation=True)
    i += 1
