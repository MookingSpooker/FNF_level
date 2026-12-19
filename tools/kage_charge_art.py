"""Original vector-like HUD marks and aura geometry for the fighting branch."""
from math import cos, sin, tau

from PIL import Image, ImageDraw

from kage_art import INK, PAPER, RED, save


def draw_charge_art():
    root = "images/stages/last-stop-fx/"
    # A small brush badge that fits entirely in the gap between the receptors.
    badge = Image.new("RGBA", (156, 92))
    p = ImageDraw.Draw(badge)
    p.polygon([(3, 37), (24, 27), (11, 22), (57, 14), (52, 4), (86, 11),
               (151, 2), (131, 18), (155, 16), (137, 40), (149, 36), (132, 66),
               (146, 61), (116, 87), (65, 87), (19, 90), (27, 78), (0, 81),
               (23, 58), (11, 63), (25, 36)], fill=INK)
    p.polygon([(9, 33), (59, 9), (34, 20), (131, 6), (109, 16)], RED)
    p.polygon([(31, 31), (135, 23), (127, 33), (14, 41)], "#74302b")
    p.polygon([(6, 76), (36, 58), (25, 71), (113, 69)], "#422139")
    p.polygon([(31, 41), (12, 72), (24, 44)], RED)
    p.polygon([(140, 27), (129, 58), (135, 49), (125, 68)], RED)
    # Hand-lettered heading, slightly slanted forward.
    glyphs = [
        ("1111","1000","1000","1000","1111"),
        ("1111","1001","1001","1001","1111"),
        ("10001","11011","10101","10001","10001"),
        ("1110","1001","1110","1001","1110"),
        ("1111","1001","1001","1001","1111")
    ]
    for offset, color in [(2, INK), (0, PAPER)]:
        x = 43
        for glyph in glyphs:
            for j, row in enumerate(glyph):
                for i, pixel in enumerate(row):
                    if pixel == "1":
                        u, v = x + 3*i - j, 17 + 3*j + offset - int((x-40)*.07)
                        p.polygon([(u,v), (u+3,v), (u+2,v+3), (u-1,v+3)], color)
            x += 3*len(glyph[0]) + 3
    for i in range(5):
        x = 31+i*19
        p.polygon([(x,81),(x+3,74),(x+18,74),(x+15,81)], "#423850")
    save(badge, root + "clash-meter.png")
    pip = Image.new("RGBA", (19, 8))
    ImageDraw.Draw(pip).polygon([(0,7),(3,0),(18,0),(15,7)], "white")
    save(pip, root + "clash-pip.png")

    # Broken crescents curl up behind the fighter. Each ring has its own speed.
    ring = Image.new("RGBA", (640, 640))
    p = ImageDraw.Draw(ring)
    def point(a, radius):
        return 320 + cos(a)*radius, 320 + sin(a)*radius
    for i in range(9):
        base = i*tau/9
        for j in range(3):
            a = base + .014*j
            r = 206 + 13*j + 9*sin(i*2.7)
            w = .71 - .12*j
            edge = [point(a+w*k/36, r+(.12*k)**2) for k in range(37)]
            edge += [point(a+w*k/36, r-16*(k/36)**2) for k in range(35,-1,-1)]
            p.polygon(edge, (255,255,255,230-j*65))
        p.polygon([point(base+.53,231), point(base+.66,254), point(base+.64,232),
                   point(base+1.00,297), point(base+.75,242), point(base+.76,258)],
                  (255,255,255,209))
        p.polygon([point(base+.28,259),point(base+.55,282),point(base+.4,262)],
                  (255,255,255,216))
    save(ring, root + "clash-flare.png")
    # Compact contact star for the gap between fists. No full-screen whiteout.
    star = Image.new("RGBA", (256, 256))
    p = ImageDraw.Draw(star)
    for count, size, mid, rotation, alpha in [(11,122,32,0,180),(8,86,24,.23,255)]:
        vertices = []
        for i in range(count):
            a = rotation+i*tau/count
            for angle, r in [(a, size*(.68+.31*cos(i*2.3))), (a+.28, mid)]:
                vertices.append((128+r*cos(angle),128+r*sin(angle)))
        p.polygon(vertices,(255,255,255,alpha))
    save(star, root + "clash-star.png")
