"""Draw Kage's small game UI glyphs and geometric stage props from scratch."""
from math import cos, sin, tau
from pathlib import Path
from PIL import Image, ImageDraw

MOD = Path(__file__).resolve().parents[1] / "mods/kage"
INK, RED, PAPER, MINT = "#0b0a19", "#fc291d", "#fff1d2", "#2affce"


def save(image, path):
    target = MOD / path
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)


def mask(draw, x, y, size, losing=False):
    """Fox mask on a 100-unit square. Use integer vertices for the 32px capsule."""
    def polygon(color, points):
        draw.polygon([(x + round(px * size / 100), y + round(py * size / 100))
                      for px, py in points], fill=color)

    polygon(INK, [(0,44),(15,42),(8,31),(21,34),(24,1),(48,23),(61,22),(88,1),
                  (90,39),(98,56),(92,66),(98,75),(70,98),(33,86),(9,76),(15,68),(1,65),(11,58)])
    polygon(RED, [(11,78),(42,80),(63,96),(39,94)])
    polygon("#ffc078", [(25,48),(28,9),(47,29),(61,27),(84,9),(85,40),(92,55),
                        (85,67),(91,74),(69,92),(43,84),(20,69),(28,64),(17,56)])
    polygon(PAPER, [(26,48),(28,8),(47,29),(61,27),(84,9),(85,40),(92,55),
                    (85,67),(91,74),(68,86),(38,72),(28,64),(17,56)])
    polygon(RED, [(32,19),(45,32),(32,38)])
    polygon(RED, [(79,20),(79,40),(69,33)])
    polygon(RED, [(55,31),(60,42),(68,48),(69,61),(63,51),(54,45),(51,39)])
    polygon(RED, [(64,31),(74,41),(73,52),(69,41)])
    polygon(RED, [(28,57),(51,70),(37,68)])
    polygon(RED, [(34,71),(57,77),(47,79)])
    if losing:
        for xx, yy in [(48,55),(82,54)]:
            for sign in (-1, 1):
                polygon(INK, [(xx + a, yy + sign*b) for a,b in
                              [(-9,-5),(-5,-9),(9,5),(5,9)]])
        polygon("#1599ba", [(35,60),(39,73),(35,77),(31,72)])
    else:
        polygon(INK, [(30,43),(63,59),(58,64),(48,62),(38,55)])
        polygon(MINT, [(45,52),(54,56),(53,60),(48,59)])
        polygon(INK, [(78,58),(90,46),(86,59),(78,64)])
        polygon(MINT, [(81,57),(85,54),(82,60)])
    polygon(INK, [(66,72),(83,70),(76,78)])


def menu():
    sheet = Image.new("RGBA", (300, 150))
    # Keep both ear tips inside the HUD during the game's 20% beat bounce.
    mask(ImageDraw.Draw(sheet), 13, 16, 120)
    mask(ImageDraw.Draw(sheet), 163, 16, 120, True)
    save(sheet, "images/icons/icon-sumi-fox.png")
    icon = Image.new("RGBA", (32, 32))
    mask(ImageDraw.Draw(icon), 0, 0, 31)
    save(icon, "images/freeplay/icons/sumi-foxpixel.png")
    cover = Image.new("RGB", (256, 256), INK)
    pen = ImageDraw.Draw(cover)
    pen.ellipse((17,17,238,238), fill=RED)
    for i in range(6):
        pen.polygon([(0,174+i*12),(256,157+i*12),(256,161+i*13),(0,178+i*13)], fill=INK)
    mask(pen, 18, 12, 216)
    save(cover, "_polymod_icon.png")

    # Original angular lettering on two ink layers.
    title = Image.new("RGBA", (440, 104))
    pen = ImageDraw.Draw(title)
    pen.polygon([(7,87),(390,14),(361,28),(439,21),(286,57),(419,54),(87,99)], fill=INK)
    pen.polygon([(1,83),(421,35),(292,69),(402,60),(93,96)], fill=RED)
    glyphs = [
        [(0,0),(21,0),(21,27),(46,0),(73,0),(39,36),(69,76),(43,76),(21,46),(21,76),(0,76)],
        [(0,76),(19,0),(57,0),(70,76),(47,76),(45,62),(26,62),(22,76)],
        [(0,13),(13,0),(65,0),(65,18),(22,18),(22,57),(44,57),(44,46),(33,46),
         (33,31),(66,31),(66,76),(11,76),(0,65)],
        [(0,0),(64,0),(64,17),(22,17),(22,30),(54,30),(54,45),(22,45),(22,58),(65,58),(65,76),(0,76)]
    ]
    for offset, color in [(6, INK), (0, PAPER)]:
        for i, points in enumerate(glyphs):
            def pos(px, py):
                return (120 + 73*i + px - int(py*.19), 13 + py - 2*i + offset)
            coords = [pos(*p) for p in points]
            pen.line(coords + [coords[0]], fill=INK, width=9, joint="curve")
            pen.polygon(coords, color)
            if i == 1:
                pen.polygon([pos(29,45), pos(38,15), pos(43,45)], fill=INK)
    mask(pen, 9, 1, 100)
    save(title, "images/storymenu/titles/kage.png")


