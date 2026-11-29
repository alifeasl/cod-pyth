"""Shared Grease Pencil drawing kit, painted Basra-kitchen set and the two character rigs for «آخر تمرة» (v2).
Design follows the approved reference: long S-necked rooster with heavy-lidded mischievous eyes, curved yellow
beak and big comb; round spiky hedgehog with long snout, black ball nose and puffy pink cheeks.
Outlines are warm brown ink with thick/thin pressure; colours are flat gouache with painted shade shapes.
"""
import bpy, math, random
from mathutils import Vector

random.seed(21)
INK = '#2E1A10'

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

def scene(): return bpy.context.scene

def empty(name, parent=None, x=0., z=0., d=0.):
    o = bpy.data.objects.new(name, None); scene().collection.objects.link(o)
    o.empty_display_size = .1
    if parent: o.parent = parent
    o.location = (x, d, z); return o

def gobj(name, parent=None, x=0., z=0., d=0.):
    gd = bpy.data.grease_pencils.new(name); gd.stroke_depth_order = '2D'
    o = bpy.data.objects.new(name, gd); scene().collection.objects.link(o)
    lay = gd.layers.new('L'); lay.frames.new(0)
    if parent: o.parent = parent
    o.location = (x, d, z); return o

def stroke(o, pts, line=INK, fill=None, w=24, closed=True, la=1., fa=1., wob=.004, taper=True, thin_ends=True):
    m = gmat(line if (line and w > 0) else None, fill, la, fa)
    mats = o.data.materials
    names = [x.name for x in mats if x]
    if m.name not in names: mats.append(m)
    idx = [x.name for x in mats].index(m.name)
    s = o.data.layers[0].frames[0].strokes.new()
    s.material_index = idx; s.line_width = max(1, int(w)); s.use_cyclic = closed
    n = len(pts); s.points.add(n); ph = random.random() * 6.28
    for i, (x, z) in enumerate(pts):
        s.points[i].co = (x + (random.random() - .5) * wob, 0, z + (random.random() - .5) * wob)
        p = 1.
        if taper:   # brush-like thick/thin
            p = .55 + .6 * math.sin(i / max(1, n - 1) * math.pi * (2 if closed else 1) + ph) ** 2
        if not closed and thin_ends:
            p *= min(1, (i + 1) / 4, (n - i) / 4)
        s.points[i].pressure = p; s.points[i].strength = 1
    return s

