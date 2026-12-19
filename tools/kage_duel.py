"""Animate the Last Stop fight on the beat grid of the supplied song."""
import xml.etree.ElementTree as ET
from PIL import Image

from kage_art import MOD
from kage_intro_audio import BEAT, FIGHT, COUNTDOWN, HITS, OUTPUT, render

FX = MOD / "images/stages/last-stop-fx"
SHEETS = ("duel-sumi", "duel-sumi-motion", "duel-sumi-jab", "duel-sumi-dodge",
          "duel-bf", "duel-bf-motion", "duel-bf-slip", "duel-bf-cross")

# Beat, drawing, ground x, height, angle, interpolation to the next position.
# The shorter eighth-beat exposures are 55 ms. Hold the contact drawing
# for a few extra frames while the camera catches up with each strike.
SUMI = [
    # Unfold the guard, load the back foot, sprint and plant.
    (0, 6, 305, 0, 0), (.5, 6, 305, 0, -2), (.75, 12, 309, 0, 0),
    (1, 0, 311, 0, 2), (1.25, 20, 294, 0, 0), (1.375, 7, 276, 0, 0, "in"),
    (1.5, 1, 332, 6, 1, "linear"), (1.625, 1, 445, 27, -2, "linear"),
    (1.75, 8, 536, 6, -2, "linear"), (1.875, 14, 579, 0, 0, "linear"),
    # Double jab, cross, missed high hook.
    (2, 15, 593, 0, 1), (2.16, 15, 600, 0, 1, "out"),
    (2.27, 14, 596, 0, 2), (2.375, 13, 612, 0, 1, "in"),
    (2.5, 2, 685, 0, -3), (2.625, 14, 657, 0, -1, "linear"),
    (2.75, 8, 607, 0, -4), (2.875, 13, 628, 0, -2, "in"),
    (3, 16, 721, 0, -2), (3.125, 16, 734, 0, 0, "out"),
    (3.25, 15, 675, 0, -7), (3.375, 14, 652, 0, -2),
    (3.5, 12, 599, 0, -3), (3.625, 17, 570, 0, -3),
    # Palm catch, recoil, slip then dip into a counter to the body.
    (3.875, 12, 536, 0, -2), (4, 19, 535, 0, 4), (4.16, 19, 526, 0, 3),
    (4.375, 17, 472, 0, -5), (4.5, 12, 470, 0, -2), (4.75, 0, 478, 0, 1),
    (4.875, 12, 465, 0, -4, "in"), (5, 18, 445, 0, -5),
    (5.125, 18, 438, 0, -7), (5.25, 17, 439, 0, -3),
    (5.375, 0, 448, 0, 0), (5.5, 20, 445, 0, 1), (5.75, 7, 417, 0, 0, "in"),
    (5.875, 20, 462, 0, 1, "linear"), (6, 21, 488, 0, 1), (6.16, 21, 499, 0, 1),
    # High swing passes over the duck. Sumi is caught off balance.
    (6.28, 20, 492, 0, 0), (6.4, 0, 505, 0, 0), (6.5, 13, 525, 0, -1),
    (6.625, 8, 534, 0, -4), (6.75, 1, 568, 26, -5, "linear"),
    (6.875, 14, 601, 33, -9, "linear"), (7, 15, 682, 31, -11, "linear"),
    (7.125, 16, 704, 30, -12, "linear"), (7.25, 16, 694, 22, -11),
    (7.375, 9, 664, 0, -3), (7.625, 9, 636, 0, 2),
    (7.75, 20, 624, 0, 4), (7.875, 17, 631, 0, 2),
    # Uppercut, reverse arc, tuck, landing and skid.
    (8, 22, 613, 12, -4), (8.625, 22, 580, 26, -6, "rise"),
    (8.875, 3, 508, 161, -13, "fall"), (9.125, 22, 427, 138, -14, "fall"),
    (9.25, 23, 392, 100, -8, "fall"), (9.375, 23, 356, 66, -4, "linear"),
    (9.5, 4, 326, 0, 0, "out"), (9.75, 4, 276, 0, -3), (10, 4, 268, 0, 0),
    (11, 4, 268, 0, -2), (11.5, 10, 270, 0, -3), (12, 10, 275, 0, 0),
    (12.45, 10, 276, 0, -4), (12.75, 5, 305, 0, -2), (13, 5, 305, 0, 1),
    (13.25, 11, 305, 0, -2), (13.5, 11, 305, 10, -3),
    (15, 5, 305, 29, 1), (15.6, 11, 305, 18, -3, "fall"),
    (16, 5, 305, 0, 0), (16.75, 5, 305, 0, -1)
]
BF = [
    (0, 6, 1095, 0, 0), (.5, 0, 1075, 0, -3), (1, 0, 1061, 0, 2),
    (1.25, 12, 1053, 0, 2), (1.5, 7, 1030, 0, -1),
    (1.75, 15, 1018, 0, -2), (1.875, 13, 1005, 0, -1),
    # Braced elbows catch the opening flurry. Pull the chin clear of the hook.
    (2, 1, 990, 0, -2), (2.16, 1, 1000, 0, 0, "out"),
    (2.3, 13, 1024, 6, 3), (2.4, 12, 1030, 0, 2),
    (2.5, 13, 1034, 0, 3), (2.625, 1, 1058, 0, 4),
    (2.75, 7, 1067, 0, 1), (2.875, 12, 1053, 0, 3),
    (3, 14, 1060, 0, 6), (3.125, 14, 1074, 0, 8),
    (3.25, 12, 1061, 0, 2), (3.375, 7, 1049, 0, -2),
    (3.5, 15, 1019, 0, -2), (3.625, 18, 998, 0, 2),
    # Counter straight, retract, pivot, second straight misses.
    (3.75, 18, 1004, 0, 4, "in"), (3.875, 19, 954, 0, -1, "linear"),
    (4, 20, 886, 0, 11), (4.16, 20, 878, 0, 10), (4.3, 19, 919, 0, 0),
    (4.45, 12, 926, 0, 2), (4.625, 7, 921, 0, -1),
    (4.75, 18, 925, 0, 4, "in"), (4.875, 19, 852, 0, -1, "linear"),
    (5, 20, 778, 0, 3), (5.125, 20, 771, 0, 6),
    (5.25, 19, 794, 0, 3), (5.375, 12, 817, 0, 0), (5.5, 7, 850, 0, -1),
    (5.75, 15, 878, 0, -2), (5.875, 16, 885, 0, -2),
    (6, 1, 881, 0, -7), (6.16, 1, 897, 0, -4, "out"),
    # The dodge keeps dropping as the glove passes over the brim.
    (6.28, 13, 955, 8, 3, "fall"), (6.4, 12, 1004, 0, 4),
    (6.5, 7, 1014, 0, 2), (6.625, 15, 1006, 0, 1),
    (6.75, 16, 1002, 0, -1), (6.875, 17, 1026, 0, -1),
    (7, 3, 1040, 0, 0), (7.25, 3, 1068, 0, 0), (7.375, 17, 1072, 0, 0),
    (7.5, 16, 1074, 0, -2), (7.625, 21, 1062, 0, -3),
    (7.75, 9, 1046, 0, -5, "in"), (7.875, 22, 1000, 0, -3, "linear"),
    # Drive through the floor, leave the ground, return to a three-point landing.
    (8, 10, 953, 8, -4), (8.625, 4, 939, 29, -4, "rise"),
    (8.875, 23, 879, 92, -4, "fall"), (9.12, 4, 867, 52, -1, "linear"),
    (9.25, 8, 862, 0, 0), (9.375, 17, 865, 0, 0), (9.5, 16, 885, 0, 0),
    (9.625, 15, 908, 0, 1), (9.75, 12, 929, 0, 1), (9.875, 6, 944, 0, 0),
    (10, 5, 948, 0, -2), (11.45, 5, 951, 0, 2), (11.75, 6, 960, 0, 0),
    (12.5, 12, 971, 0, 0), (13, 11, 994, 0, 1), (14.875, 11, 997, 0, 2),
    (15, 13, 1007, 0, 2), (15.125, 1, 1027, 0, 5, "rise"),
    (15.25, 14, 1074, 44, 7, "rise"), (15.51, 2, 1137, 92, 9, "fall"),
    (15.83, 14, 1169, 39, 3, "linear"), (16, 8, 1172, 0, 0),
    (16.18, 17, 1162, 0, -2), (16.38, 16, 1143, 0, -1),
    (16.5, 15, 1126, 0, 0), (16.75, 7, 1104, 0, 1),
    (17, 11, 1095, 0, 0), (17.25, 12, 1095, 0, 0)
]

