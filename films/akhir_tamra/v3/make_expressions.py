"""Paint expression overlays for the approved puppets, in their own colours (python3 make_expressions.py).
Each overlay is a full-size RGBA image (same size as the artwork), transparent except the patch, so it can sit
on a copy of the puppet's deform mesh and bend with the same bones.
Fills are 'inpainted' from the surrounding paint (normalised blur) so they keep the gouache texture/tone;
ink lines are drawn at 4x and downsampled for soft brush edges. Also paints Filfil's curled-up ball.
"""
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter

INK = (38, 20, 12, 255)

def load(n): return Image.open('assets_clean/%s.png' % n).convert('RGBA')

def inpaint(img, mask, radius=26, tint=None, k=.55):
    """fill mask with a blur of the surrounding paint (normalised convolution)"""
    a = np.asarray(img).astype(np.float32); m = np.asarray(mask).astype(np.float32) / 255
    keep = (1 - m) * (a[..., 3] / 255)
    rgbk = Image.fromarray((a[..., :3] * keep[..., None]).clip(0, 255).astype(np.uint8))
    kk = Image.fromarray((keep * 255).astype(np.uint8))
    b1 = np.asarray(rgbk.filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)
    b2 = np.asarray(kk.filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)[..., None] / 255
    fill = b1 / np.maximum(b2, 1e-3)
    # painterly grain from the original paint
    if tint is not None: fill = fill * (1 - k) + np.array(tint[:3], np.float32) * k
    rng = np.random.default_rng(5)          # fresh painterly grain (no detail copied from under the patch)
    g = Image.fromarray((rng.standard_normal(m.shape) * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    fill = fill + (np.asarray(g).astype(np.float32)[..., None] - 128) * .12
    out = np.zeros_like(a); out[..., :3] = fill.clip(0, 255); out[..., 3] = m * a[..., 3]   # never paint outside the drawing
    return Image.fromarray(out.astype(np.uint8), 'RGBA')

class Pen:
    """4x supersampled drawing on a transparent layer"""
    def __init__(self, size): self.S = 4; self.im = Image.new('RGBA', (size[0] * 4, size[1] * 4), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def P(self, pts): return [(x * self.S, y * self.S) for x, y in pts]
    def ell(self, cx, cy, rx, ry, fill, ink=INK, w=5):
        s = self.S; self.d.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], fill=fill, outline=ink, width=int(w * s))
    def curve(self, pts, w=6, col=INK, taper=True):
        pts = bez(pts); n = len(pts)
        for i in range(n - 1):
            k = math.sin(math.pi * (i + .5) / (n - 1)) if taper else 1
            ww = max(1, w * (.35 + .65 * k))
            self.d.line(self.P([pts[i], pts[i + 1]]), fill=col, width=int(ww * self.S))
            r = ww * self.S / 2; x, y = pts[i + 1][0] * self.S, pts[i + 1][1] * self.S
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    def poly(self, pts, fill, ink=INK, w=5):
        self.d.polygon(self.P(bez(pts + [pts[0]])), fill=fill)
        self.curve(pts + [pts[0]], w, ink, taper=False)
    def done(self): return self.im.resize((self.im.width // 4, self.im.height // 4), Image.LANCZOS)

def bez(ctrl, n=24):
    """quadratic B-spline through control polygon for smooth brush curves"""
    if len(ctrl) < 3: return ctrl
    out = [ctrl[0]]
    for i in range(1, len(ctrl) - 1):
        p0 = ((ctrl[i - 1][0] + ctrl[i][0]) / 2, (ctrl[i - 1][1] + ctrl[i][1]) / 2) if i > 1 else ctrl[0]
        p2 = ((ctrl[i][0] + ctrl[i + 1][0]) / 2, (ctrl[i][1] + ctrl[i + 1][1]) / 2) if i < len(ctrl) - 2 else ctrl[-1]
        for k in range(1, n + 1):
            t = k / n
            out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[i][0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[i][1] + t * t * p2[1]))
    return out

def mask_from(size, draw_fn):
    m = Image.new('L', size, 0); draw_fn(ImageDraw.Draw(m)); return m.filter(ImageFilter.GaussianBlur(1.5))

def compose(base_patch, pen_layer, src=None):
    out = base_patch.copy(); out.alpha_composite(pen_layer)
    if src is not None:   # clip ink to the drawing's silhouette too
        o = np.asarray(out).astype(np.float32); o[..., 3] *= np.asarray(src).astype(np.float32)[..., 3] / 255
        out = Image.fromarray(o.astype(np.uint8), 'RGBA')
    return out

# ================================================================ DAHROOR (eye region x130-258, y158-345)
R = load('Dahroor'); RS = R.size
LID = (214, 150, 128, 255); WHITE = (252, 246, 226, 255); EYEPUP = (24, 14, 10, 255)
eye_mask = mask_from(RS, lambda d: d.ellipse([132, 214, 262, 346], fill=255)).filter(ImageFilter.GaussianBlur(4))
# proud: lids shut, a smug closed curve with lashes, brow relaxed upward
pen = Pen(RS)
pen.curve([(138, 262), (170, 226), (215, 218), (256, 246)], 9)                       # upper lid contour
pen.curve([(140, 300), (175, 318), (215, 316), (250, 296)], 11)
for k in range(4):
    x = 150 + k * 22; pen.curve([(x, 306 + k * 3), (x - 12, 322 + k * 3)], 5)
proud = compose(inpaint(R, eye_mask, tint=LID, k=.85), pen.done(), R)
proud.save('assets_expr/Dahroor_proud.png')
# surprised: lids flung open, round eyes, tiny pupils (pupil offset variants: centre / up)
for tag, dy in (('surprised', 0), ('surprised_up', -16)):
    pen = Pen(RS)
    pen.ell(172, 268, 44, 62, WHITE, w=7); pen.ell(226, 274, 36, 54, WHITE, w=7)
    pen.ell(160, 268 + dy, 11, 14, EYEPUP, ink=EYEPUP, w=1); pen.ell(214, 274 + dy, 10, 13, EYEPUP, ink=EYEPUP, w=1)
    pen.ell(156, 262 + dy, 3, 3, (255, 255, 255, 255), ink=(255, 255, 255, 255), w=1)
    m = mask_from(RS, lambda d: d.polygon([(124, 252), (150, 196), (206, 186), (262, 214), (266, 300), (240, 344), (190, 352), (136, 332)], fill=255))
    compose(inpaint(R, m, tint=(222, 120, 60), k=.5), pen.done(), R).save('assets_expr/Dahroor_%s.png' % tag)

# ================================================================ FILFIL (squeezed eye 268-362/165-235, open eye 345-415/115-230, teeth 318-425/248-322)
F = load('Filfil'); FS = F.size
EW = (250, 240, 214, 255)
def filfil_eyes(pen, look=(0, 0), closed=False):
    if closed:     # happy/proud closed eyes (upward arcs)
        pen.curve([(282, 205), (305, 190), (332, 202)], 8); pen.curve([(352, 182), (378, 166), (404, 178)], 8)
    else:
        lx, ly = look
        pen.ell(308, 196, 26, 34, EW, w=6); pen.ell(380, 172, 30, 48, EW, w=6)
        pen.ell(314 + lx * 9, 200 + ly * 12, 10, 13, EYEPUP, ink=EYEPUP, w=1); pen.ell(388 + lx * 10, 182 + ly * 16, 12, 16, EYEPUP, ink=EYEPUP, w=1)
        pen.ell(311 + lx * 9, 195 + ly * 12, 3, 3, (255, 255, 255, 255), ink=(255, 255, 255, 255), w=1)
        pen.ell(384 + lx * 10, 175 + ly * 16, 4, 4, (255, 255, 255, 255), ink=(255, 255, 255, 255), w=1)
eyes_mask = lambda d: d.polygon([(262, 192), (284, 162), (338, 152), (350, 112), (404, 112), (408, 226), (360, 238), (272, 236)], fill=255)
mouth_mask = lambda d: d.polygon([(312, 250), (360, 238), (428, 262), (430, 318), (380, 330), (318, 322)], fill=255)
def filfil_mouth(pen, kind):
    if kind == 'sly':      pen.curve([(330, 292), (360, 300), (395, 296), (420, 280)], 7)
    if kind == 'smile':
        pen.poly([(326, 280), (372, 298), (418, 276), (402, 308), (366, 318), (334, 304)], (130, 40, 36, 255), w=5)
        pen.poly([(352, 306), (372, 300), (392, 306), (372, 315)], (230, 110, 104, 255), ink=(230, 110, 104, 255), w=1)
    if kind == 'chew':     pen.poly([(350, 288), (372, 284), (396, 290), (386, 304), (360, 304)], (120, 36, 30, 255), w=5)
for name, eyes, mouth in (('toe1', (1, .1), 'sly'), ('toe2', (1, .55), 'sly'), ('toe3', (.9, 1.0), 'sly'),
                          ('sneak', (1, 0), 'sly'), ('sneak_back', (-1, 0), 'sly'), ('look_up', (0, -1), 'chew'),
                          ('smile', (1, -.3), 'smile'), ('proud', 'closed', 'smile'), ('surprised', (0, 0), 'chew')):
    m = Image.new('L', FS, 0); d = ImageDraw.Draw(m); eyes_mask(d); mouth_mask(d); m = m.filter(ImageFilter.GaussianBlur(1.5))
    pen = Pen(FS)
    filfil_eyes(pen, closed=(eyes == 'closed'), look=(0, 0) if eyes == 'closed' else eyes)
    filfil_mouth(pen, mouth)
    compose(inpaint(F, m, tint=(238, 188, 140), k=.55), pen.done(), F).save('assets_expr/Filfil_%s.png' % name)

# ================================================================ Filfil curled into a ball (spines wrapped round, a peek of face)
N = 512; ball = Image.new('RGBA', (N, N), (0, 0, 0, 0))
src = np.asarray(F).astype(np.float32)
yy, xx = np.mgrid[0:N, 0:N] - N / 2
ang = np.arctan2(yy, xx); rr = np.hypot(xx, yy) / (N / 2)
spiky = .86 + .1 * np.cos(ang * 18)                       # spiky silhouette
inside = rr < spiky
# sample the spine paint (left half of the artwork) by angle/radius
sx = (60 + (np.mod(ang, 2 * np.pi) / (2 * np.pi)) * 170).astype(int)
sy = (150 + rr.clip(0, 1) * 330).astype(int)
col = src[sy.clip(0, FS[1] - 1), sx.clip(0, FS[0] - 1)]
arr = np.zeros((N, N, 4), np.float32); arr[..., :3] = col[..., :3] * (.75 + .25 * (1 - rr[..., None]))
arr[..., 3] = inside * 255
ball = Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA').filter(ImageFilter.SMOOTH)
pen = Pen((N, N))
pts = [(N / 2 + math.cos(a) * (N / 2) * (.86 + .1 * math.cos(a * 18)), N / 2 + math.sin(a) * (N / 2) * (.86 + .1 * math.cos(a * 18))) for a in np.linspace(0, 2 * math.pi, 180)]
for i in range(len(pts) - 1): pen.d.line(pen.P([pts[i], pts[i + 1]]), fill=INK, width=4 * 5)
pen.poly([(300, 250), (360, 232), (400, 262), (372, 300), (318, 300)], (238, 196, 150, 255), w=5)          # tucked face
pen.ell(404, 258, 16, 15, (20, 12, 10, 255), w=3)                                                        # nose
pen.curve([(318, 262), (334, 256), (350, 262)], 6)                                                       # closed eye
pen.ell(330, 282, 14, 9, (240, 150, 130, 255), ink=(240, 150, 130, 255), w=1)                            # cheek
for k in range(8):
    a = k * math.pi / 4 + .3; pen.curve([(N / 2 + math.cos(a) * 60, N / 2 + math.sin(a) * 60), (N / 2 + math.cos(a) * 190, N / 2 + math.sin(a) * 190)], 5, (60, 32, 16, 255))
ball.alpha_composite(pen.done()); ball.save('assets_expr/Filfil_ball.png')
print('expressions written')
