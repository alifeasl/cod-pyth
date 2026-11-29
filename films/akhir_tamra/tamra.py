"""«آخر تمرة» — a 45 s silent 2D cartoon built with Grease Pencil in Blender.

    blender -b --python tamra.py -- [--save] [--still T ...] [--anim]
env: OUT (output dir), PCT (resolution %), START/END (frame range for --anim)

Everything (drawings, rigs, timing) is generated here. Characters are cut-out rigs:
each body part is its own Grease Pencil object parented to empties, so they animate
joint by joint. Story beats live in apply(t); keyed every frame, CONSTANT interpolation.
Writes events.json (footsteps, rolls, impacts) for the sound pass.
"""
import bpy, math, json, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FPS, DUR = 24, 45.0
NF = int(FPS * DUR)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, NF - 1

# ======================================================================= helpers
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c)

_M = {}
def gmat(line=None, fill=None, la=1.0, fa=1.0):
    key = (line, fill, la, fa)
    if key in _M: return _M[key]
    m = bpy.data.materials.new('m%d' % len(_M)); bpy.data.materials.create_gpencil_data(m)
    g = m.grease_pencil
    g.show_stroke = line is not None
    if line: g.color = (*lin(line), la)
    g.show_fill = fill is not None
    if fill: g.fill_color = (*lin(fill), fa)
    _M[key] = m; return m

INK = '#3B2416'          # warm dark-brown outline

def empty(name, parent=None, x=0., z=0., d=0.):
    o = bpy.data.objects.new(name, None); scene.collection.objects.link(o)
    o.empty_display_size = .1
    if parent: o.parent = parent
    o.location = (x, d, z); return o

def gobj(name, parent=None, x=0., z=0., d=0.):
    gd = bpy.data.grease_pencils.new(name); gd.stroke_depth_order = '2D'
    o = bpy.data.objects.new(name, gd); scene.collection.objects.link(o)
    lay = gd.layers.new('L'); lay.frames.new(0)
    if parent: o.parent = parent
    o.location = (x, d, z); return o

def stroke(o, pts, line=INK, fill=None, w=22, closed=True, la=1., fa=1., wob=0.006, taper=True):
    m = gmat(line if w > 0 else None, fill, la, fa)
    mats = o.data.materials
    if m.name not in [x.name for x in mats if x]: mats.append(m)
    idx = [x.name for x in mats].index(m.name)
    fr = o.data.layers[0].frames[0]; s = fr.strokes.new()
    s.material_index = idx; s.line_width = max(1, int(w)); s.use_cyclic = closed
    s.points.add(len(pts)); n = len(pts)
    ph = random.random() * 6.28
    for i, (x, z) in enumerate(pts):
        jx = (random.random() - .5) * wob; jz = (random.random() - .5) * wob
        s.points[i].co = (x + jx, 0, z + jz)
        p = 1.0
        if taper: p = .75 + .35 * math.sin(i / max(1, n - 1) * math.pi * (2 if closed else 1) + ph) ** 2
        if not closed and taper: p *= min(1, (i + 1) / 3, (n - i) / 3)
        s.points[i].pressure = p; s.points[i].strength = 1
    return s

def ell(cx, cz, rx, rz, n=36, a0=0., a1=2 * math.pi, rot=0.):
    out = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n - (0 if a1 - a0 < 2 * math.pi - 1e-6 else 0))
        x, z = rx * math.cos(a), rz * math.sin(a)
        c, s = math.cos(rot), math.sin(rot)
        out.append((cx + x * c - z * s, cz + x * s + z * c))
    return out