def speakers():
    """Two woofers and a fox badge. The stage tints the white LED layer."""
    box = Image.new("RGBA", (584, 300))
    lights = Image.new("RGBA", box.size)
    pen, led = ImageDraw.Draw(box), ImageDraw.Draw(lights)
    for x in (24, 474):
        pen.rounded_rectangle((x, 268, x+86, 299), 9, fill=INK)
    pen.rounded_rectangle((0, 0, 583, 289), 23, fill="#55475d", outline=INK, width=9)
    pen.rounded_rectangle((9, 8, 574, 43), 15, fill="#9e7583")
    pen.rounded_rectangle((5, 23, 578, 284), 17, fill="#292138", outline=INK, width=8)
    pen.polygon([(15, 58), (569, 35), (569, 86), (15, 209)], fill="#38334d")
    for x in (24, 559):
        for y in (44, 263):
            pen.ellipse((x-6,y-6,x+6,y+6), fill=INK)
            pen.line((x-2,y+2,x+2,y-2), fill="#a78894", width=2)
    for x in (136, 447):
        def ring(r):
            return (x-r,154-r,x+r,154+r)
        for radius, color in [(114, INK), (106, "#514860"), (94, INK),
                              (82, "#19162a"), (57, "#332641"), (39, INK), (29, "#423452")]:
            pen.ellipse(ring(radius), fill=color)
        pen.arc(ring(105), 210, 265, fill="#988195", width=4)
        pen.arc(ring(77), 25, 115, fill="#514065", width=5)
        pen.arc(ring(27), 205, 292, fill="#947297", width=5)
        for angle in range(0, 360, 60):
            led.arc(ring(100), angle+4, angle+55, fill="white", width=5)
        for i in range(-2, 3):
            led.line((x+i*6,154-12+abs(i)*4,x+i*6,154+12-abs(i)*4), fill="white", width=3)
    pen.rounded_rectangle((250, 150, 333, 268), 13, fill=INK)
    mask(pen, 255, 158, 73)
    for j in range(7):
        led.rectangle((260+j*9,242,265+j*9,251), fill="white")
    save(box, "images/stages/last-stop-fx/cabinet.png")
    save(lights, "images/stages/last-stop-fx/leds.png")


