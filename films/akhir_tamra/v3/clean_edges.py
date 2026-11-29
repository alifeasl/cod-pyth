"""Edge decontamination for the puppet PNGs (originals untouched): semi-transparent edge pixels carry the
white matte of the paper; give them the colour of the nearest solid neighbour, keep alpha as is."""
import sys, numpy as np
from PIL import Image
for name in ('Filfil', 'Dahroor'):
    im = np.asarray(Image.open('assets/%s.png' % name).convert('RGBA')).astype(np.float32)
    rgb, a = im[..., :3].copy(), im[..., 3]
    solid = a >= 250
    known = solid.copy()
    for it in range(12):                       # grow solid colours outward ring by ring
        acc = np.zeros_like(rgb); cnt = np.zeros(a.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0: continue
                sh_k = np.roll(np.roll(known, dy, 0), dx, 1); sh_c = np.roll(np.roll(rgb, dy, 0), dx, 1)
                acc += sh_c * sh_k[..., None]; cnt += sh_k
        grow = (~known) & (cnt > 0)
        rgb[grow] = acc[grow] / cnt[grow][:, None]; known |= grow
    out = np.dstack([rgb, a]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save('assets_clean/%s.png' % name)
    semi = (a > 0) & (a < 250)
    print(name, 'edge pixels recoloured:', int(semi.sum()), 'mean edge RGB now', out[..., :3][semi].mean(0).round())