def smooth_path(ctrl, n=10, closed=True):
    """Catmull-Rom through control points -> soft hand-drawn outlines."""
    pts = []; m = len(ctrl); rng = m if closed else m - 1
    for i in range(rng):
        p0 = ctrl[(i - 1) % m] if closed or i > 0 else ctrl[0]
        p1 = ctrl[i]; p2 = ctrl[(i + 1) % m]
        p3 = ctrl[(i + 2) % m] if closed or i + 2 < m else ctrl[-1]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            pts.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                                   (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    if not closed: pts.append(ctrl[-1])
    return pts

def boil(o, amt=.12, step=3):
    md = o.grease_pencil_modifiers.new('boil', 'GP_NOISE')
    md.factor = amt; md.factor_strength = 0; md.factor_thickness = .25; md.factor_uvs = 0
    md.noise_scale = .4; md.step = step; md.seed = random.randint(0, 999)

def pose(o, x=None, z=None, rot=None, sx=None, sz=None):
    if x is not None: o.location.x = x
    if z is not None: o.location.z = z
    if rot is not None: o.rotation_euler = (0, -math.radians(rot), 0)   # + = counter-clockwise on screen
    if sx is not None or sz is not None:
        o.scale = (o.scale.x if sx is None else sx, 1, o.scale.z if sz is None else sz)

# ======================================================================= background (hand-painted look)
BG = empty('BG', d=6.0)
def painted(name, pts, fill, d, strokes=6, tone=None, span=None, line=None, w=0):
    o = gobj(name, BG, d=d)
    stroke(o, pts, line=line, fill=fill, w=w, wob=.02)
    if tone and span:   # dry-brush texture strokes
        (x0, x1, z0, z1) = span
        for i in range(strokes):
            z = z0 + (z1 - z0) * random.random(); xa = x0 + (x1 - x0) * random.random() * .6
            xb = xa + (x1 - x0) * (.2 + random.random() * .4)
            pts2 = [(xa + (xb - xa) * k / 8, z + math.sin(k * .9 + i) * .03) for k in range(9)]
            stroke(o, pts2, line=tone, w=random.randint(30, 70), closed=False, la=.18, wob=.02)
    return o

# wall
painted('wall', [(-12, -.2), (14, -.2), (14, 9), (-12, 9)], '#EDC98E', 0, 40, '#D9A866', (-12, 14, 0, 9))
# Basra tile backsplash band
tiles = gobj('tiles', BG, d=-.05)
for i in range(-12, 15):
    x = i * .62
    stroke(tiles, [(x, .05), (x + .58, .05), (x + .58, .63), (x, .63)], line='#2C6E7A', fill='#3E9AA8', w=10, wob=.015)
    stroke(tiles, ell(x + .29, .34, .14, .14, 16), line=None, fill='#F3E3B5', w=0, wob=.01)
    stroke(tiles, ell(x + .29, .34, .06, .06, 12), line=None, fill='#C8553D', w=0)
stroke(tiles, [(-12, .63), (14, .63), (14, .72), (-12, .72)], line=None, fill='#2C6E7A', w=0)
# shanasheel window with palm outside
win = gobj('window', BG, d=-.1)
stroke(win, [(1.6, 2.2), (6.4, 2.2), (6.4, 6.4), (1.6, 6.4)], line=INK, fill='#7A4524', w=40)
stroke(win, [(1.9, 2.5), (6.1, 2.5), (6.1, 6.1), (1.9, 6.1)], line=None, fill='#FFD98F', w=0)
stroke(win, ell(4.8, 4.9, 1.2, .9, 30), line=None, fill='#FFE9B8', w=0)                       # sun glow
stroke(win, smooth_path([(3.0, 2.5), (3.25, 3.6), (3.35, 4.8), (3.45, 5.3)], 6, False), line='#8C5A33', w=70, closed=False)
for a in range(7):   # palm fronds
    ang = math.radians(200 - a * 32)
    pts = smooth_path([(3.45, 5.3), (3.45 + math.cos(ang) * .6, 5.3 + math.sin(ang) * .35 + .25),
                       (3.45 + math.cos(ang) * 1.1, 5.3 + math.sin(ang) * .6)], 5, False)
    stroke(win, pts, line='#4F7A3A', w=55, closed=False)
for k in range(5):
    stroke(win, ell(3.35 + (k - 2) * .08, 5.05 - abs(k - 2) * .05, .07, .09, 10), line=None, fill='#B8642E', w=0)
for i in range(9):    # wooden lattice (mashrabiya)
    x = 1.9 + i * 4.2 / 8
    stroke(win, [(x, 2.5), (x, 6.1)], line='#6A3A1E', w=26, closed=False, taper=False)
for j in range(8):
    z = 2.5 + j * 3.6 / 7
    stroke(win, [(1.9, z), (6.1, z)], line='#6A3A1E', w=26, closed=False, taper=False)
stroke(win, [(1.4, 2.0), (6.6, 2.0), (6.6, 2.25), (1.4, 2.25)], line=INK, fill='#8A5230', w=26)
# shelf with jars + hanging copper pan
sh = gobj('shelf', BG, d=-.1)
stroke(sh, [(-6.5, 3.6), (-1.8, 3.6), (-1.8, 3.78), (-6.5, 3.78)], line=INK, fill='#9C6035', w=24)
for (x, w_, h, c) in [(-6.0, .5, .8, '#C97B4A'), (-5.2, .4, .6, '#7FB2A8'), (-4.5, .55, .95, '#E0B060'), (-3.6, .35, .5, '#B85A4A'), (-2.7, .5, .7, '#6E96C4')]:
    stroke(sh, smooth_path([(x - w_ / 2, 3.78), (x - w_ / 2 - .05, 3.78 + h * .6), (x - w_ / 3, 3.78 + h), (x + w_ / 3, 3.78 + h),
                            (x + w_ / 2 + .05, 3.78 + h * .6), (x + w_ / 2, 3.78)], 5), line=INK, fill=c, w=20)
stroke(sh, ell(8.6, 4.2, .75, .75, 30), line=INK, fill='#C9763E', w=28)
stroke(sh, ell(8.45, 4.35, .45, .45, 24), line=None, fill='#E09A5E', w=0)
stroke(sh, [(8.6, 4.95), (8.6, 6.2)], line=INK, w=24, closed=False)
# floor below table
painted('wainscot', [(-12, -3.2), (14, -3.2), (14, -.2), (-12, -.2)], '#C9955C', .15, 18, '#A87442', (-12, 14, -3.2, -.2))
painted('floor', [(-12, -7), (14, -7), (14, -3.2), (-12, -3.2)], '#8E5E3A', .2, 10, '#734A2C', (-12, 14, -7, -3.2))

# ======================================================================= table (foreground set)
TABLE_L, TABLE_R = -6.6, 9.0
table = gobj('table', None, d=1.0)
stroke(table, [(TABLE_L, 0), (TABLE_R, 0), (TABLE_R, -.32), (TABLE_L, -.32)], line=INK, fill='#B56B36', w=34, wob=.02)
stroke(table, [(TABLE_L + .2, -.32), (TABLE_R - .2, -.32), (TABLE_R - .2, -.75), (TABLE_L + .2, -.75)], line=INK, fill='#8E4F26', w=30, wob=.02)
for x in (TABLE_L + .5, TABLE_R - .8):
    stroke(table, [(x, -.75), (x + .32, -.75), (x + .26, -3.2), (x + .06, -3.2)], line=INK, fill='#7E4320', w=30)
for i in range(14):   # wood grain
    xa = TABLE_L + random.random() * (TABLE_R - TABLE_L - 1); z = -.06 - random.random() * .2
    stroke(table, [(xa + k * .12, z + math.sin(k) * .01) for k in range(10)], line='#8E4F26', w=12, closed=False, la=.6)
# table-top plane where props stand: we draw props in front (d < 1)

# ======================================================================= props
def make_date(name, d):
    o = gobj(name, None, d=d)
    stroke(o, smooth_path([(-.17, 0), (-.12, .1), (0, .13), (.13, .09), (.17, 0), (.12, -.09), (0, -.11), (-.13, -.08)], 6),
           line=INK, fill='#7B2E1A', w=22)
    stroke(o, smooth_path([(-.09, .05), (0, .085), (.07, .06)], 4, False), line='#E9A676', w=26, closed=False)  # shine
    stroke(o, [(.15, .02), (.21, .05)], line='#5A3A18', w=16, closed=False)                                     # stem
    boil(o, .05)
    return o

PLATE_X = 4.6
plate = gobj('plate', None, x=PLATE_X, d=.5)
stroke(plate, smooth_path([(-.85, .16), (-.55, .02), (.55, .02), (.85, .16), (0, .22)], 6), line=INK, fill='#F4F0E6', w=24)
stroke(plate, smooth_path([(-.78, .16), (0, .205), (.78, .16)], 6, False), line='#3E7CB1', w=18, closed=False)
stroke(plate, [(-.3, .02), (.3, .02), (.25, -.02), (-.25, -.02)], line=INK, fill='#DCD5C5', w=16)
boil(plate, .05)

date = make_date('date', .3)

spoon = gobj('spoon', None, d=.55)         # origin = pivot point (middle of the spoon)
stroke(spoon, smooth_path([(.55, .03), (.7, .1), (.95, .1), (1.08, 0), (.95, -.08), (.7, -.07), (.55, -.02)], 5),
       line=INK, fill='#C98C4E', w=22)
stroke(spoon, ell(.83, .01, .16, .045, 14), line=None, fill='#A86A33', w=0)
stroke(spoon, [(-.95, .025), (.56, .025), (.56, -.02), (-.95, -.02)], line=INK, fill='#C98C4E', w=20)
boil(spoon, .05)

glass = gobj('istikan', None, d=.2)        # origin = bottom center of glass (rim of base)
stroke(glass, smooth_path([(-.2, .05), (-.13, .28), (-.17, .55), (-.24, .78), (.24, .78), (.17, .55), (.13, .28), (.2, .05)], 5),
       line='#6B4A2A', fill='#FFE6B0', w=16, fa=.28)
stroke(glass, [(-.24, .78), (.24, .78)], line='#D4A23A', w=26, closed=False)                       # gold rim
stroke(glass, smooth_path([(-.16, .62), (-.12, .42), (-.09, .3)], 4, False), line='#FFFFFF', w=26, closed=False, la=.8)
stroke(glass, ell(0, .03, .24, .05, 20), line='#6B4A2A', fill='#F4F0E6', w=14)                      # base
boil(glass, .04)
glass.scale = (1.9, 1, 1.9)
glass_refl = gobj('reflection', glass, d=-.01)                                                      # date reflection
stroke(glass_refl, ell(0, 0, .085, .06, 14), line='#5A2416', fill='#8A3A22', w=10, la=.6, fa=.65)
stroke(glass_refl, [(-.04, .02), (.03, .035)], line='#F0B890', w=12, closed=False, la=.7)
glass_refl.scale = (0, 1, 0)

TEA_X = -2.6
teapot = gobj('teapot', None, x=TEA_X, d=.6)
stroke(teapot, smooth_path([(-.8, .05), (-.95, .55), (-.75, 1.05), (-.3, 1.3), (.3, 1.3), (.75, 1.05), (.95, .55), (.8, .05)], 6),
       line=INK, fill='#D0D6DC', w=28)
stroke(teapot, smooth_path([(-.35, 1.3), (-.3, 1.48), (0, 1.55), (.3, 1.48), (.35, 1.3)], 5, False), line=INK, fill='#B9C2CA', w=24)
stroke(teapot, ell(0, 1.62, .1, .08, 12), line=INK, fill='#8E979F', w=20)
stroke(teapot, smooth_path([(-.88, .7), (-1.3, .9), (-1.55, 1.3), (-1.45, 1.36), (-1.25, 1.02), (-.86, .9)], 5), line=INK, fill='#C0C8CF', w=24)
stroke(teapot, smooth_path([(-.5, .95), (-.35, 1.12), (-.15, 1.18)], 4, False), line='#FFFFFF', w=40, closed=False, la=.8)
handle = gobj('teaHandle', teapot, d=-.02)    # big arch handle on the right, open underneath
stroke(handle, smooth_path([(.78, 1.12), (1.5, 1.15), (1.75, .85), (1.5, .62), (.92, .62)], 6, False), line=INK, w=70, closed=False, taper=False)
stroke(handle, smooth_path([(.78, 1.12), (1.5, 1.15), (1.75, .85), (1.5, .62), (.92, .62)], 6, False), line='#9AA3AB', w=40, closed=False, taper=False)
boil(teapot, .04)

sugar = gobj('sugar', None, x=-5.4, d=.6)
stroke(sugar, smooth_path([(-.45, 0), (-.5, .7), (-.35, 1.0), (.35, 1.0), (.5, .7), (.45, 0)], 5), line=INK, fill='#E7D3B5', w=26)
stroke(sugar, [(-.42, 1.0), (.42, 1.0), (.38, 1.16), (-.38, 1.16)], line=INK, fill='#B5643A', w=22)
stroke(sugar, ell(0, .55, .2, .15, 14), line=None, fill='#5E9AC0', w=0)

feather = gobj('feather', None, d=.1)            # one of Dahrour's tail feathers, used as a duster
stroke(feather, smooth_path([(0, 0), (.25, .07), (.6, .06), (.82, 0), (.6, -.07), (.25, -.08)], 5), line=INK, fill='#2E8577', w=18)
stroke(feather, [(-.15, 0), (.8, 0)], line='#1F5F5B', w=14, closed=False)
boil(feather, .06)
feather.scale = (0, 1, 0)
dust = gobj('dust', None, d=.25)
stroke(dust, ell(0, 0, .025, .025, 8), line=None, fill='#BBA58A', w=0)
dust.scale = (0, 1, 0)

# ring lines for the glass "tinnn"
ring = gobj('ring', None, d=.1)
for k in range(3):
    stroke(ring, ell(0, 0, .3 + k * .12, .3 + k * .12, 30, math.radians(-50), math.radians(50)), line='#FFF6D8', w=26, closed=False, la=.9)
    stroke(ring, ell(0, 0, .3 + k * .12, .3 + k * .12, 30, math.radians(130), math.radians(230)), line='#FFF6D8', w=26, closed=False, la=.9)
ring.scale = (0, 1, 0)

# ======================================================================= DAHROUR the rooster (faces +x)
R = {}
R['root'] = empty('R_root', d=.0)
R['hip'] = empty('R_hip', R['root'], 0, 1.0)
def r_leg(tag, d, col):
    th = empty('R_th' + tag, R['hip'], -.02, 0, d)
    g = gobj('R_thigh' + tag, th, d=0)
    stroke(g, [(-.035, 0), (.035, 0), (.03, -.5), (-.03, -.5)], line=INK, fill=col, w=16)
    kn = empty('R_kn' + tag, th, 0, -.5)
    g2 = gobj('R_shin' + tag, kn, d=0)
    stroke(g2, [(-.03, .02), (.03, .02), (.028, -.5), (-.028, -.5)], line=INK, fill=col, w=16)
    an = empty('R_an' + tag, kn, 0, -.5)
    f = gobj('R_foot' + tag, an, d=-.001)
    for ang in (-12, 0, 14):
        a = math.radians(ang)
        stroke(f, [(0, 0), (math.cos(a) * .26, math.sin(a) * .26 - .01), (math.cos(a) * .26, math.sin(a) * .26 - .035), (0, -.03)], line=INK, fill=col, w=14)
    stroke(f, [(0, 0), (-.12, -.01), (-.12, -.035), (0, -.03)], line=INK, fill=col, w=14)
    for o in (g, g2, f): boil(o, .05)
    return th, kn, an
R['thB'], R['knB'], R['anB'] = r_leg('B', .04, '#D99A2B')
R['thF'], R['knF'], R['anF'] = r_leg('F', -.06, '#F2B53A')
R['body'] = empty('R_bodyP', R['hip'], 0, 0)
R['tail'] = empty('R_tailP', R['body'], -.45, .35, .03)
tail = gobj('R_tail', R['tail'])
for i, (ang, c) in enumerate([(100, '#1F5F5B'), (122, '#2E8577'), (144, '#C2412F'), (166, '#2E8577'), (188, '#1F5F5B')]):
    a = math.radians(ang); L = .9 + (.15 if i == 2 else 0)
    tip = (math.cos(a) * L, math.sin(a) * L)
    stroke(tail, smooth_path([(0, 0), (tip[0] * .5 + math.cos(a + 1.57) * .14, tip[1] * .5 + math.sin(a + 1.57) * .14), tip,
                              (tip[0] * .5 - math.cos(a + 1.57) * .14, tip[1] * .5 - math.sin(a + 1.57) * .14)], 5), line=INK, fill=c, w=18)
boil(tail, .1)
body = gobj('R_body', R['body'], d=0)
stroke(body, smooth_path([(-.55, .25), (-.35, .62), (.1, .72), (.45, .62), (.62, .3), (.5, -.05), (.1, -.2), (-.35, -.12)], 7),
       line=INK, fill='#C8642B', w=26)
stroke(body, smooth_path([(.18, .55), (.5, .45), (.58, .2), (.42, -.04), (.15, .05), (.1, .3)], 6), line=None, fill='#EBA25E', w=0)  # puffed chest
boil(body, .1)
R['wing'] = empty('R_wingP', R['body'], -.05, .45, -.02)
wing = gobj('R_wing', R['wing'])
stroke(wing, smooth_path([(0, 0), (.25, -.05), (.18, -.3), (-.15, -.42), (-.42, -.32), (-.25, -.12)], 6), line=INK, fill='#9A4620', w=20)
stroke(wing, [(-.3, -.3), (-.05, -.2)], line=INK, w=12, closed=False); stroke(wing, [(-.25, -.37), (0, -.3)], line=INK, w=12, closed=False)
boil(wing, .08)
R['neck'] = empty('R_neckP', R['body'], .32, .55, -.01)
neck = gobj('R_neck', R['neck'])
stroke(neck, smooth_path([(-.16, 0), (-.08, .45), (.05, .62), (.2, .5), (.18, 0)], 6), line=INK, fill='#D9772F', w=22)
for k in range(4):
    stroke(neck, [(-.1 + k * .07, .15 + k * .07), (-.06 + k * .07, .3 + k * .07)], line='#F2A65A', w=20, closed=False, la=.8)
boil(neck, .08)
R['head'] = empty('R_headP', R['neck'], .05, .6, -.01)
head = gobj('R_head', R['head'])
stroke(head, smooth_path([(.0, .38), (.08, .5), (.16, .42), (.24, .53), (.3, .43), (.38, .5), (.4, .36), (.2, .3)], 4), line=INK, fill='#E03A2E', w=18)  # comb
stroke(head, ell(.17, .2, .22, .21, 30), line=INK, fill='#D9772F', w=24)
stroke(head, smooth_path([(.3, .02), (.38, -.12), (.3, -.22), (.22, -.1)], 5), line=INK, fill='#E03A2E', w=16)   # wattle
boil(head, .08)
R['beakL'] = empty('R_beakLP', R['head'], .34, .14, -.01)
bl = gobj('R_beakLow', R['beakL'])
stroke(bl, [(0, 0), (.46, .02), (0, -.07)], line=INK, fill='#E8A020', w=16)
bu = gobj('R_beakUp', R['head'], .34, .15, -.012)
stroke(bu, smooth_path([(0, .1), (.25, .06), (.52, .0), (.25, -.02), (0, -.02)], 4), line=INK, fill='#F5B731', w=18)
R['tip'] = empty('R_tip', R['head'], .86, .15, 0)
R['eye'] = empty('R_eyeP', R['head'], .24, .27, -.015)
ew = gobj('R_eyeW', R['eye']); stroke(ew, ell(0, 0, .085, .095, 20), line=INK, fill='#FFFFFF', w=14)
R['pupil'] = gobj('R_pupil', R['eye'], d=-.002); stroke(R['pupil'], ell(0, 0, .038, .045, 14), line=None, fill='#1C120C', w=0)
stroke(R['pupil'], ell(-.012, .015, .012, .012, 8), line=None, fill='#FFFFFF', w=0)
R['lid'] = gobj('R_lid', R['eye'], d=-.004)       # proud closed eye: lid + lash line
stroke(R['lid'], ell(0, .0, .092, .1, 20), line=None, fill='#D9772F', w=0)
stroke(R['lid'], smooth_path([(-.085, .0), (0, -.035), (.085, .0)], 4, False), line=INK, w=18, closed=False)
R['brow'] = gobj('R_brow', R['eye'], 0, .12, -.004)
stroke(R['brow'], [(-.09, 0), (.09, .03)], line=INK, w=22, closed=False)
R['stars'] = gobj('R_stars', R['head'], .2, .75, -.03)
for k in range(3):
    a = k * 2.1
    cx, cz = math.cos(a) * .35, math.sin(a) * .12
    stroke(R['stars'], [(cx + math.cos(i * math.pi / 5 - math.pi / 2) * (.08 if i % 2 == 0 else .035),
                         cz + math.sin(i * math.pi / 5 - math.pi / 2) * (.08 if i % 2 == 0 else .035)) for i in range(10)],
           line=INK, fill='#FFD84A', w=10)
R['stars'].scale = (0, 1, 0)

# ======================================================================= FALFEL the hedgehog (faces +x)
F = {}
F['root'] = empty('F_root', d=-.3)
for tag, x0, d in (('B', -.08, .02), ('F', .1, -.03)):
    ft = empty('F_foot' + tag, F['root'], x0, 0, d)
    g = gobj('F_footG' + tag, ft); stroke(g, ell(.03, .035, .075, .04, 12), line=INK, fill='#7A5233', w=14)
    F['foot' + tag] = ft
F['body'] = empty('F_bodyP', F['root'], 0, .3)
fb = gobj('F_body', F['body'])
spk = []
for i in range(17):                     # spiky back: from tail (bottom-left) over the top to the brow
    a = math.radians(215 - i * 9.4)
    r = .34 if i % 2 == 0 else .48
    spk.append((math.cos(a) * r * 1.05 - .02, math.sin(a) * r * .95))
stroke(fb, spk + [(.05, .26), (.18, .12), (.2, -.12), (-.05, -.26)], line=INK, fill='#6E4A2E', w=20)
stroke(fb, smooth_path([(-.05, -.26), (.2, -.2), (.36, -.06), (.42, .08), (.3, .22), (.12, .2), (.02, .0)], 6), line=INK, fill='#F1D3A6', w=20)
stroke(fb, smooth_path([(.36, .02), (.52, -.03), (.36, -.1)], 4), line=INK, fill='#F1D3A6', w=18)        # snout
stroke(fb, ell(.52, -.03, .04, .035, 10), line=None, fill='#1C120C', w=0)                               # nose
stroke(fb, ell(.2, -.05, .045, .03, 10), line=None, fill='#F39A8C', w=0, fa=.8)                          # blush
boil(fb, .1)
F['eye'] = empty('F_eyeP', F['body'], .27, .1, -.01)
few = gobj('F_eyeW', F['eye']); stroke(few, ell(0, 0, .065, .075, 16), line=INK, fill='#FFFFFF', w=12)
F['pupil'] = gobj('F_pupil', F['eye'], d=-.002); stroke(F['pupil'], ell(0, 0, .033, .04, 12), line=None, fill='#1C120C', w=0)
stroke(F['pupil'], ell(-.01, .014, .01, .01, 8), line=None, fill='#FFFFFF', w=0)
F['lid'] = gobj('F_lid', F['eye'], d=-.004)
stroke(F['lid'], ell(0, 0, .07, .08, 16), line=None, fill='#F1D3A6', w=0)
stroke(F['lid'], smooth_path([(-.065, 0), (0, -.03), (.065, 0)], 4, False), line=INK, w=16, closed=False)
F['spike'] = empty('F_spikeP', F['body'], .2, .24, -.005)        # crooked "idea" spike above the brow
sp = gobj('F_spike', F['spike'])
stroke(sp, smooth_path([(-.035, 0), (-.02, .14), (.06, .22), (.13, .2), (.04, .14), (.035, 0)], 4), line=INK, fill='#6E4A2E', w=16)
boil(sp, .05)
F['mouth'] = gobj('F_mouth', F['body'], .4, -.12, -.01)
stroke(F['mouth'], ell(0, 0, .06, .045, 14), line=INK, fill='#7A2A24', w=12)
F['mouth'].scale = (1, 1, .15)
F['arm'] = empty('F_armP', F['body'], .2, -.12, -.02)
fa_ = gobj('F_arm', F['arm']); stroke(fa_, smooth_path([(0, .03), (.12, .02), (.16, -.03), (.1, -.06), (0, -.03)], 4), line=INK, fill='#7A5233', w=14)
F['ball'] = gobj('F_ball', F['root'], 0, .27, -.01)
bpts = []
for i in range(26):
    a = i / 26 * 2 * math.pi; r = .27 if i % 2 == 0 else .2
    bpts.append((math.cos(a) * r, math.sin(a) * r))
stroke(F['ball'], bpts, line=INK, fill='#6E4A2E', w=18)
stroke(F['ball'], ell(.0, .0, .13, .13, 14), line=None, fill='#5A3B24', w=0)
stroke(F['ball'], [(-.1, .05), (.08, .1)], line='#A27650', w=14, closed=False)
boil(F['ball'], .05)
F['ball'].scale = (0, 1, 0)
F['motion'] = gobj('F_speed', F['root'], -.45, .27, .02)   # speed lines behind the ball
for k in range(3):
    stroke(F['motion'], [(-.1 - k * .05, -.15 + k * .15), (-.55 - k * .1, -.15 + k * .15)], line='#8E6A48', w=16, closed=False, la=.7)
F['motion'].scale = (0, 1, 0)

# ======================================================================= camera / world / render
cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
world = bpy.data.worlds.new('W'); scene.world = world
world.color = lin('#EDC98E')
r = scene.render; r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y = 1920, 1080
scene.eevee.taa_render_samples = 8
scene.view_settings.view_transform = 'Standard'
r.film_transparent = False

# ======================================================================= animation helpers
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def P(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
EASE = {'io': lambda x: 3 * x * x - 2 * x * x * x, 'in': lambda x: x * x * x, 'out': lambda x: 1 - (1 - x) ** 3,
        'lin': lambda x: x, 'hold': lambda x: 0., 'back': lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2}
def kp(t, keys):
    """keys: [(time, value[, ease-into-this-key]), ...] ; value can be number or tuple."""
    if t <= keys[0][0]: return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1][0], keys[i - 1][1]; t1, v1 = keys[i][0], keys[i][1]
            e = EASE[keys[i][2] if len(keys[i]) > 2 else 'io'](P(t, t0, t1))
            if isinstance(v0, tuple): return tuple(a + (b - a) * e for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * e
    return keys[-1][1]

def ik(hx, hz, fx, fz, L1=.5, L2=.5, knee_back=True):
    dx, dz = fx - hx, fz - hz; dist = min(math.hypot(dx, dz), L1 + L2 - 1e-4); dist = max(dist, .05)
    a = math.atan2(dz, dx)
    al = math.acos(clamp((L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist), -1, 1))
    th = a + (al if knee_back else -al)             # bird "knee" (ankle) points backwards
    kx, kz = hx + math.cos(th) * L1, hz + math.sin(th) * L1
    sh = math.atan2(fz - kz, fx - kx)
    return math.degrees(th) + 90, math.degrees(sh - th), math.degrees(-(sh + math.pi / 2))

EVENTS = {'steps': [], 'rolls': [], 'hits': []}
def footstep(t, ph_prev, ph):
    pass

# ======================================================================= character pose appliers
def rooster(t, x, face=-1, bob=0., lean=0., neck=0., headr=0., beak=0., look=(0, 0), lid=0., eyewide=1.,
            tail=0., wing=0., feet=None, legs_air=None, brow=0., stars=0., zoff=0.):
    """feet: ((fxB, fzB), (fxF, fzF)) foot targets in local coords (forward = +x), ground z=0."""
    pose(R['root'], x=x, z=zoff); R['root'].scale = (face, 1, 1)
    hipz = 1.0 + bob
    pose(R['hip'], z=hipz, rot=lean)
    if feet is None: feet = ((-.12, 0), (.14, 0))
    for tag, (fx, fz) in zip(('B', 'F'), feet):
        a1, a2, a3 = ik(-.02, 0, fx, fz - hipz)
        a1 -= lean
        pose(R['th' + tag], rot=a1); pose(R['kn' + tag], rot=a2); pose(R['an' + tag], rot=a3 + lean * 0)
    pose(R['tail'], rot=tail); pose(R['wing'], rot=wing)
    pose(R['neck'], rot=neck); pose(R['head'], rot=headr); pose(R['beakL'], rot=-beak)
    pose(R['pupil'], x=look[0] * .04, z=look[1] * .045)
    R['eye'].scale = (eyewide, 1, eyewide)
    R['lid'].scale = (1, 1, lid); R['lid'].location.z = .1 * (1 - lid)
    R['brow'].location.z = .12 + brow * .05; R['brow'].rotation_euler = (0, -math.radians(brow * 12), 0)
    pose(R['stars'], rot=t * 260); R['stars'].scale = (stars, 1, stars)

def hedgehog(t, x, face=1, bob=0., squash=1., tilt=0., look=(0, 0), lid=0., spike=0., mouth=.15, curl=0., roll=0.,
             arm=0., steps=0., speed=0., zoff=0.):
    pose(F['root'], x=x, z=zoff); F['root'].scale = (face, 1, 1)
    vis = 1 - curl
    F['body'].scale = (vis * (2 - squash) if vis else 0, 1, vis * squash if vis else 0)
    pose(F['body'], z=.3 + bob, rot=tilt)
    for tag, ph in (('B', 0), ('F', math.pi)):
        s = math.sin(steps * 2 * math.pi + ph)
        F['foot' + tag].location.x = (-.08 if tag == 'B' else .1) + s * .07
        F['foot' + tag].location.z = max(0, math.cos(steps * 2 * math.pi + ph)) * .05 * (1 if steps else 0)
        F['foot' + tag].scale = (vis, 1, vis)
    pose(F['pupil'], x=look[0] * .03, z=look[1] * .035)
    F['lid'].scale = (1, 1, lid); F['lid'].location.z = .08 * (1 - lid)
    pose(F['spike'], rot=-25 + spike * 45); F['spike'].scale = (1, 1, .75 + .4 * spike)
    F['mouth'].scale = (1, 1, mouth)
    pose(F['arm'], rot=arm)
    F['ball'].scale = (curl, 1, curl); pose(F['ball'], rot=roll)
    F['motion'].scale = (speed, 1, speed)

def aim(part, tx, tz=None):
    bpy.context.view_layer.update()
    p = part.matrix_world.translation
    R['root'].location.x += tx - p.x
    if tz is not None: R['root'].location.z += tz - p.z

def blink(t, t0, dur=.14):
    return 1.0 if t0 <= t < t0 + dur else 0.

def camera(x, z, scale):
    cam.location = (x, -20, z); cam_d.ortho_scale = scale

# ======================================================================= THE FILM (positions in world units)
# Table top is z = 0. Plate centre PLATE_X=4.6, istikan starts at 6.5, teapot at -2.6, sugar jar -5.4.
GLASS_HOME = 8.35
def date_on_plate(spin=0.):
    date.location = (PLATE_X, .3, .3); date.rotation_euler = (0, -math.radians(spin), 0); date.scale = (math.cos(math.radians(spin * 3)) if spin else 1, 1, 1)

def apply(t):
    # defaults each frame
    dust.scale = (0, 1, 0); ring.scale = (0, 1, 0); glass_refl.scale = (0, 1, 0); feather.scale = (0, 1, 0)
    R['root'].location.y = 0
    date.scale = (1, 1, 1); date.rotation_euler = (0, 0, 0)
    sway = math.sin(t * 2.3) * 4
    # ------------------------------------------------------------ 0–6  THE GUARD
    if t < 6:
        cs = kp(t, [(0, 0.), (1.9, 0.), (3.2, 1., 'io')])
        camera(lerp(4.75, 5.3, cs), lerp(.25, 1.4, cs), lerp(1.5, 6.6, cs))
        date_on_plate()
        # feather (rooster's wing tip) dusts the date: wing reaches toward plate
        dusting = P(t, .4, 1.6)
        wing_rot = kp(t, [(0, 0.), (.4, -75.), (.7, -55.), (.95, -78.), (1.2, -58.), (1.6, 0.)])
        rooster(t, 5.55, face=-1, bob=math.sin(t * 1.5) * .01, lean=-4 * (1 - P(t, 1.6, 2.2)), wing=wing_rot,
                neck=kp(t, [(0, -10.), (1.7, -10.), (2.6, 8.)]), headr=kp(t, [(0, -15.), (1.7, -15.), (2.7, 14.)]),
                look=(1, -.6) if t < 2.0 else (1, 0), lid=blink(t, 4.3), tail=sway)
        if .15 < t < 1.9:
            fk = P(t, .15, 1.9)
            feather.scale = (1, 1, 1)
            fxk = kp(t, [(.15, 6.0), (.55, 4.85), (.8, 4.95), (1.0, 4.82), (1.2, 4.95), (1.9, 6.2, 'in')])
            feather.location = (fxk, .1, .48 + math.sin(t * 14) * .03)
            feather.rotation_euler = (0, -math.radians(-12 + math.sin(t * 14) * 14), 0)
        if .9 < t < 1.9:  # dust mote flies off
            k = P(t, .9, 1.9); dust.scale = (1, 1, 1); dust.location = (PLATE_X - .05 - k * .5, .25, .42 + k * .35 - k * k * .1)
        # falfel peeks over the table edge (in front of the table: d=-.3, rises from below)
        rise = kp(t, [(0, -.75), (3.0, -.75), (3.6, -.18, 'out')])
        lookx = kp(t, [(3.6, (1., -.3)), (4.2, (1., -.3)), (4.4, (1., .6)), (4.9, (1., .6)), (5.0, (1., -.3)), (5.3, (1., .6))])
        hedgehog(t, 3.25, face=1, zoff=rise, look=lookx, spike=kp(t, [(5.35, 0.), (5.6, 1., 'back')]), lid=blink(t, 5.0, .1))
        F['root'].location.y = 1.3          # behind the table: only the head shows over the edge
        spoon.location = (3.6, .7, .02); spoon.rotation_euler = (0, 0, 0)          # lying behind the plate
        glass.location = (6.55, .2, 0); glass.rotation_euler = (0, 0, 0)
        return
    # ------------------------------------------------------------ 6–13  ATTEMPT ONE: THE SPOON
    if t < 13:
        camera(5.0, 1.3, 6.6)
        glass.location = (6.55, .2, 0); glass.rotation_euler = (0, 0, 0)
        F['root'].location.y = 1.3 if t < 6.55 else .8
        # falfel climbs up behind the plate (6.0-6.6), takes the spoon, slides it toward the date
        fx = kp(t, [(6, 3.25), (6.6, 3.05)])
        fz = kp(t, [(6, -.18), (6.6, 0., 'out')])
        pull = kp(t, [(6.8, 0.), (8.0, 1.), (8.55, .82), (10.2, .82)])
        sx = lerp(3.45, 4.17, pull)
        # spoon: bowl reaches the date at pull=1. pinned at 8.6 by rooster's toe on the bowl-end
        if t < 10.2:
            spoon.location = (sx + (0 if t < 8.6 else 0), .55, .1); spoon.rotation_euler = (0, 0, 0)
            # date pulled a little toward the bowl before the pin
            dx = -kp(t, [(8.0, 0.), (8.55, .12)])
            date.location = (PLATE_X + dx, .3, .3)
        tug = math.sin(t * 22) * .03 if 9.0 < t < 10.2 else 0
        steps_ph = t * 3 if 6.0 < t < 6.6 else 0
        if t < 10.2:
            hedgehog(t, fx - (.25 if t > 9.0 else 0) * P(t, 9.0, 9.4) + tug, face=1, zoff=fz, steps=steps_ph,
                     tilt=kp(t, [(9.0, 0.), (9.4, -18.)]), squash=kp(t, [(9.0, 1.), (9.4, .9)]),
                     look=(1, 0) if t < 9.6 else (-1, .5), arm=kp(t, [(6.6, 0.), (6.9, -10.), (9.0, -10.), (9.4, 20.)]),
                     spike=kp(t, [(6, 1.), (6.8, .6), (9.0, .6), (9.3, 1.)]), mouth=.15 if t < 9.2 else .8,
                     lid=blink(t, 7.2))
            if t > 9.4: F['body'].location.z += abs(math.sin(t * 22)) * .02
        else:
            # rooster lifts his foot: falfel flies backwards rolling, off the table edge? no: tumbles back to 2.6
            k = P(t, 10.2, 11.2)
            hedgehog(t, lerp(2.85, 1.9, EASE['out'](k)), face=1, curl=1 if k < .95 else 1 - P(t, 11.2, 11.5),
                     roll=k * 540, zoff=math.sin(k * math.pi) * .45, speed=0)
            if t > 11.5:
                hedgehog(t, 1.9, face=1, look=(1, -.2), lid=blink(t, 12.2), spike=0., tilt=sway * .5, squash=1 + .06 * math.sin(t * 9) * (1 - P(t, 11.5, 12.3)))
        # rooster: never turns; pins spoon at 8.6 with front toe, lifts at 10.2
        pin = kp(t, [(8.2, 0.), (8.6, 1.)])
        lift = kp(t, [(10.1, 0.), (10.3, 1., 'out'), (10.9, 0.)])
        ffx = lerp(.14, .5, pin)                    # toe on the spoon tip (world x≈5.05)
        feet = ((-.12, 0), (ffx, .05 * pin + lift * .45))
        rooster(t, 5.55, face=-1, feet=feet, bob=-.1 * pin, neck=8, headr=14 + (6 if 8.4 < t < 10 else 0), lid=blink(t, 7.6) if t < 11.9 else
                kp(t, [(11.9, 0.), (12.15, 1.)]), look=(-1, 0) if t < 10.2 else (1, -1), tail=sway, brow=1 if t > 11.9 else 0,
                lean=-3 * pin, beak=0)
        if t >= 10.2:
            # spoon springs and lands balanced on the plate rim like a see-saw (pivot at rim x=5.35)
            k = P(t, 10.2, 10.9)
            ang_end = 14.0   # handle up on the left, bowl down on the right
            spoon.location = (lerp(sx, 5.35, EASE['out'](k)), .55, lerp(.1, .2, k) + math.sin(k * math.pi) * .6)
            spoon.rotation_euler = (0, -math.radians(lerp(0, -374, EASE['out'](k))), 0)
            # date spins on the plate like a top, rooster stops it with the beak tip at 11.6
            spin = 0 if t < 10.25 else (720 * (1 - P(t, 10.25, 11.6)) ** 2 if t < 11.6 else 0)
            date.location = (PLATE_X, .3, .3)
            date.scale = (abs(math.cos(math.radians((t - 10.25) * 1400 * (1 - P(t, 10.25, 11.6))))) * .85 + .15 if t < 11.6 else 1, 1, 1)
            if 11.3 < t < 12.0:   # beak taps the date
                pass
        # beak touch: neck/head dip
        if 11.2 < t < 12.0:
            dip = math.sin(P(t, 11.2, 11.9) * math.pi)
            rooster(t, 5.55, face=-1, neck=8 + dip * 38, headr=14 + dip * 22, lid=0 if t < 11.9 else 1, tail=sway, look=(1, -1))
        if t >= 12.0:
            rooster(t, 5.55, face=-1, neck=kp(t, [(12, 8.), (12.3, -12.)]), headr=kp(t, [(12, 14.), (12.3, -28.)]),
                    lid=1., tail=sway + 10, bob=.04 * P(t, 12, 12.3), brow=1)   # chin up, eyes closed - proud
        return
    # ------------------------------------------------------------ 13–21  THE ISTIKAN
    if t < 21:
        F['root'].location.y = -.3
        # rooster still proud with eyes shut until 14.0
        proud = t < 14.05
        # falfel dashes in (13.0-13.6), snatches date (13.65), turns to run (13.8-14.0)
        if t < 14.3:
            fx = kp(t, [(13.0, 1.9), (13.6, 4.15, 'in')])
            hedgehog(t, fx, face=1, steps=t * 6 if t < 13.6 else 0, speed=0, look=(1, -.3), spike=1,
                     arm=kp(t, [(13.6, 0.), (13.7, -40.)]), tilt=kp(t, [(13.0, -12.), (13.6, -6.), (13.8, 4.)]))
            if t < 13.65:
                date.location = (PLATE_X, .3, .3)
            else:
                date.location = (F['root'].location.x + .32, -.35, .26)
            # run right with the date (under the rooster's beak - cheeky)
            if t > 13.8:
                hedgehog(t, lerp(4.15, 6.6, EASE['in'](P(t, 13.8, 14.3))), face=1, steps=t * 7, arm=-40, look=(1, 0), spike=1)
                date.location = (F['root'].location.x + .32, -.35, .26)
        else:
            # falfel under the upside-down istikan at x=6.6, sits and eats calmly
            hedgehog(t, 6.6, face=-1 if t < 19.2 else -1, look=kp(t, [(14.3, (1., 0.)), (15.0, (1., 0.)), (15.3, (-1., .2))]),
                     arm=-40 if t < 20.2 else -55, spike=.3, lid=blink(t, 17.4),
                     mouth=kp(t, [(20.1, .15), (20.5, 1.)]), bob=-.04, squash=.95)
            date.location = (6.6 - .32, -.35, .26)
            # waves at the rooster with the free paw (we tilt the arm) 19.2-20.0
            if 19.2 < t < 20.0:
                pose(F['arm'], rot=-60 + math.sin(t * 18) * 30)
                date.location = (6.6 - .25, -.35, .2)
            if t > 20.0:
                date.location = (6.6 - .38, -.35, .3)
        # glass flip: rooster grabs the istikan with his beak at 14.05 and slams it upside down over falfel 14.3
        if t < 14.05:
            glass.location = (6.55, .2, 0); glass.rotation_euler = (0, 0, 0)
        elif t < 14.35:
            k = EASE['in'](P(t, 14.05, 14.35))
            glass.location = (lerp(6.55, 6.6, k), -.45, 1.2 * math.sin(k * math.pi) + k * 1.5)
            glass.rotation_euler = (0, -math.radians(180 * k), 0)
        else:
            glass.location = (6.6, -.45, 1.5 + (math.sin((t - 14.35) * 40) * .03 * (1 - P(t, 14.35, 14.7))))
            glass.rotation_euler = (0, -math.radians(180), 0)
        # rooster
        if proud:
            rooster(t, 5.55, face=-1, neck=-12, headr=-28, lid=1, tail=sway + 10, bob=.04, brow=1)
            if t > 13.75:   # one eye pops open
                rooster(t, 5.55, face=-1, neck=-12, headr=-28, lid=0, eyewide=1.3, tail=sway, bob=.04, look=(-1, -1))
        elif t < 15.0:
            k = P(t, 14.05, 14.4)
            rooster(t, 5.55, face=1, neck=lerp(-12, 40, k), headr=lerp(-28, 30, k), lean=-12 * k, tail=sway,
                    look=(1, -1), brow=-1 if t > 14.4 else 0, eyewide=1.1)
            if t > 14.4:   # satisfied, struts a step
                rooster(t, 5.55, face=1, neck=kp(t, [(14.4, 40.), (14.8, 0.)]), headr=kp(t, [(14.4, 30.), (14.8, -10.)]),
                        tail=sway, lid=kp(t, [(14.6, 0.), (14.85, 1.)]), brow=1)
        else:
            # 15.0-16.2 bends down slowly to peer through the glass; music stops at 16.2
            bend = kp(t, [(15.0, 0.), (16.2, 1.)])
            camK = kp(t, [(15.6, 0.), (16.4, 1.)])
            rooster(t, lerp(5.55, 5.85, bend), face=1, lean=-42 * bend, neck=lerp(0, 78, bend), headr=lerp(-10, -48, bend),
                    feet=((-.3, 0), (.2, 0)), bob=-.22 * bend, tail=sway, look=(1, -.6),
                    eyewide=kp(t, [(16.2, 1.), (18.4, 1.), (18.7, 1.55, 'back')]), lid=blink(t, 17.9),
                    brow=kp(t, [(18.4, 0.), (18.7, 1.5)]))
            if t > 15.4:
                bpy.context.view_layer.update(); e0 = R['eye'].matrix_world.translation.copy(); kk = P(t, 15.4, 16.2)
                aim(R['eye'], lerp(e0.x, 6.0, kk), lerp(e0.z, .95, kk))
        if t < 15.6:
            camera(5.6, 1.3, 6.6)
        else:
            k = kp(t, [(15.6, 0.), (16.4, 1.)])
            camera(lerp(5.6, 6.5, k), lerp(1.3, .62, k), lerp(6.6, 2.5, k))
        return
    # ------------------------------------------------------------ 21–32  THE CHASE (wide side shot)
    if t < 32:
        if 25.15 <= t < 29.85: camera(-.6, 1.15, 5.6)      # medium shot for the stuck-head gag
        else: camera(1.25, 1.75, 14.5)
        F['root'].location.y = -.3
        # 21.0 rooster yanks the glass up and puts it down upright at the far right
        if t < 21.6:
            k = P(t, 21.0, 21.6)
            glass.location = (lerp(6.6, GLASS_HOME, EASE['io'](k)), -.45 if k < .5 else .2, 1.5 * (1 - k) + math.sin(k * math.pi) * 1.4)
            glass.rotation_euler = (0, -math.radians(180 * (1 - EASE['io'](k))), 0)
        else:
            glass.location = (GLASS_HOME, .2, 0); glass.rotation_euler = (0, 0, 0)
        # falfel: curls with the date at 21.2 and rolls left, under the teapot handle (x≈-1.4) to the sugar jar,
        # bounces (25.6) and rolls back right, under the stuck rooster, to the right table edge (31.6)
        X = kp(t, [(21.15, 6.6), (21.45, 6.6), (25.5, -4.75, 'lin'), (25.75, -4.6, 'out'), (26.1, -4.6), (31.4, 7.55, 'in'), (31.6, 7.6, 'out')])
        rolling = 21.3 < t < 31.6
        d_ = 1 if (t < 25.6) else -1
        roll_ang = -(X - 6.6) / .27 * 57.3
        if rolling:
            hedgehog(t, X, face=1, curl=1, roll=roll_ang, speed=1 if abs(X - kp(t + .04, [(21.15, 6.6), (21.45, 6.6), (25.5, -4.75, 'lin'), (25.75, -4.6, 'out'), (26.1, -4.6), (31.4, 7.55, 'in'), (31.6, 7.6, 'out')])) > .03 else 0)
            F['root'].scale = (-d_, 1, 1)   # speed lines trail behind
            date.scale = (0, 1, 0)          # hugged inside the ball
        else:
            hedgehog(t, X, face=-1, arm=-40, spike=1, look=(1, 0), curl=kp(t, [(21.0, 0.), (21.3, 1.)]))
            date.location = (X - .32, -.35, .26)
        # rooster
        if t < 21.6:
            rooster(t, lerp(5.85, 6.3, P(t, 21, 21.3)), face=1, neck=30, headr=25, lean=-10, eyewide=1.4, tail=sway, look=(1, -1))
        elif t < 24.6:   # chase left, big strides
            k = P(t, 21.6, 24.6)
            x = lerp(6.3, -.15, EASE['in'](P(t, 21.6, 22.4)) * .12 + k * .88)
            ph = (t - 21.6) * 3.2
            fb = (math.sin(ph * 2 * math.pi) * .45 - .05, max(0, math.cos(ph * 2 * math.pi)) * .35)
            ff = (-math.sin(ph * 2 * math.pi) * .45 - .05, max(0, -math.cos(ph * 2 * math.pi)) * .35)
            rooster(t, x, face=-1, feet=(fb, ff), lean=-18, neck=-35, headr=10, bob=-.08 + abs(math.sin(ph * 2 * math.pi)) * .1,
                    tail=sway * 2 + 15, wing=-30 + math.sin(t * 20) * 25, look=(1, -.5), beak=10)
        elif t < 29.6:
            # dives to follow under the handle: head jams at 24.9 under the handle; body tips up, legs keep running in air
            jam = P(t, 24.6, 24.9)
            x = lerp(-.15, -.55, EASE['out'](jam))
            air = kp(t, [(24.9, 0.), (25.2, 1.)])
            ph = (t - 21.6) * 3.2
            ampB = 1 - P(t, 27.6, 27.75)        # back leg stops first
            ampF = 1 - P(t, 28.25, 28.4)        # then the front one
            fb = (lerp(math.sin(ph * 2 * math.pi) * .45 - .1, -.55 + math.sin(ph * 2 * math.pi) * .3 * ampB, air), lerp(max(0, math.cos(ph * 2 * math.pi)) * .35, .55 + math.cos(ph * 2 * math.pi) * .2 * ampB, air))
            ff = (lerp(-math.sin(ph * 2 * math.pi) * .45 + .05, -.35 - math.sin(ph * 2 * math.pi) * .3 * ampF, air), lerp(max(0, -math.cos(ph * 2 * math.pi)) * .35, .65 - math.cos(ph * 2 * math.pi) * .2 * ampF, air))
            rooster(t, x, face=-1, feet=(fb, ff), lean=lerp(-18, -62, air), neck=lerp(-35, -70, jam), headr=lerp(10, 25, jam),
                    bob=lerp(-.08, -.05, air), zoff=0, tail=sway * (2 - air) + 15, wing=-20,
                    look=(0, 0), beak=0, lid=max(blink(t, 28.85, .12), blink(t, 29.15, .12)), eyewide=1.0)
            if t > 27.4: R['wing'].rotation_euler = (0, 0, 0)
            if jam > 0:
                bpy.context.view_layer.update(); h0 = R['head'].matrix_world.translation.copy()
                aim(R['head'], lerp(h0.x, -1.3, jam))
        elif t < 30.3:   # yanked back (head pops out), stumbles, shakes head
            k = P(t, 29.6, 29.9)
            rooster(t, lerp(-.55, .15, EASE['out'](k)), face=-1, lean=lerp(-62, 12, EASE['back'](k)), neck=lerp(-70, 0, k),
                    headr=math.sin(t * 40) * 15 * (1 - P(t, 29.9, 30.3)), zoff=0, tail=sway, eyewide=1.2,
                    feet=((-.12, 0), (.14, 0)), look=(math.sin(t * 30), 0), stars=1 - P(t, 29.9, 30.3))
        else:   # spots falfel on the right, dashes after him
            k = P(t, 30.6, 32.0)
            x = lerp(.15, 4.2, EASE['in'](k))
            ph = (t - 30.6) * 3.6
            fb = (math.sin(ph * 2 * math.pi) * .45 * (k > 0) - .05, max(0, math.cos(ph * 2 * math.pi)) * .35 * (k > 0))
            ff = (-math.sin(ph * 2 * math.pi) * .45 * (k > 0) - .05, max(0, -math.cos(ph * 2 * math.pi)) * .35 * (k > 0))
            rooster(t, x, face=1, feet=(fb, ff), lean=-18 * (k > 0), neck=-25 if k > 0 else 0, headr=10, eyewide=1.4 if t < 30.6 else 1,
                    tail=sway * 2 + 15, wing=-30 + math.sin(t * 20) * 25 * (k > 0), look=(1, 0), brow=-1)
        spoon.location = (5.35, .55, .2); spoon.rotation_euler = (0, -math.radians(-14), 0)
        R['root'].location.y = .9      # behind the teapot handle during the chase
        if t < 21.3: date.location = (F['root'].location.x - .32, -.35, .26)
        return
    # ------------------------------------------------------------ 32–39  THE TRAP (see-saw spoon)
    if t < 39:
        F['root'].location.y = -.3
        glass.location = (GLASS_HOME, .2, 0); glass.rotation_euler = (0, 0, 0)
        camera(6.3, 1.55, 6.8)
        # falfel uncurls at the edge (x=7.6) - stops dead; the date pops out, arcs back and rolls into the spoon bowl (x≈6.1)
        unc = P(t, 32.0, 32.25)
        hedgehog(t, 7.6 + math.sin(min(1, P(t, 32, 32.4)) * math.pi * 3) * .03, face=-1, curl=1 - unc, roll=0,
                 look=kp(t, [(32.3, (1., 0.)), (32.9, (1., -.3)), (34.1, (1., -.3)), (34.3, (1., 1.))]),
                 arm=-40 if t < 32.3 else -10, spike=kp(t, [(32.2, 1.), (32.5, .3)]), tilt=kp(t, [(32.0, 10.), (32.3, -6.), (32.5, 0.)]),
                 mouth=kp(t, [(35.7, .15), (35.9, .9)]), bob=0)
        # spoon: bowl down at right (x≈6.15), handle up left. rooster stamps handle at 34.0 -> flips
        flip = kp(t, [(34.0, 0.), (34.12, 1., 'out')])
        spoon.location = (5.35, .55, .2); spoon.rotation_euler = (0, -math.radians(-14 + 26 * flip), 0)
        # date path
        bowl_x, bowl_z = 6.15, .1
        if t < 32.3:
            date.location = (7.6 - .32, -.35, .26)
        elif t < 32.9:
            k = P(t, 32.3, 32.9)
            date.location = (lerp(7.28, 6.55, k), -.35, .26 + math.sin(k * math.pi) * .55)
            date.rotation_euler = (0, -math.radians(k * 400), 0)
        elif t < 33.3:
            k = EASE['out'](P(t, 32.9, 33.3))
            date.location = (lerp(6.55, bowl_x, k), .45, lerp(.2, bowl_z, k)); date.rotation_euler = (0, -math.radians(400 + k * 200), 0)
        elif t < 34.0:
            date.location = (bowl_x, .45, bowl_z + math.sin(t * 30) * .01 * (1 - P(t, 33.3, 33.6)))
        else:
            # launched: up out of frame and back down onto falfel's crooked spike at 39.0
            k = P(t, 34.0, 39.0)
            peak = 7.5
            # parabola timed: up fast, long hang, down
            z = bowl_z + peak * math.sin(min(1, k) * math.pi) ** .8
            xx = lerp(bowl_x, 7.82, k)
            if k > .5: z = lerp(bowl_z + peak, .87, EASE['in'](P(k, .5, 1.0)))
            date.location = (xx, -.4, z); date.rotation_euler = (0, -math.radians(k * 1100), 0)
        # rooster arrives 33.6, stamps on the handle (x≈4.65) 34.0, then both watch the date go up
        if t < 33.95:
            k = P(t, 32.0, 33.9)
            x = lerp(3.5, 4.75, EASE['out'](k))
            ph = (t - 30.6) * 3.6
            amp = 1 - P(t, 33.5, 33.9)
            fb = (math.sin(ph * 2 * math.pi) * .45 * amp - .05, max(0, math.cos(ph * 2 * math.pi)) * .35 * amp)
            ff = (-math.sin(ph * 2 * math.pi) * .45 * amp - .05, max(0, -math.cos(ph * 2 * math.pi)) * .35 * amp)
            if t > 33.6: ff = (lerp(ff[0], -.3, P(t, 33.6, 33.95)), lerp(ff[1], .55, P(t, 33.6, 33.95)))
            rooster(t, x, face=1, feet=(fb, ff), lean=-18 * amp, neck=-25 * amp, headr=10, tail=sway * 2 + 15, look=(1, 0), brow=-1)
        else:
            up = kp(t, [(34.15, 0.), (35.9, 1.)])        # heads rise together, same speed
            mouth = kp(t, [(35.7, 0.), (35.9, 1.)])
            stomp = kp(t, [(33.95, .5), (34.05, .04)])
            rooster(t, 4.75, face=1, feet=((-.12, 0), (-.3, stomp)), neck=lerp(0, 45, up), headr=lerp(0, 40, up),
                    look=(.3, 1) if up > .05 else (1, 0), beak=lerp(0, 28, mouth), tail=sway, lean=lerp(0, 8, up))
            # falfel tilts his head up in sync
            pose(F['body'], rot=lerp(0, 34, up))
            F['root'].scale = (-1, 1, 1)
            pose(F['pupil'], x=0, z=.035)
        return
    # ------------------------------------------------------------ 39–45  THE PUNCHLINE
    F['root'].location.y = -.3
    glass.location = (GLASS_HOME, .2, 0); glass.rotation_euler = (0, 0, 0)
    spoon.location = (5.35, .55, .2); spoon.rotation_euler = (0, -math.radians(12), 0)
    camera(kp(t, [(39, 6.3), (40.5, 6.9)]), kp(t, [(39, 1.55), (40.5, 1.2)]), kp(t, [(39, 6.8), (40.5, 4.8)]))
    fx = 7.6
    # falfel: date lands on the crooked spike at 39.0, he jolts; looks left (39.6) & right (40.2) - date moves with him
    look_turn = kp(t, [(39.4, 0.), (39.6, -1.), (40.0, -1.), (40.2, 1.), (40.6, 1.), (40.8, -1.), (41.15, -1.), (41.35, 1.)])
    face = -1 if look_turn <= 0 else 1
    duck = kp(t, [(41.85, 0.), (42.05, 1., 'out'), (42.6, 1.), (42.9, .4)])
    spike_up = kp(t, [(41.35, 0.), (41.55, 1., 'back')])
    hedgehog(t, fx, face=face, bob=-.15 * duck + (.06 * math.sin(P(t, 39.0, 39.3) * math.pi)), squash=1 - .25 * duck + .08 * math.sin(P(t, 39, 39.3) * math.pi),
             tilt=lerp(0, 25, duck), look=(1, -1) if duck > .5 else (1, .3), spike=spike_up,
             eyewide=None if False else 0, mouth=kp(t, [(43.2, .15), (43.35, 1.), (43.6, .3), (43.9, .6), (44.1, .2)]),
             lid=kp(t, [(43.8, 0.), (44.05, 1.)]), arm=kp(t, [(41.9, 0.), (42.1, -40.)]))
    if t > 43.75:   # chin up, eyes closed - the rooster's proud pose, copied
        pose(F['body'], rot=-22, z=.32)
    # date: rides the spike until the duck at 42.0, then slides into the paws, then eaten
    spike_w = F['spike'].matrix_world if False else None
    if t < 42.0:
        sx_ = fx + face * (.2 + .06)
        date.location = (sx_, -.36, .3 + .45 + (.06 * math.sin(P(t, 39.0, 39.3) * math.pi)) - .15 * duck)
        date.rotation_euler = (0, -math.radians(15 * face), 0)
    elif t < 42.2:
        k = P(t, 42.0, 42.2)
        date.location = (fx + face * lerp(.26, .4, k), -.36, lerp(.6, .22, k))
    else:
        date.location = (fx + face * .38, -.36, .22 + .05 * (1 - duck))
        if t > 43.75: date.location = (fx + face * .44, -.36, .38)
        bite = P(t, 43.35, 43.4)
        date.scale = (1 - .45 * bite, 1, 1)
    # reflection in the istikan: visible as soon as falfel faces the glass at 40.2, clearest at 41.15-41.9
    glass_refl.location.z = .5
    refl = kp(t, [(40.1, 0.), (40.3, .7), (40.75, .7), (40.85, .2), (41.2, 1.), (41.95, 1.), (42.05, 0.)])
    glass_refl.scale = (refl, 1, refl); glass_refl.location = (-.02 + .03 * math.sin(t * 2), -.01, .45)
    # rooster: spots it at 40.7, winds up 41.2-41.85, pecks 41.85-42.05 -> beak hits the glass at 42.05 TINNN
    wind = kp(t, [(41.2, 0.), (41.8, 1.)])
    peck = kp(t, [(41.85, 0.), (42.05, 1., 'in')])
    hit = t >= 42.05
    rx = 6.55
    vib = math.sin(t * 90) * 4 * (1 - P(t, 42.05, 43.0)) if hit else 0
    rooster(t, rx + .2 * peck, face=1, neck=lerp(lerp(-10, 22, wind), -48, peck) + vib, headr=lerp(lerp(-5, 35, wind), -15, peck),
            lean=lerp(lerp(0, 10, wind), -28, peck), eyewide=kp(t, [(40.6, 1.), (40.8, 1.4, 'back'), (41.2, 1.)]),
            look=(1, -.3) if t < 42.05 else (math.sin(t * 25) * .7, .2), tail=sway, stars=kp(t, [(42.2, 0.), (42.4, 1.)]),
            brow=-1 if 41.2 < t < 42.05 else 0, lid=kp(t, [(44.2, 0.), (44.4, .6)]))
    if peck > 0: aim(R['tip'], lerp(R['tip'].matrix_world.translation.x, GLASS_HOME - .42, peck))
    if hit:
        k = P(t, 42.05, 42.9)
        ring.scale = (lerp(.6, 1.6, k), 1, lerp(.6, 1.6, k)) if k < 1 else (0, 1, 0)
        ring.location = (GLASS_HOME - .35, -.5, .95)
        glass.rotation_euler = (0, -math.radians(math.sin((t - 42.05) * 50) * 6 * (1 - k)), 0)

def lerp(a, b, x): return a + (b - a) * x

# hedgehog() signature tolerates an unused kw from the punchline section
_hh = hedgehog
def hedgehog(t, x, **kw):
    kw.pop('eyewide', None); return _hh(t, x, **kw)

# ======================================================================= bake every frame
def animated():
    objs = [cam, date, spoon, glass, glass_refl, dust, ring, feather]
    objs += [o for o in R.values()] + [o for o in F.values()]
    return list(dict.fromkeys(objs))

def bake():
    objs = animated(); last = {}
    for f in range(NF):
        apply(f / FPS)
        for o in objs:
            for prop in ('location', 'rotation_euler', 'scale'):
                v = tuple(round(x, 5) for x in getattr(o, prop)); k = (o.name, prop)
                if f == 0 or last.get(k) != v:
                    o.keyframe_insert(prop, frame=f); last[k] = v
        v = round(cam_d.ortho_scale, 5)
        if f == 0 or last.get('os') != v: cam_d.keyframe_insert('ortho_scale', frame=f); last['os'] = v
    for o in objs + [cam_d]:
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def collect_events():
    """foot contacts of the rooster and rolling spans of the hedgehog for the sound pass"""
    prevz = {}
    steps = []; roll = []; was_roll = False
    for f in range(NF):
        t = f / FPS; apply(t); bpy.context.view_layer.update()
        for tag in ('B', 'F'):
            z = R['an' + tag].matrix_world.translation.z
            if tag in prevz and prevz[tag] > .04 and z <= .04: steps.append(round(t, 3))
            prevz[tag] = z
        rolling = F['ball'].scale.x > .5 and F['motion'].scale.x > .5
        if rolling and not was_roll: roll.append([round(t, 3), None])
        if not rolling and was_roll: roll[-1][1] = round(t, 3)
        was_roll = rolling
    if roll and roll[-1][1] is None: roll[-1][1] = DUR
    json.dump(dict(steps=steps, rolls=roll), open(os.path.join(HERE, 'events.json'), 'w'), indent=1)

collect_events()
bake()
if '--save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'akhir_tamra.blend')); print('SAVED blend')
i = 0
while i < len(ARGS):
    a = ARGS[i]
    if a == '--still':
        t = float(ARGS[i + 1]); scene.frame_set(int(round(t * FPS)))
        r.resolution_percentage = int(os.environ.get('PCT', '50'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 's_%05.2f.png' % t)
        bpy.ops.render.render(write_still=True); i += 2; continue
    if a == '--anim':
        r.resolution_percentage = int(os.environ.get('PCT', '100'))
        r.filepath = os.path.join(os.environ.get('OUT', HERE), 'f')
        r.image_settings.file_format = 'PNG'; r.use_overwrite = False; r.use_placeholder = True
        scene.frame_start = int(os.environ.get('START', '0')); scene.frame_end = int(os.environ.get('END', str(NF - 1)))
        bpy.ops.render.render(animation=True)
    i += 1