def motion_graphics():
    """Original vector shapes rasterized at stage resolution, tinted at runtime."""
    root = "images/stages/last-stop-fx/"
    # Full-height dry brush edge. Its opaque center covers the joint between
    # two scrolling plates. The colored stroke is a separately tinted layer.
    brush = Image.new("RGBA", (300, 1120))
    edge = Image.new("RGBA", brush.size)
    dark, accent = ImageDraw.Draw(brush), ImageDraw.Draw(edge)
    dark.polygon([(143, 0), (256, 0), (215, 169), (268, 45), (167, 536),
                  (228, 352), (166, 717), (161, 1120), (24, 1120),
                  (85, 844), (37, 983), (135, 480), (99, 578)], fill=INK)
    dark.rectangle((134, 0, 166, 1119), fill=INK)
    accent.polygon([(205, 0), (235, 0), (165, 429), (184, 365),
                    (63, 1120), (44, 1120), (96, 787), (73, 844)], fill="white")
    accent.polygon([(134, 1120), (136, 942), (189, 690)], fill="white")
    for i in range(14):
        x, y = 16 + (91 * i) % 258, (457 * i) % 1120
        accent.polygon([(x,y), (x+7,y-9), (x+22,y-83)], fill="white")
    save(brush, root + "brush.png")
    save(edge, root + "edge.png")

    # Raking light under the performers, spreading ripples on the floor,
    # and a pair of diffuse moving shafts behind the stage.
    pool = Image.new("RGBA", (540, 100))
    cone = Image.new("RGBA", (256, 980))
    ripple = Image.new("RGBA", (600, 114))
    glow, beam, arc = ImageDraw.Draw(pool), ImageDraw.Draw(cone), ImageDraw.Draw(ripple)
    for i in range(50):
        glow.ellipse((i*5, i, 539-i*5, 99-i), fill=(255,255,255,int(210*(i/49)**1.6)))
    for i in range(70):
        beam.polygon([(i,0), (255-i,0), (161-i//3,979), (95+i//3,979)],
                     fill=(255,255,255,round(138*(i/69)**2)))
    for a in [0, 180]:
        arc.arc((1,1,598,112), a+4, a+142, fill="white", width=4)
        arc.arc((21,9,578,104), a+65, a+168, fill=(255,255,255,138), width=2)
    save(pool, root + "pool.png")
    save(cone, root + "beam.png")
    save(ripple, root + "ripple.png")

    # Six weather particles in scene order, sharing a small Sparrow atlas.
    sky = Image.new("RGBA", (384, 64))
    pen = ImageDraw.Draw(sky)
    pen.polygon([(32,8),(36,28),(51,33),(36,36),(32,55),(28,36),(12,33),(28,28)], fill="white")
    pen.polygon([(106,1),(90,60),(86,62),(89,46)], fill="white")
    pen.arc((147,19,173,45), 25, 341, fill="white", width=3)
    pen.ellipse((150,23,156,29), fill="white")
    for r in range(27,0,-1):
        pen.ellipse((224-r,32-r,224+r,32+r), fill=(255,255,255,int(255*(1-r/28)**3)))
    pen.ellipse((218,26,230,38), fill="white")
    for i in range(6):
        a = i*tau/6
        def branch(length, width=0):
            return (288 + length*cos(a) - width*sin(a), 32 + length*sin(a) + width*cos(a))
        pen.line((branch(0), branch(26)), fill="white", width=4)
        pen.line((branch(20,-8), branch(13), branch(20,8)), fill="white", width=3)
    pen.polygon([(348,53),(341,41),(358,12),(355,31),(364,24)], fill="white")
    save(sky, root + "weather.png")


def flight_graphics():
    """White light masks. The stage supplies both colors from the active world."""
    root = "images/stages/last-stop-fx/"
    halo = Image.new("RGBA", (720, 720))
    pen = ImageDraw.Draw(halo)
    for r in range(359, 0, -1):
        intensity = min(1, (360 - r) / 205)
        strength = intensity * intensity * (3 - 2 * intensity)
        pen.ellipse((360-r, 360-r, 360+r, 360+r), fill=(255, 255, 255, round(244 * strength)))
    save(halo, root + "halo.png")

    # Three tapered brush strokes, each with a four-point star at its tip.
    # A second instance projects the same glyph onto the ground under Sumi.
    seal = Image.new("RGBA", (600, 600))
    pen = ImageDraw.Draw(seal)
    for third in range(3):
        def polar(degrees, radius):
            angle = tau * (third / 3 + degrees / 360)
            return (300 + radius * cos(angle), 300 + radius * sin(angle))

        for r, start, span, width in [(245, 4, 101, 9), (227, 16, 62, 4), (257, 77, 29, 3)]:
            pen.polygon([polar(start + t * span / 50, r) for t in range(51)] +
                        [polar(start + t * span / 50, r - width * t / 50) for t in range(50, -1, -1)],
                        fill="white")
        pen.polygon([polar(113 + a, r) for a, r in (
            (0, 282), (1.3, 252), (5, 245), (1.3, 238), (0, 208), (-1.3, 238), (-5, 245), (-1.3, 252))],
            fill="white")
        for a in range(20, 72, 6):
            pen.line((polar(a, 253), polar(a, 266 if a % 12 == 2 else 260)), fill="white", width=3)
    save(seal, root + "seal.png")

    spark = Image.new("RGBA", (32, 96))
    pen = ImageDraw.Draw(spark)
    pen.polygon([(16, 0), (21, 44), (31, 56), (21, 65), (16, 95), (11, 65), (1, 56), (11, 44)],
                fill=(255, 255, 255, 100))
    pen.polygon([(16, 15), (22, 56), (16, 83), (10, 56)], fill="white")
    save(spark, root + "spark.png")


def drop_graphics():
    """Concentric light and brush strokes, scaled separately on the downbeat."""
    root = "images/stages/last-stop-fx/"
    wave = Image.new("RGBA", (768, 768))
    pen = ImageDraw.Draw(wave)
    # Bright narrow leading edge and a longer, translucent inner wake.
    for r in range(321, 188, -1):
        distance = abs(r - 280)
        glow = max(0, 1 - distance / (90 if r < 280 else 41))
        alpha = min(255, round(153 * glow**2 + 192 * max(0, 1 - distance / 5)))
        pen.ellipse((384-r, 384-r, 384+r, 384+r), fill=(255, 255, 255, alpha))
    save(wave, root + "shockwave.png")

    rays = Image.new("RGBA", (768, 768))
    pen = ImageDraw.Draw(rays)

    def polar(degrees, radius):
        angle = degrees * tau / 360
        return (384 + radius * cos(angle), 384 + radius * sin(angle))

    # Uneven points and detached slivers extend beyond the circular front.
    for i in range(16):
        angle = 22.5 * i + (i * 13 % 9)
        tip = 371 - (i * 19 % 62)
        pen.polygon([polar(angle - 3, 186), polar(angle - 1, 268),
                     polar(angle, tip), polar(angle + 1.6, 251),
                     polar(angle + 5, 226), polar(angle + 1, 235)], fill="white")
        pen.polygon([polar(angle + 4, 277), polar(angle + 6, tip - 13),
                     polar(angle + 7, 295)], fill="white")
        pen.polygon([polar(angle + 9 + k, 270 - k) for k in range(10)] +
                    [polar(angle + 9 + k, 263 - .25 * k) for k in reversed(range(10))],
                    fill=(255, 255, 255, 192))
    save(rays, root + "rays.png")


def scenery():
    speakers()
    motion_graphics()
    flight_graphics()
    drop_graphics()
    def prop(image, name):
        save(image, "images/stages/last-stop-fx/" + name + ".png")

    eclipse = Image.new("RGBA", (348, 348))
    pen = ImageDraw.Draw(eclipse)
    pen.ellipse((0,0,347,347), fill="#140f24")
    pen.arc((8,8,339,339), 190, 295, fill="#7d2035", width=4)
    pen.arc((9,9,338,338), 5, 107, fill="#a3282f", width=3)
    prop(eclipse, "eclipse")

    leaf = Image.new("RGBA", (44, 44))
    pen = ImageDraw.Draw(leaf)
    pen.polygon([(21,42),(21,30),(5,34),(11,26),(0,16),(14,20),(8,5),
                 (19,13),(22,0),(25,13),(36,6),(30,19),(43,15),(32,26),
                 (38,33),(24,30),(23,42)], fill="#ff5729", outline="#811e18")
    pen.polygon([(22,6),(22,30),(11,31),(17,25),(8,20),(19,24)], fill="#ffad38")
    prop(leaf, "maple")

    shadow = Image.new("RGBA", (420, 58))
    pen = ImageDraw.Draw(shadow)
    for i in range(21):
        pen.ellipse((3*i, i, 419-3*i, 57-i), fill=(7,5,21,6*i+38))
    prop(shadow, "shadow")

    # Side elevation at its in-game resolution. Five coupled cars.
    train = Image.new("RGBA", (770, 36))
    pen = ImageDraw.Draw(train)
    pen.rectangle((4,26,765,28), fill=INK)
    for car in range(5):
        x = car * 154
        for wheel in (17, 26, 123, 132):
            pen.ellipse((x+wheel,26,x+wheel+9,35), fill=INK)
        pen.rounded_rectangle((x+1,5,x+152,31), 4, fill="#172337", outline=INK, width=2)
        pen.line((x+6,6,x+146,6), fill="#ff864a")
        pen.rectangle((x+3,22,x+150,24), fill="#dc3430")
        for j in range(12):
            xx = x+6+j*12
            if j in (2,9):
                pen.rectangle((xx,9,xx+9,29), fill=INK)
            pen.rectangle((xx+1,11,xx+8,18), fill=("#ff9941","#ffdb76","#ffa451")[(j+car)%3])
            if (j*7+car)%4:
                pen.rectangle((xx+2,15,xx+5,18), fill="#5b3534")
        for a in (11,95):
            pen.rectangle((x+a,2,x+a+39,4), fill="#1c2533")
    pen.rectangle((764,19,769,22), fill=PAPER)
    pen.rectangle((1,19,6,22), fill=RED)
    prop(train, "train")


if __name__ == "__main__":
    menu()
    scenery()