def cr(ctrl, n=8, closed=True):
    """Catmull-Rom spline through control points."""
    pts = []; m = len(ctrl); rng = m if closed else m - 1
    for i in range(rng):
        p0 = ctrl[(i - 1) % m] if closed or i > 0 else ctrl[0]
        p1 = ctrl[i]; p2 = ctrl[(i + 1) % m]
        p3 = ctrl[(i + 2) % m] if closed or i + 2 < m else ctrl[-1]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            pts.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                                   (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    if not closed: pts.append(ctrl[-1])
    return pts

def ell(cx, cz, rx, rz, n=36, a0=0., a1=None, rot=0.):
    full = a1 is None; a1 = 2 * math.pi if full else a1
    out = []
    for i in range(n + (0 if full else 1)):
        a = a0 + (a1 - a0) * i / n
        x, z = rx * math.cos(a), rz * math.sin(a); c, s = math.cos(rot), math.sin(rot)
        out.append((cx + x * c - z * s, cz + x * s + z * c))
    return out

def tube(path, r0, r1, n=10):
    """closed outline around a centre-line with tapering radius (necks, limbs, beaks)"""
    c = cr(path, n, False); L = len(c); left = []; right = []
    for i, (x, z) in enumerate(c):
        a = c[max(0, i - 1)]; b = c[min(L - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]; ln = math.hypot(dx, dz) or 1
        nx, nz = -dz / ln, dx / ln; r = r0 + (r1 - r0) * i / (L - 1)
        left.append((x + nx * r, z + nz * r)); right.append((x - nx * r, z - nz * r))
    return left + right[::-1]

def boil(o, amt=.08, step=3):
    md = o.grease_pencil_modifiers.new('boil', 'GP_NOISE')
    md.factor = amt; md.factor_strength = 0; md.factor_thickness = .3; md.factor_uvs = 0
    md.noise_scale = .5; md.step = step; md.seed = random.randint(0, 999)

def pose(o, x=None, z=None, rot=None, sx=None, sz=None):
    if x is not None: o.location.x = x
    if z is not None: o.location.z = z
    if rot is not None: o.rotation_euler = (0, -math.radians(rot), 0)   # + = counter-clockwise on screen
    if sx is not None or sz is not None:
        o.scale = (o.scale.x if sx is None else sx, 1, o.scale.z if sz is None else sz)

def show(o, v):  # replacement drawings: toggle by scale
    o.scale = (v, 1, v)

# ============================================================================ painted set
def build_set():
    BG = empty('BG', d=8.0)
    def paint(name, pts, fill, d=0., tex=None, span=None, n=30, alpha=.16, line=None, w=0):
        o = gobj(name, BG, d=d); stroke(o, pts, line=line, fill=fill, w=w, wob=.02)
        if tex:
            x0, x1, z0, z1 = span
            for i in range(n):
                z = z0 + (z1 - z0) * random.random(); xa = x0 + (x1 - x0) * random.random()
                L = (x1 - x0) * (.08 + random.random() * .25)
                stroke(o, [(xa + L * k / 7, z + math.sin(k * .8 + i) * .025) for k in range(8)], line=random.choice(tex),
                       w=random.randint(40, 110), closed=False, la=alpha, wob=.02)
        return o
    # wall: ochre gouache with dry-brush variation
    paint('wall', [(-14, -.3), (14, -.3), (14, 9), (-14, 9)], '#E2B77E', 0, ['#D9A86C', '#EBC795', '#C9955C'], (-14, 14, 0, 9), 140)
    # window (upper left) with a view of old Basra: domes, minaret, palms
    win = gobj('window', BG, x=4.6, z=-.3, d=-.2)
    stroke(win, [(-7.2, 2.15), (-1.2, 2.15), (-1.2, 6.6), (-7.2, 6.6)], line=INK, fill='#7B4526', w=36)
    stroke(win, [(-6.95, 2.4), (-1.45, 2.4), (-1.45, 6.35), (-6.95, 6.35)], line=None, fill='#BFE0EE', w=0)
    stroke(win, [(-6.95, 2.4), (-1.45, 2.4), (-1.45, 3.6), (-6.95, 3.6)], line=None, fill='#E9D9B4', w=0, fa=.8)
    for (x, w_, h) in [(-6.6, .9, .55), (-5.6, .7, .8), (-4.6, 1.0, .5), (-3.4, .8, .7), (-2.4, .9, .45)]:
        stroke(win, [(x - w_ / 2, 2.4), (x + w_ / 2, 2.4), (x + w_ / 2, 2.4 + h), (x - w_ / 2, 2.4 + h)], line='#B89A70', fill='#E3C99A', w=10, wob=.01)
    stroke(win, ell(-6.3, 2.95, .42, .42, 30, 0, math.pi), line='#B89A70', fill='#DCC08E', w=12)
    stroke(win, ell(-3.9, 2.9, .3, .3, 24, 0, math.pi), line='#B89A70', fill='#DCC08E', w=12)
    stroke(win, [(-5.25, 2.4), (-5.05, 2.4), (-5.08, 4.0), (-5.22, 4.0)], line='#B89A70', fill='#E6CFA2', w=10)
    stroke(win, ell(-5.15, 4.05, .1, .12, 12), line='#B89A70', fill='#DCC08E', w=10)
    for (px, top) in [(-2.4, 5.3), (-4.4, 4.6)]:
        stroke(win, cr([(px - .1, 2.4), (px - .05, (2.4 + top) / 2), (px + .05, top)], 6, False), line='#6E5236', w=60, closed=False)
        for a in range(8):
            ang = math.radians(195 - a * 28)
            stroke(win, cr([(px + .05, top), (px + .05 + math.cos(ang) * .55, top + math.sin(ang) * .3 + .25),
                            (px + .05 + math.cos(ang) * 1.0, top + math.sin(ang) * .55)], 5, False), line='#3F7A43', w=70, closed=False)
    for x in (-5.12, -3.2):
        stroke(win, [(x, 2.4), (x + .1, 2.4), (x + .1, 6.35), (x, 6.35)], line=INK, fill='#7B4526', w=14)
    stroke(win, [(-6.95, 4.35), (-1.45, 4.35), (-1.45, 4.45), (-6.95, 4.45)], line=INK, fill='#7B4526', w=14)
    stroke(win, [(-7.5, 1.9), (-.9, 1.9), (-.9, 2.2), (-7.5, 2.2)], line=INK, fill='#8C5230', w=26)
    # tile band (teal squares, cream discs, red centres)
    tl = gobj('tiles', BG, d=-.1)
    stroke(tl, [(-14, .35), (14, .35), (14, 1.75), (-14, 1.75)], line=None, fill='#1F7C78', w=0)
    for i in range(-14, 15):
        x = i * 1.0
        stroke(tl, [(x + .04, .4), (x + .96, .4), (x + .96, 1.7), (x + .04, 1.7)], line='#155C59', fill='#2A918B', w=14, wob=.02)
        stroke(tl, ell(x + .5, 1.05, .32, .32, 28), line='#155C59', fill='#EAD8B0', w=10)
        stroke(tl, ell(x + .5, 1.05, .14, .14, 18), line=None, fill='#C9462E', w=0)
    stroke(tl, [(-14, 1.75), (14, 1.75), (14, 1.85), (-14, 1.85)], line=None, fill='#C9955C', w=0)
    # table: warm reddish wood, top surface seen slightly from above
    tb = gobj('table', None, d=2.0)
    stroke(tb, [(-14, .35), (14, .35), (14, -1.6), (-14, -1.6)], line=None, fill='#9A4A22', w=0)
    stroke(tb, [(-14, .35), (14, .35), (14, .28), (-14, .28)], line=None, fill='#6E2E12', w=0)
    for i in range(40):
        z = .25 - random.random() * 1.8; xa = -14 + random.random() * 26; L = 1 + random.random() * 3
        stroke(tb, [(xa + L * k / 9, z + math.sin(k * .7) * .02) for k in range(10)], line=random.choice(['#B25C2C', '#7E3618', '#C06A35']),
               w=random.randint(20, 60), closed=False, la=.35)
    stroke(tb, [(-14, -1.6), (14, -1.6), (14, -3), (-14, -3)], line=None, fill='#5E2810', w=0)
    return BG

# ============================================================================ props
def build_props():
    P = {}
    plate = gobj('plate', None, d=1.0)
    stroke(plate, ell(0, 0, 1.45, .32, 60), line=INK, fill='#F3EEE2', w=26)
    stroke(plate, ell(0, 0, 1.3, .26, 60), line='#3F6FA6', w=12, wob=.002)
    stroke(plate, ell(0, -.02, .95, .17, 50), line='#D6CDB8', fill='#EAE3D3', w=10)
    stroke(plate, cr([(-1.4, -.1), (-1.0, -.28), (0, -.33), (1.0, -.28), (1.4, -.1)], 6, False), line=INK, w=18, closed=False)
    stroke(plate, ell(.2, -.42, 1.3, .1, 40), line=None, fill='#5A2410', w=0, fa=.35)          # cast shadow
    boil(plate, .03); P['plate'] = plate
    date = gobj('date', None, d=.6)
    stroke(date, cr([(-.24, 0), (-.18, .12), (0, .16), (.2, .11), (.25, -.01), (.17, -.12), (0, -.14), (-.19, -.1)], 6),
           line=INK, fill='#5E1C12', w=22)
    for k in range(3):
        stroke(date, cr([(-.15 + k * .1, .1), (-.12 + k * .1, 0), (-.15 + k * .1, -.1)], 3, False), line='#3E0E08', w=12, closed=False, la=.7)
    stroke(date, cr([(-.13, .07), (0, .11), (.1, .08)], 4, False), line='#C4735A', w=26, closed=False)
    boil(date, .03); P['date'] = date
    # spoon: origin at the bowl centre; handle points along -x
    spoon = gobj('spoon', None, d=.7)
    stroke(spoon, cr([(-.28, .02), (-.1, .16), (.18, .17), (.36, .05), (.3, -.11), (.05, -.17), (-.2, -.1)], 6), line=INK, fill='#C98B4C', w=26)
    stroke(spoon, ell(.05, .01, .22, .1, 24), line=None, fill='#A86D34', w=0)
    stroke(spoon, cr([(-.1, .07), (.05, .11), (.18, .08)], 3, False), line='#E9B57A', w=20, closed=False)
    stroke(spoon, tube([(-.27, .02), (-1.0, .06), (-1.8, .1)], .05, .065), line=INK, fill='#C98B4C', w=20)
    stroke(spoon, cr([(-.5, .06), (-1.2, .08), (-1.7, .1)], 3, False), line='#E9B57A', w=12, closed=False, la=.8)
    boil(spoon, .03); P['spoon'] = spoon
    glass = gobj('istikan', None, d=.9)
    stroke(glass, cr([(-.32, .02), (-.22, .4), (-.27, .8), (-.36, 1.18), (.36, 1.18), (.27, .8), (.22, .4), (.32, .02)], 5),
           line='#7A5A36', fill='#F2E8CC', w=14, fa=.3)
    stroke(glass, ell(0, 1.18, .36, .06, 30), line='#C99A33', w=18)
    stroke(glass, cr([(-.22, 1.0), (-.17, .66), (-.13, .44)], 4, False), line='#FFFFFF', w=26, closed=False, la=.85)
    stroke(glass, ell(0, .03, .32, .07, 26), line='#7A5A36', w=12)
    boil(glass, .03); P['glass'] = glass
    return P

# ============================================================================ FALFEL the hedgehog (faces +x)
TAN, TAN_D, BROWN, BROWN_D, PINK = '#E7C397', '#C99B6B', '#7A4826', '#4E2A14', '#F29A8A'
def build_hedgehog():
    H = {}
    H['root'] = empty('H_root', d=-.5)
    H['body'] = empty('H_body', H['root'])                       # pivot at the feet
    for tag, x0 in (('B', -.13), ('F', .12)):
        f = empty('H_foot' + tag, H['root'], x0, 0, .02 if tag == 'B' else -.03)
        g = gobj('H_footG' + tag, f)
        stroke(g, cr([(-.1, .0), (-.08, .07), (.06, .08), (.15, .04), (.14, -.01), (0, -.02)], 4), line=INK, fill=BROWN, w=20)
        for k in range(2): stroke(g, [(.06 + k * .045, .07), (.07 + k * .045, .0)], line=INK, w=10, closed=False)
        H['foot' + tag] = f
    # mane: two drawings (normal / arched with effort)
    def mane(name, arch):
        o = gobj(name, H['body'], d=.04)
        spk = []
        for i in range(23):
            a = math.radians(232 - i * 10.3)
            r = (.5 if i % 2 == 0 else .68) * (1 + arch * .12 * math.sin(i / 22 * math.pi))
            spk.append((-.02 + math.cos(a) * r * (1 + arch * .15), .5 + math.sin(a) * r * .92))
        stroke(o, spk + [(.28, .62), (.2, .2), (-.2, .06)], line=INK, fill=BROWN, w=22)
        for i in range(10):   # inner quill strokes
            a = math.radians(220 - i * 16); r1, r2 = .3, .55
            stroke(o, [(-.02 + math.cos(a) * r1, .5 + math.sin(a) * r1 * .9), (-.02 + math.cos(a) * r2 * (1 + arch * .12), .5 + math.sin(a) * r2 * .9)],
                   line=BROWN_D, w=14, closed=False)
        boil(o, .06); return o
    H['mane'] = mane('H_mane', 0); H['maneArch'] = mane('H_maneArch', 1)
    torso = gobj('H_torso', H['body'])
    stroke(torso, cr([(-.12, .1), (.16, .08), (.27, .3), (.25, .52), (.06, .58), (-.1, .45)], 6), line=INK, fill=TAN, w=22)
    stroke(torso, cr([(.02, .14), (.2, .16), (.22, .32), (.1, .3)], 4), line=None, fill=TAN_D, w=0, fa=.6)
    boil(torso, .05)
    H['head'] = empty('H_head', H['body'], .14, .64, -.01)
    head = gobj('H_headG', H['head'])
    stroke(head, cr([(-.12, -.12), (-.14, .08), (-.02, .2), (.16, .2), (.3, .1), (.5, .08), (.56, .02), (.48, -.06), (.24, -.12), (.06, -.16)], 6),
           line=INK, fill=TAN, w=24)                       # face + long snout
    stroke(head, cr([(.2, -.1), (.42, -.07), (.48, -.04)], 3, False), line=TAN_D, w=16, closed=False)
    stroke(head, ell(.565, .03, .065, .06, 18), line=INK, fill='#14100E', w=14)           # ball nose
    stroke(head, ell(.55, .055, .02, .016, 8), line=None, fill='#FFFFFF', w=0)
    stroke(head, cr([(-.05, .18), (-.1, .3), (.0, .26)], 3, False), line=INK, fill=TAN_D, w=14)  # little ear
    boil(head, .05)
    H['cheek'] = gobj('H_cheek', H['head'], .06, -.06, -.01)
    stroke(H['cheek'], ell(0, 0, .085, .07, 20), line=None, fill=PINK, w=0, fa=.85)
    H['spike'] = empty('H_spikeP', H['head'], .06, .2, -.01)    # crooked spike above the brow
    sp = gobj('H_spike', H['spike'])
    stroke(sp, cr([(-.03, 0), (-.04, .13), (.03, .23), (.13, .22), (.05, .15), (.03, 0)], 4), line=INK, fill=BROWN, w=16)
    # eyes: replacement sets
    def eye_set(name, kind):
        o = gobj(name, H['head'], d=-.015)
        for (ex, ez, s) in ((.07, .07, 1.0), (.2, .08, .85)):
            if kind in ('open', 'wide'):
                rz = .085 * s * (1.2 if kind == 'wide' else 1)
                stroke(o, ell(ex, ez, .055 * s, rz, 20), line=INK, fill='#FFFFFF', w=14)
            elif kind == 'squint':
                stroke(o, cr([(ex - .05 * s, ez), (ex, ez + .025), (ex + .05 * s, ez + .005), (ex, ez - .02)], 4), line=INK, fill='#FFFFFF', w=16)
            elif kind == 'strain':
                if s < 1:   # far eye squeezed shut
                    stroke(o, cr([(ex - .05, ez + .03), (ex + .02, ez), (ex - .04, ez - .03)], 3, False), line=INK, w=20, closed=False)
                else:
                    stroke(o, ell(ex, ez, .06, .07, 20), line=INK, fill='#FFFFFF', w=14)
                    stroke(o, ell(ex + .01, ez - .005, .018, .022, 10), line=None, fill='#14100E', w=0)
        # brows
        bz = {'open': .17, 'wide': .21, 'squint': .12, 'strain': .14}[kind]
        tilt = {'open': .0, 'wide': .02, 'squint': -.04, 'strain': -.05}[kind]
        stroke(o, cr([(.01, bz - tilt), (.07, bz + .015), (.13, bz + tilt)], 3, False), line=INK, w=26, closed=False)
        stroke(o, cr([(.16, bz + tilt * .5), (.21, bz + .01), (.26, bz - tilt)], 3, False), line=INK, w=22, closed=False)
        boil(o, .04); return o
    for k in ('open', 'wide', 'squint', 'strain'): H['eyes_' + k] = eye_set('H_eyes_' + k, k)
    H['pupils'] = gobj('H_pupils', H['head'], d=-.02)
    for (ex, ez, s) in ((.07, .07, 1.0), (.2, .08, .85)):
        stroke(H['pupils'], ell(ex, ez, .028 * s, .036 * s, 12), line=None, fill='#14100E', w=0)
        stroke(H['pupils'], ell(ex - .008, ez + .014, .009, .009, 6), line=None, fill='#FFFFFF', w=0)
    # mouths
    def mouth(name, kind):
        o = gobj(name, H['head'], d=-.015)
        if kind == 'smile': stroke(o, cr([(.3, -.07), (.37, -.1), (.44, -.08)], 3, False), line=INK, w=16, closed=False)
        if kind == 'o': stroke(o, ell(.38, -.09, .03, .035, 12), line=INK, fill='#6E1E1A', w=12)
        if kind == 'frown': stroke(o, cr([(.3, -.1), (.37, -.08), (.44, -.1)], 3, False), line=INK, w=18, closed=False)
        if kind == 'grit':
            stroke(o, cr([(.24, -.04), (.33, -.02), (.45, -.04), (.44, -.14), (.33, -.16), (.25, -.13)], 4), line=INK, fill='#FFFFFF', w=18)
            for k in range(4): stroke(o, [(.27 + k * .045, -.03), (.27 + k * .045, -.15)], line=INK, w=8, closed=False)
            stroke(o, [(.25, -.09), (.45, -.09)], line=INK, w=8, closed=False)
        boil(o, .03); return o
    for k in ('smile', 'o', 'frown', 'grit'): H['mouth_' + k] = mouth('H_mouth_' + k, k)
    H['sweat'] = gobj('H_sweat', H['head'], -.08, .26, -.02)
    stroke(H['sweat'], cr([(0, .07), (.035, -.01), (0, -.04), (-.035, -.01)], 4), line='#3D7BA8', fill='#BFE3F6', w=10)
    # arms + paws live in world space so the paws can stay locked on the spoon
    H['arm'] = gobj('H_arm', None, d=-.53)
    stroke(H['arm'], ell(.5, 0, .53, .05, 30), line=INK, fill=TAN, w=18)
    H['paws'] = gobj('H_paws', None, d=-.56)
    for dx in (-.07, .07):
        stroke(H['paws'], cr([(dx - .06, .06), (dx + .05, .07), (dx + .07, -.02), (dx + .02, -.08), (dx - .06, -.05)], 4), line=INK, fill=BROWN, w=18)
        stroke(H['paws'], [(dx - .02, .065), (dx - .01, -.02)], line=INK, w=8, closed=False)
    for tag, d in (('B', -.47), ('F', -.52)):          # chunky legs (world space so knees can bend freely)
        for seg in ('thigh', 'shin'):
            o = gobj('H_%s%s' % (seg, tag), None, d=d)
            stroke(o, ell(.5, 0, .62, .07, 30), line=INK, fill=TAN if tag == 'F' else TAN_D, w=18)
            H[seg + tag] = o
    H['ball'] = gobj('H_ball', H['root'], 0, .32, -.02)
    pts = []
    for i in range(30):
        a = i / 30 * 2 * math.pi; r = .34 if i % 2 == 0 else .25
        pts.append((math.cos(a) * r, math.sin(a) * r))
    stroke(H['ball'], pts, line=INK, fill=BROWN, w=20)
    stroke(H['ball'], ell(.08, -.02, .14, .12, 16), line=INK, fill=TAN, w=12)
    stroke(H['ball'], ell(.16, .0, .03, .03, 8), line=None, fill='#14100E', w=0)
    H['ball'].scale = (0, 1, 0)
    for k in H:
        if k.startswith(('eyes_', 'mouth_')): H[k].scale = (0, 1, 0)
    H['maneArch'].scale = (0, 1, 0); H['sweat'].scale = (0, 1, 0)
    return H

def hedgehog_face(H, eyes='open', mouth='smile', look=(0, 0), cheek=1., spike=0., sweat=0.):
    for k in ('open', 'wide', 'squint', 'strain'): show(H['eyes_' + k], 1 if k == eyes else 0)
    for k in ('smile', 'o', 'frown', 'grit'): show(H['mouth_' + k], 1 if k == mouth else 0)
    show(H['pupils'], 1 if eyes in ('open', 'wide') else 0)
    pose(H['pupils'], x=look[0] * .022, z=look[1] * .03 + (.008 if eyes == 'wide' else 0))
    H['cheek'].scale = (cheek, 1, cheek)
    pose(H['spike'], rot=-20 + spike * 40); H['spike'].scale = (1, 1, .8 + .35 * spike)
    show(H['sweat'], sweat)

# ============================================================================ DAHROUR the rooster (faces -x)
OR, OR_L, OR_D, RED, WING, GRN, GRN_D, YEL, YEL_D = '#E0692A', '#F3A46A', '#B84C1C', '#D62E1E', '#A2311C', '#1E7458', '#12523E', '#F2B630', '#C98A18'
def build_rooster():
    R = {}
    R['root'] = empty('R_root', d=.2)
    R['hip'] = empty('R_hip', R['root'], 0, 1.0)
    def leg(tag, d, col):
        th = empty('R_th' + tag, R['hip'], 0, 0, d)
        g = gobj('R_shank' + tag, th)
        stroke(g, tube([(0, .05), (0, -.3), (0, -.6)], .15, .07), line=INK, fill=OR if tag == 'F' else OR_D, w=24)
        for k in range(3): stroke(g, cr([(-.1 + k * .07, -.15 - k * .1), (-.05 + k * .07, -.28 - k * .1), (.0 + k * .07, -.18 - k * .1)], 3, False), line=INK, w=10, closed=False)
        kn = empty('R_kn' + tag, th, 0, -.6)
        g2 = gobj('R_shin' + tag, kn)
        stroke(g2, tube([(0, .02), (0, -.25), (0, -.52)], .075, .06), line=INK, fill=col, w=22)
        for k in range(5): stroke(g2, [(-.04, -.08 - k * .08), (.04, -.1 - k * .08)], line=YEL_D, w=10, closed=False)
        an = empty('R_an' + tag, kn, 0, -.52)
        f = gobj('R_foot' + tag, an, d=-.002)
        for ang, L in ((-8, .3), (-30, .26)):   # two forward toes (+ the lifting middle toe below), forward = -x
            a = math.radians(180 + ang)
            tip = (math.cos(a) * L, math.sin(a) * L - .02)
            stroke(f, tube([(0, 0), ((tip[0]) * .6, tip[1] * .6 + .02), tip], .045, .03), line=INK, fill=col, w=16)
            stroke(f, cr([(tip[0] + .01, tip[1] + .03), (tip[0] - .07, tip[1] - .01), (tip[0] + .01, tip[1] - .03)], 3), line=INK, fill='#F4EEDD', w=10)
        stroke(f, tube([(0, 0), (.12, -.02), (.2, -.04)], .04, .028), line=INK, fill=col, w=14)         # back toe
        stroke(f, cr([(.2, -.02), (.27, -.07), (.19, -.06)], 3), line=INK, fill='#F4EEDD', w=10)
        toe = empty('R_toe' + tag, an, -.02, -.01, -.004)                                              # middle toe (lifts)
        tg = gobj('R_toeG' + tag, toe)
        stroke(tg, tube([(0, 0), (-.2, .0), (-.36, -.02)], .045, .032), line=INK, fill=col, w=16)
        stroke(tg, cr([(-.35, .02), (-.45, -.02), (-.35, -.05)], 3), line=INK, fill='#F4EEDD', w=10)
        for o in (g, g2, f, tg): boil(o, .04)
        return th, kn, an, toe
    R['thB'], R['knB'], R['anB'], R['toeB'] = leg('B', .06, YEL_D)
    R['thF'], R['knF'], R['anF'], R['toeF'] = leg('F', -.08, YEL)
    R['body'] = empty('R_bodyP', R['hip'])
    R['tail'] = empty('R_tailP', R['body'], .55, .45, .05)
    tail = gobj('R_tail', R['tail'])
    for i, (ang, L, c) in enumerate([(62, 1.25, GRN_D), (48, 1.35, GRN), (34, 1.3, RED), (22, 1.2, GRN), (10, 1.05, GRN_D), (-2, .85, RED)]):
        a = math.radians(ang)
        tip = (math.cos(a) * L + .15, math.sin(a) * L * .9)
        mid = (tip[0] * .45 - .05, tip[1] * .65 + .12)
        stroke(tail, tube([(0, 0), mid, (tip[0] * .85, tip[1] * 1.0), tip], .1, .02), line=INK, fill=c, w=20)
    boil(tail, .06)
    body = gobj('R_body', R['body'])
    stroke(body, cr([(-.55, .45), (-.35, .78), (.1, .85), (.55, .62), (.72, .25), (.55, -.15), (.1, -.32), (-.38, -.2), (-.62, .1)], 8),
           line=INK, fill=OR, w=30)
    stroke(body, cr([(-.5, .4), (-.58, .1), (-.35, -.18), (.0, -.2), (-.05, .15), (-.2, .4)], 6), line=None, fill=OR_L, w=0)       # belly light
    stroke(body, cr([(.55, -.1), (.3, -.25), (.0, -.28), (.25, -.05)], 4), line=None, fill=OR_D, w=0, fa=.7)                     # shade
    for (x, z) in ((-.1, -.27), (.18, -.25)):   # thigh fluff
        stroke(body, cr([(x - .14, -.1), (x, -.38), (x + .14, -.1)], 4, False), line=INK, w=18, closed=False)
    boil(body, .07)
    R['wing'] = empty('R_wingP', R['body'], .05, .55, -.03)
    wing = gobj('R_wing', R['wing'])
    stroke(wing, cr([(-.25, .1), (.2, .2), (.55, .02), (.62, -.3), (.35, -.45), (-.05, -.38), (-.3, -.15)], 7), line=INK, fill=WING, w=26)
    for k in range(4):
        stroke(wing, cr([(.05 + k * .13, -.05 - k * .02), (.15 + k * .12, -.28 - k * .02), (.1 + k * .13, -.42)], 3, False), line=INK, w=12, closed=False)
    stroke(wing, cr([(-.18, .05), (.15, .12), (.42, .02)], 3, False), line='#C9503A', w=22, closed=False, la=.8)
    boil(wing, .06)
    # neck: S curve from chest up and over, head hanging forward toward the hedgehog
    R['neck'] = empty('R_neckP', R['body'], -.35, .7, -.02)
    neck = gobj('R_neck', R['neck'])
    path = [(0, 0), (-.08, .32), (.06, .62), (-.06, .82), (-.34, .8), (-.52, .62)]
    stroke(neck, tube(path, .25, .17, 10), line=INK, fill=OR, w=30)
    stroke(neck, cr([(-.16, .08), (-.2, .35), (-.08, .6)], 4, False), line=OR_L, w=70, closed=False, la=.7)
    boil(neck, .06)
    R['head'] = empty('R_headP', R['neck'], -.56, .58, -.02)
    hd = gobj('R_headG', R['head'])
    stroke(hd, cr([(-.02, .14), (.06, .34), (.2, .4), (.24, .3), (.34, .36), (.36, .22), (.46, .22), (.38, .06), (.2, .1)], 5), line=INK, fill=RED, w=22)  # comb
    stroke(hd, cr([(.2, .02), (.15, .18), (-.05, .2), (-.22, .1), (-.25, -.08), (-.1, -.18), (.12, -.14)], 6), line=INK, fill=OR, w=26)                 # head
    stroke(hd, cr([(-.18, -.12), (-.12, -.32), (-.02, -.38), (.04, -.2)], 4), line=INK, fill=RED, w=18)                                                 # wattle
    boil(hd, .05)
    R['eye_smug'] = gobj('R_eye_smug', R['head'], d=-.02)
    e = R['eye_smug']
    stroke(e, ell(-.08, .06, .075, .09, 20), line=INK, fill='#FFFFFF', w=14)
    stroke(e, cr([(-.16, .07), (-.08, .1), (.0, .07), (.0, .16), (-.16, .16)], 3), line=None, fill=OR, w=0)               # heavy upper lid
    stroke(e, cr([(-.165, .065), (-.08, .095), (.005, .07)], 3, False), line=INK, w=24, closed=False)
    for k in range(3): stroke(e, [(-.02 + k * .03, .08), (.0 + k * .035, .115)], line=INK, w=10, closed=False)            # lashes
    stroke(e, cr([(-.21, .12), (-.1, .17), (.04, .23)], 3, False), line=INK, w=30, closed=False)                         # sly brow
    R['pupil'] = gobj('R_pupil', R['eye_smug'], -.09, .03, -.004)
    stroke(R['pupil'], ell(0, 0, .03, .035, 12), line=None, fill='#14100E', w=0)
    R['eye_grin'] = gobj('R_eye_grin', R['head'], d=-.02)
    stroke(R['eye_grin'], cr([(-.16, .05), (-.08, .1), (.0, .05)], 3, False), line=INK, w=28, closed=False)
    stroke(R['eye_grin'], cr([(-.21, .19), (-.1, .17), (.03, .21)], 3, False), line=INK, w=26, closed=False)
    for k in range(3): stroke(R['eye_grin'], [(-.02 + k * .03, .065), (.0 + k * .035, .1)], line=INK, w=10, closed=False)
    # beaks: closed smirk / open grin
    R['beak_closed'] = gobj('R_beak_closed', R['head'], -.22, .02, -.02)
    stroke(R['beak_closed'], cr([(.02, .07), (-.25, .04), (-.5, -.08), (-.58, -.2), (-.45, -.12), (-.2, -.06), (.02, -.05)], 6), line=INK, fill=YEL, w=22)
    stroke(R['beak_closed'], cr([(.03, -.0), (-.2, -.02), (-.42, -.1)], 3, False), line=INK, w=12, closed=False)
    stroke(R['beak_closed'], cr([(.04, .02), (.1, -.06)], 2, False), line=INK, w=16, closed=False)                       # smirk corner
    R['beak_open'] = gobj('R_beak_open', R['head'], -.22, .02, -.02)
    b = R['beak_open']
    stroke(b, cr([(.04, -.02), (-.25, -.12), (-.35, -.22), (-.1, -.25), (.06, -.12)], 5), line=INK, fill='#8E1E1A', w=18)  # mouth
    stroke(b, cr([(-.02, -.16), (-.2, -.2), (-.05, -.23)], 3), line=None, fill='#E86F6F', w=0)                              # tongue
    stroke(b, cr([(.02, .07), (-.25, .04), (-.5, -.08), (-.58, -.2), (-.45, -.12), (-.2, -.08), (.03, -.03)], 6), line=INK, fill=YEL, w=22)
    stroke(b, cr([(.06, -.12), (-.12, -.2), (-.32, -.24), (-.36, -.27), (-.1, -.29), (.06, -.2)], 4), line=INK, fill=YEL, w=20)
    for k in ('eye_grin', 'beak_open'): R[k].scale = (0, 1, 0)
    for k in ('beak_closed', 'beak_open', 'eye_grin'): boil(R[k], .03)
    return R

def ik(hx, hz, fx, fz, L1=.6, L2=.52, knee_fwd=False):
    dx, dz = fx - hx, fz - hz; dist = max(.05, min(math.hypot(dx, dz), L1 + L2 - 1e-4))
    a = math.atan2(dz, dx)
    al = math.acos(max(-1, min(1, (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist))))
    th = a - al if knee_fwd else a + al
    kx, kz = hx + math.cos(th) * L1, hz + math.sin(th) * L1
    sh = math.atan2(fz - kz, fx - kx)
    return math.degrees(th) + 90, math.degrees(sh - th), math.degrees(-(sh + math.pi / 2))

def rooster_pose(R, x, feet, hipz=1.0, lean=0., neck=0., head=0., look=(0, 0), eye='smug', beak='closed', toe=0., wing=0., tail=0., zoff=0.):
    """feet: ((xB,zB),(xF,zF)) in local coords (forward is -x). Joint by joint."""
    pose(R['root'], x=x, z=zoff)
    pose(R['hip'], z=hipz, rot=lean)
    for tag, (fx, fz) in zip(('B', 'F'), feet):
        a1, a2, a3 = ik(0, 0, fx, fz - hipz, knee_fwd=True)   # bird ankle bends the other way on a left-facing bird
        pose(R['th' + tag], rot=a1 - lean); pose(R['kn' + tag], rot=a2); pose(R['an' + tag], rot=a3)
    pose(R['toeF'], rot=-toe)
    pose(R['neck'], rot=neck); pose(R['head'], rot=head); pose(R['wing'], rot=wing); pose(R['tail'], rot=tail)
    show(R['eye_smug'], 1 if eye == 'smug' else 0); show(R['eye_grin'], 1 if eye == 'grin' else 0)
    show(R['beak_closed'], 1 if beak == 'closed' else 0); show(R['beak_open'], 1 if beak == 'open' else 0)
    pose(R['pupil'], x=-.09 + look[0] * .035, z=.03 + look[1] * .03)
