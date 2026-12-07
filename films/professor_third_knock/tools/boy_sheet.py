"""Character sheet for the curious boy, drawn in the Professor's style
(dark outline, flat colours, same palette). Renders at 2x and downsamples."""
import sys
from PIL import Image, ImageDraw

S = 2
W, H = 1920 * S, 1080 * S
INK = (38, 35, 45)
BG = (81, 119, 115)
FLOOR = (52, 76, 80)
SKIN = (255, 240, 206)
CHEEK = (234, 180, 161)
HAIR = (136, 84, 74)
SHIRT = (230, 186, 131)
SHORTS = (53, 71, 91)
BOOK = (153, 103, 88)
PAPER = (255, 245, 230)
CAKE = (203, 149, 111)
ICING = (255, 245, 230)
LW = 7 * S


def s(v):
    return [x * S for x in v]


def ell(d, box, fill):
    d.ellipse(s(box), fill=fill, outline=INK, width=LW)


def poly(d, pts, fill):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=INK, width=LW)
    d.line([(x * S, y * S) for x, y in pts + [pts[0]]], fill=INK, width=LW, joint="curve")


def rrect(d, box, r, fill):
    d.rounded_rectangle(s(box), r * S, fill=fill, outline=INK, width=LW)


def line(d, pts, w=LW // S):
    d.line([(x * S, y * S) for x, y in pts], fill=INK, width=w * S, joint="curve")


def boy_front(d, x, y, arms="up_cake", look=0, mouth="smile"):
    """x,y = feet centre. Height ~ 330 px (shorter than the Professor)."""
    # legs
    rrect(d, (x - 34, y - 95, x - 6, y - 8), 10, SKIN)
    rrect(d, (x + 6, y - 95, x + 34, y - 8), 10, SKIN)
    ell(d, (x - 50, y - 22, x - 2, y + 6), INK)
    ell(d, (x + 2, y - 22, x + 50, y + 6), INK)
    # shorts
    poly(d, [(x - 48, y - 150), (x + 48, y - 150), (x + 52, y - 85), (x + 4, y - 85), (x, y - 110), (x - 4, y - 85), (x - 52, y - 85)], SHORTS)
    # torso / shirt
    rrect(d, (x - 55, y - 245, x + 55, y - 140), 28, SHIRT)
    line(d, [(x - 20, y - 240), (x, y - 220), (x + 20, y - 240)])
    # arms
    if arms == "up_cake":
        for sx in (-1, 1):
            rrect(d, (x + sx * 50 - 14, y - 455, x + sx * 50 + 14, y - 215), 12, SHIRT)
        ell(d, (x - 62, y - 477, x - 34, y - 447), SKIN)
        ell(d, (x + 34, y - 477, x + 62, y - 447), SKIN)
        # cake held overhead
        rrect(d, (x - 46, y - 525, x + 46, y - 470), 8, CAKE)
        poly(d, [(x - 46, y - 505), (x - 46, y - 525), (x + 46, y - 525), (x + 46, y - 505), (x + 30, y - 497), (x + 12, y - 509), (x - 8, y - 495), (x - 28, y - 508)], ICING)
        ell(d, (x - 9, y - 547, x + 9, y - 527), (200, 60, 60))
    elif arms == "notebook":
        rrect(d, (x - 70, y - 240, x - 42, y - 150), 12, SHIRT)
        rrect(d, (x + 42, y - 240, x + 70, y - 165), 12, SHIRT)
        rrect(d, (x - 48, y - 205, x + 30, y - 140), 6, BOOK)
        rrect(d, (x - 40, y - 199, x + 22, y - 146), 3, PAPER)
        for k in range(3):
            line(d, [(x - 32, y - 188 + k * 13), (x + 12, y - 188 + k * 13)], 2)
        ell(d, (x + 30, y - 180, x + 58, y - 152), SKIN)
        line(d, [(x + 44, y - 166), (x + 10, y - 200)], 5)
        ell(d, (x - 66, y - 170, x - 40, y - 144), SKIN)
    elif arms == "clock":
        # shoulders drop under the weight: torso already drawn, add droop
        rrect(d, (x - 66, y - 225, x - 40, y - 150), 12, SHIRT)
        rrect(d, (x + 40, y - 225, x + 66, y - 150), 12, SHIRT)
        rrect(d, (x - 50, y - 250, x + 50, y - 120), 14, BOOK)
        ell(d, (x - 34, y - 236, x + 34, y - 168), PAPER)
        line(d, [(x, y - 202), (x, y - 225)], 4)
        line(d, [(x, y - 202), (x + 16, y - 202)], 4)
        line(d, [(x, y - 165), (x + 10, y - 130)], 3)
        ell(d, (x + 2, y - 138, x + 20, y - 120), CAKE)
        ell(d, (x - 62, y - 168, x - 36, y - 142), SKIN)
        ell(d, (x + 36, y - 168, x + 62, y - 142), SKIN)
    # head (bigger relative to body: he is a child)
    hy = y - 255 + (10 if arms == "clock" else 0)
    ell(d, (x - 78, hy - 150, x + 78, hy + 6), SKIN)
    ell(d, (x - 92, hy - 88, x - 66, hy - 52), SKIN)
    ell(d, (x + 66, hy - 88, x + 92, hy - 52), SKIN)
    # hair: messy tuft
    poly(d, [(x - 80, hy - 80), (x - 76, hy - 130), (x - 40, hy - 160), (x - 10, hy - 150), (x + 5, hy - 178), (x + 22, hy - 152), (x + 60, hy - 150), (x + 82, hy - 105), (x + 78, hy - 80), (x + 50, hy - 112), (x + 10, hy - 104), (x - 30, hy - 116)], HAIR)
    # eyes: big, curious
    for ex in (-30, 30):
        ell(d, (x + ex - 17, hy - 92, x + ex + 17, hy - 52), PAPER)
        d.ellipse(s((x + ex - 8 + look * 7, hy - 80, x + ex + 8 + look * 7, hy - 60)), fill=INK)
    # cheeks
    d.ellipse(s((x - 62, hy - 48, x - 40, hy - 34)), fill=CHEEK)
    d.ellipse(s((x + 40, hy - 48, x + 62, hy - 34)), fill=CHEEK)
    # mouth
    if mouth == "smile":
        d.arc(s((x - 22, hy - 52, x + 22, hy - 22)), 15, 165, fill=INK, width=LW)
    elif mouth == "O":
        ell(d, (x - 12, hy - 42, x + 12, hy - 16), (120, 50, 55))
    elif mouth == "flat":
        line(d, [(x - 14, hy - 32), (x + 14, hy - 32)])


def boy_side(d, x, y):
    """Profile facing right, walking with notebook."""
    rrect(d, (x - 20, y - 95, x + 6, y - 8), 10, SKIN)
    rrect(d, (x - 2, y - 92, x + 26, y - 14), 10, SKIN)
    ell(d, (x - 26, y - 22, x + 20, y + 6), INK)
    ell(d, (x + 2, y - 26, x + 48, y + 2), INK)
    rrect(d, (x - 40, y - 150, x + 40, y - 85), 14, SHORTS)
    rrect(d, (x - 42, y - 245, x + 42, y - 140), 26, SHIRT)
    rrect(d, (x - 10, y - 230, x + 62, y - 204), 12, SHIRT)
    rrect(d, (x + 44, y - 236, x + 84, y - 190), 5, BOOK)
    ell(d, (x + 54, y - 232, x + 78, y - 206), SKIN)
    hy = y - 255
    ell(d, (x - 70, hy - 150, x + 80, hy + 6), SKIN)
    ell(d, (x - 30, hy - 88, x - 6, hy - 52), SKIN)
    poly(d, [(x - 72, hy - 70), (x - 70, hy - 125), (x - 30, hy - 158), (x + 8, hy - 176), (x + 24, hy - 150), (x + 70, hy - 128), (x + 80, hy - 100), (x + 30, hy - 112), (x - 10, hy - 100), (x - 40, hy - 76)], HAIR)
    ell(d, (x + 36, hy - 92, x + 64, hy - 54), PAPER)
    d.ellipse(s((x + 48, hy - 80, x + 62, hy - 62)), fill=INK)
    d.ellipse(s((x + 30, hy - 48, x + 52, hy - 34)), fill=CHEEK)
    d.arc(s((x + 48, hy - 50, x + 80, hy - 24)), 10, 120, fill=INK, width=LW)


def main(out):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 820 * S, W, H), fill=FLOOR)
    boy_front(d, 260, 900, "up_cake")
    boy_front(d, 680, 900, "notebook", look=-1, mouth="O")
    boy_front(d, 1080, 900, "clock", look=1, mouth="flat")
    boy_side(d, 1480, 900)
    # mouth chart
    for i, m in enumerate(["smile", "O", "flat"]):
        cx, cy = 1760, 230 + i * 210
        ell(d, (cx - 70, cy - 70, cx + 70, cy + 70), SKIN)
        if m == "smile":
            d.arc(s((cx - 26, cy - 10, cx + 26, cy + 26)), 15, 165, fill=INK, width=LW)
        elif m == "O":
            ell(d, (cx - 14, cy - 6, cx + 14, cy + 24), (120, 50, 55))
        else:
            line(d, [(cx - 18, cy + 10), (cx + 18, cy + 10)])
    im.resize((1920, 1080), Image.LANCZOS).save(out)


if __name__ == "__main__":
    main(sys.argv[1])