# Start beat, camera x/y, zoom, duration in beats.
CAMERA = [
    (0, 700, 530, .8, 0), (.06, 725, 550, .9, 1.33),
    (1.42, 801, 575, 1.06, .58), (2.12, 835, 558, .95, .53),
    (2.68, 903, 578, 1.065, .49), (3.3, 701, 555, 1, .7),
    (4.15, 581, 555, 1.06, .9), (5.18, 688, 610, .96, .82),
    (6.19, 821, 589, .9, .54), (6.81, 855, 610, 1.095, 1.19),
    (8.15, 735, 493, .94, 0), (8.57, 583, 517, .79, .93),
    (9.78, 945, 570, 1.19, .48), (11.4, 366, 636, 1.21, .5),
    (12, 342, 558, 1.27, .7), (12.74, 321, 515, 1.15, .66),
    (13.7, 423, 548, 1.04, 0), (15, 700, 540, .78, .65),
    (16, 700, 540, .80, 1.76)
]


def track(keys):
    return [dict(t=t, frame=f, x=x, height=h, angle=angle, curve=mode[0] if mode else "smooth")
            for t, f, x, h, angle, *mode in keys]


def opening(prop, write):
    if not OUTPUT.exists():
        render()
    write("data/kage-duel.json", {
        "beatSeconds": BEAT, "fightBeats": FIGHT, "countdownBeats": COUNTDOWN,
        "sumi": track(SUMI), "bf": track(BF),
        "hits": [dict(t=b, x=x, y=y, size=r) for b, x, y, r, _, _ in HITS],
        "shots": [dict(t=t, x=x, y=y, zoom=z, duration=d) for t, x, y, z, d in CAMERA]
    })
    root = "stages/last-stop-fx/"
    for index, name in enumerate(SHEETS):
        path = FX / name
        atlas = ET.Element("TextureAtlas", imagePath=name + ".png")
        with Image.open(path.with_suffix(".png")) as sheet:
            ink = sheet.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
            for i in range(6):
                row, col = divmod(i, 3)
                # The bottom-right scarf starts on row 508. Keep it with its owner.
                split = 504 if index in (0, 1, 4, 5) and (col == 2 or name == "duel-bf") else 512
                left, top = col * 512, split if row else 0
                rect = (left, top, left + 512, 1024 if row else split)
                x, y, right, bottom = ink.crop(rect).getbbox()
                center = (x + right) // 2
                ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(left), y=str(top),
                              width="512", height=str(rect[3]-top), frameX=str(center-300),
                              frameY=str(bottom-540), frameWidth="600", frameHeight="560")
        ET.indent(atlas)
        ET.ElementTree(atlas).write(path.with_suffix(".xml"), encoding="utf-8", xml_declaration=True)
        prop(f"duelActor{index}", root+name, 0, 0, 205+index, alpha=0, frames="pose")
        prop(f"duelTrail{index}", root+name, 0, 0, 170+index, alpha=0, frames="pose")
    for i in range(12):
        prop(f"duelLine{i}", root+"spark", 0, 0, 149+i, alpha=0)
    for i, card in enumerate(("duel-hit", "duel-fury")):
        prop(f"duelCard{i}", root+card, 0, 0, 400+i, alpha=0, scroll=(0, 0))
    for i in range(2):
        prop(f"duelBar{i}", "#0d0a18", -640, 668*i, 410+i, (2560, 52), 0, (0, 0))
    prop("duelImpact", root+"rays", 0, 0, 309, alpha=0)
    prop("duelRing", root+"shockwave", 0, 0, 310, alpha=0)
    prop("duelLight", root+"halo", 0, 0, 199, alpha=0)
