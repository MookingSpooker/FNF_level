"""Stage the Last Stop fight in world coordinates before the song countdown."""
import xml.etree.ElementTree as ET
from PIL import Image

from kage_art import MOD
from kage_intro_audio import LENGTH, OUTPUT, render

FX = MOD / "images/stages/last-stop-fx"

# Time, cel, horizontal position, height above ground, lean, easing to next pose.
# 0-5 are the main poses. 6-11 are anticipation, recovery and reaction drawings.
SUMI = [
    (0, 6, 305, 0, 0), (1.14, 6, 305, 0, -2),
    (1.23, 0, 303, 0, 0), (1.47, 7, 292, 0, -2),
    (1.62, 7, 278, 0, 0, "in"), (1.69, 1, 352, 8, 1, "linear"),
    (1.80, 8, 504, 16, -2, "linear"), (1.89, 2, 600, 0, 0, "linear"),
    (1.91, 2, 625, 0, 1), (2.03, 2, 625, 0, 1, "out"),
    (2.22, 8, 584, 0, -4), (2.39, 0, 562, 0, -1),
    (2.66, 0, 561, 0, 0), (2.75, 8, 535, 0, -4, "in"),
    (2.92, 1, 654, 11, 0, "linear"), (2.99, 2, 745, 0, 0, "out"),
    (3.13, 9, 797, 0, 3), (3.32, 9, 809, 0, 5),
    (3.46, 3, 780, 14, -4), (4.11, 3, 776, 28, -5, "rise"),
    (4.39, 3, 544, 180, -17, "fall"), (4.81, 4, 321, 0, 0, "out"),
    (5.16, 4, 273, 0, -2), (6.34, 4, 273, 0, 0),
    (6.64, 10, 273, 0, 0), (7.40, 10, 280, 0, -3),
    (7.65, 5, 305, 0, 0), (7.92, 11, 305, 0, -2),
    (9.46, 5, 305, 0, 0), (10.13, 5, 305, 0, -2),
    (10.54, 5, 305, 0, 0)
]
BF = [
    (0, 6, 1095, 0, 0), (.76, 0, 1072, 0, -2),
    (1.31, 0, 1063, 0, 1), (1.56, 7, 1030, 0, -1),
    (1.81, 1, 995, 0, 0), (1.91, 1, 990, 0, -3),
    (2.03, 1, 990, 0, -3, "out"), (2.17, 2, 1098, 44, 5, "fall"),
    (2.43, 8, 1190, 0, 0), (2.68, 7, 1146, 0, -2),
    (2.90, 8, 1103, 0, -1), (2.98, 3, 1090, 0, 0),
    (3.22, 3, 1064, 0, -3, "in"), (3.33, 9, 1047, 0, 0, "in"),
    (3.41, 10, 1000, 5, -4, "linear"), (3.46, 4, 984, 22, -3),
    (4.11, 4, 964, 28, 0, "rise"), (4.25, 4, 941, 78, -2, "fall"),
    (4.54, 8, 922, 0, 0), (4.85, 7, 947, 0, 0),
    (5.18, 6, 964, 0, 2), (5.42, 5, 954, 0, -2),
    (6.31, 5, 954, 0, 2), (6.68, 6, 982, 0, 0),
    (7.62, 11, 1000, 0, 1), (9.46, 11, 1000, 0, 2, "in"),
    (9.58, 1, 1018, 0, 1, "rise"), (9.78, 2, 1112, 86, 7, "fall"),
    (10.03, 8, 1172, 0, 0), (10.36, 11, 1114, 0, 2),
    (10.72, 11, 1095, 0, 0)
]
# Start, camera target x/y, zoom, duration. Hold the stills during hit stop.
CAMERA = [
    (0, 700, 545, .79, 0), (.10, 730, 574, .89, 1.33),
    (1.56, 798, 603, 1.035, .36), (2.08, 836, 559, .86, .4),
    (2.72, 904, 635, 1.09, .64), (3.48, 663, 545, .87, 0),
    (4.1, 604, 542, .80, .76), (5.16, 955, 604, 1.21, .29),
    (6.31, 382, 660, 1.23, .42), (6.84, 334, 593, 1.34, .58),
    (7.44, 320, 508, 1.15, .55), (8.12, 424, 570, 1.04, 0),
    (9.46, 700, 540, .78, .35), (10.5, 700, 540, .80, .82)
]


def track(keys):
    return [dict(t=t, frame=f, x=x, height=h, angle=angle, curve=mode[0] if mode else "smooth")
            for t, f, x, h, angle, *mode in keys]


def opening(prop, write):
    if not OUTPUT.exists():
        render()
    write("data/kage-duel.json", {
        "duration": LENGTH, "sumi": track(SUMI), "bf": track(BF),
        "shots": [dict(t=t, x=x, y=y, zoom=z, duration=d) for t, x, y, z, d in CAMERA]
    })
    root = "stages/last-stop-fx/"
    for index, name in enumerate(("duel-sumi", "duel-sumi-motion", "duel-bf", "duel-bf-motion")):
        path = FX / name
        atlas = ET.Element("TextureAtlas", imagePath=name + ".png")
        with Image.open(path.with_suffix(".png")) as sheet:
            ink = sheet.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
            for i in range(6):
                row, col = divmod(i, 3)
                # The bottom-right scarf starts on row 508. Keep it with its owner.
                split = 504 if col == 2 or name == "duel-bf" else 512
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
    for i, card in enumerate(("duel-hit", "duel-fury")):
        prop(f"duelCard{i}", root+card, 0, 0, 400+i, alpha=0, scroll=(0, 0))
    for i in range(2):
        prop(f"duelBar{i}", "#0d0a18", -640, 668*i, 410+i, (2560, 52), 0, (0, 0))
    prop("duelImpact", root+"rays", 0, 0, 309, alpha=0)
    prop("duelRing", root+"shockwave", 0, 0, 310, alpha=0)
    prop("duelLight", root+"halo", 0, 0, 199, alpha=0)
