"""Compile fight drawings and contacts from the unchanged drum and cut cues."""
from math import sin, pi
import xml.etree.ElementTree as ET

from PIL import Image

from kage_charge_art import draw_charge_art
from kage_chart import BPM, drop_cues
from kage_duel import FX


def aerial_atlas(role):
    name = "clash-" + role
    atlas = ET.Element("TextureAtlas", imagePath=name+".png")
    with Image.open(FX / (name+".png")) as sheet:
        # The scarf and diving fist extend across the nominal thirds.
        alpha = sheet.getchannel("A").point(lambda p: 255 if p >= 128 else 0)
        for i in range(6):
            row, col = divmod(i, 3)
            cuts = [0, 466 if row else 462, 978 if row else 1020, 1536]
            box = (cuts[col], row*512, cuts[col+1], row*512+512)
            x, y, right, bottom = alpha.crop(box).getbbox()
            w, h = right-x, bottom-y
            ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(box[0]+x-2), y=str(box[1]+y-2),
                          width=str(w+4), height=str(h+4), frameX=str(w//2+2-300),
                          frameY=str(h+2-540), frameWidth="600", frameHeight="560")
    ET.indent(atlas)
    ET.ElementTree(atlas).write(FX / (name+".xml"), encoding="utf-8", xml_declaration=True)


# Each move has an anticipation, passing pose, impact and follow-through for
# both sides. X is relative to the contact point. Heights are above the stage.
# First two values are the impact height on screen and the attacking side.
MOVES = {
    # Sumi's double jab, low punch and aerial attacks.
    "J": (591, 0, (12,14,15,14, -228,0,1), (12,13,1,13, 169,0,-2)),
    "B": (688, 0, (8,20,21,20, -230,0,1), (15,16,1,7, 163,0,-7)),
    "K": (626, 0, (20,24,25,24, -249,97,0), (12,13,27,14, 105,0,0)),
    "H": (494, 0, (0,24,26,24, -224,0,0), (7,12,13,14, 135,100,0)),
    "D": (588, 0, (7,1,29,8, -247,94,0), (7,12,13,1, 135,0,0)),
    # Boyfriend's counters, uppercut, and airborne follow-ups.
    "P": (594, 1, (12,17,19,17, -195,0,4), (18,19,20,19, 156,0,11)),
    "F": (608, 1, (12,17,27,17, -135,0,0), (15,24,25,24, 204,130,0)),
    "R": (522, 1, (12,17,19,18, -194,0,4), (21,24,26,24, 175,0,0)),
    "A": (561, 1, (0,12,19,18, -195,0,4), (21,18,29,19, 221,181,0)),
    "U": (517, 1, (8,17,22,28, -159,12,-4), (9,22,10,23, 181,8,-4)),
    # Fists meet in the middle, or both spring off the floor.
    "C": (611, 2, (13,14,2,13, -234,0,0), (18,19,20,19, 187,0,5)),
    "L": (575, 2, (0,24,25,23, -250,145,0), (7,24,25,14, 207,163,0)),
    "X": (562, 2, (7,1,29,28, -247,121,0), (15,18,29,28, 223,179,0)),
}


# One letter per existing accent. Each row is an eight-bar exchange. Repeat
# the first four bars with a variation when the background cuts accelerate.
ROUNDS = [
    "WJPBC JBKPF CPJPU PKJBL JJPBC BJPKU FPCKP JBCUX",
    "WKJFP HBPKC FKJDP JPKUL KFBJA DCHFP KPDAU HKPFL",
    "WBJPU KJBCF APHJC DBJPL FBKPA HJDPF CPBJU AKHFX",
    "WKPDA FKHPL DJAPK HRFCX KPHFA JDAPU HFKCP DAKFL",
    "WDPKL AFHCU KPJFD BPCKX HDKPA CFJPX KDHFA JPUX"
]


def battle(number, drop):
    seq = "".join(ROUNDS[number].split())
    assert len(seq) == len(drop["hits"]) and seq[0] == "W"
    tracks = {"sumi": [], "bf": []}
    impacts = []
    period = 60000 / BPM
    end = round((drop["end"]-drop["start"])/period, 4)
    beats = [round((t-drop["start"])/period, 4) for t in drop["hits"]]

    def key(side, beat, frame, x, height=0, angle=0, curve="smooth"):
        rows = tracks["sumi" if side == 0 else "bf"]
        t = round(beat, 5)
        assert not rows or t > rows[-1]["t"], (number, beat, rows[-1])
        rows.append(dict(t=t, frame=frame, x=round(x, 1), height=round(height, 1),
                         angle=angle, curve=curve))

    # The existing two-beat charge releases into a ranged parry. Rush into
    # the first hand-to-hand strike while the camera pulls out.
    impacts.append(dict(t=0, move="W", x=933, y=601, side=0))
    key(0, 0, 11, 305, 98, -3)
    key(0, .17, 5, 305, 86, 2, "fall")
    key(0, .38, 7, 324, 0, 0, "in")
    key(0, .55, 1, 396, 24, 0, "linear")
    key(1, 0, 1, 1095)
    key(1, .17, 14, 1143, 32, 4, "fall")
    key(1, .38, 16, 1104, 0, -3)
    key(1, .55, 7, 1040, 0, -1)

    for i, move in enumerate(seq[1:], 1):
        t = beats[i]
        before = t - beats[i-1]
        after = (beats[i+1] if i+1 < len(seq) else end) - t
        y, attacker, left, right = MOVES[move]
        # Shift the whole exchange with the pan, keeping both silhouettes
        # on stage and the contact point between the two arrow banks.
        sign = -1 if number % 2 == 0 else 1
        pan = (1 if t < 8 else -1) if t < 16 else (-1 if int(t/4) % 2 else 1)
        cx = round(700 + 61*pan*sign + 59*sin(pi*t/2) + (26 if attacker == 0 else -26 if attacker == 1 else 0))
        impacts.append(dict(t=t, move=move, x=cx, y=y, side=attacker))
        last = i+1 == len(seq)
        for side, (prep, drive, hit, recoil, dx, h, angle) in enumerate((left, right)):
            direction = -1 if side == 0 else 1
            base = cx+dx
            attacks = attacker in (side, 2)
            pull = 68 if attacks else 32
            if before >= .75:
                key(side, t-.32, prep, cx+direction*(245+pull*.45), 0,
                    -3*direction, "in")
            key(side, t-.14, drive, base+direction*pull, h*.65,
                round(angle*.55), "linear")
            key(side, t, hit, base, h, angle)
            key(side, t+.105, hit, base, h, angle, "out")
            if last:
                # Spring apart on the final clash. Return to the singing
                # anchors at exactly the old drop exit, even on the short cut.
                home = 305 if side == 0 else 1095
                key(side, t+after*.56, 28, home-direction*47, 133, direction*9, "fall")
                key(side, t+after*.84, 23 if side == 0 else 8, home, 25, direction*3)
                key(side, end, 11 if side == 0 else 7, home, 92 if side == 0 else 0)
            else:
                hop = (54 if not attacks else h*.6) if after >= .75 else 11
                key(side, t+.24, recoil, base+direction*(49 if attacks else 81),
                    hop, direction*(3 if attacks else 6), "fall")
                if after >= .75:
                    key(side, t+after*.5, (0 if i%2 else 12) if side == 0 else (7 if i%2 else 12),
                        cx+direction*250, 0, direction)
    return dict(**tracks, hits=impacts)


def fighting(prop, write):
    draw_charge_art()
    rounds = [battle(i, drop) for i, drop in enumerate(drop_cues())]
    write("data/kage-fight.json", rounds, compact=True)
    fx = "stages/last-stop-fx/"
    for n, role in enumerate(("sumi", "bf")):
        aerial_atlas(role)
        for layer, z in (("Actor", 213), ("Trail", 178)):
            prop(f"clash{layer}{n}", fx+"clash-"+role, 0, 0, z+n, alpha=0, frames="pose")
    prop("clashStar", fx+"clash-star", 0, 0, 311, alpha=0)
    prop("clashGlow", fx+"halo", 0, 0, 113, alpha=0)
    prop("clashFlare", fx+"clash-flare", 0, 0, 114, alpha=0)
    prop("clashArc", fx+"clash-flare", 0, 0, 115, alpha=0)
    prop("clashFloor", fx+"seal", 0, 0, 13, alpha=0)
    for i in range(12):
        prop(f"clashMote{i}", fx+"spark", 0, 0, 116+i, alpha=0)
    prop("clashMeter", fx+"clash-meter", 0, 0, 449, alpha=0, scroll=(0, 0))
    for i in range(5):
        prop(f"clashPip{i}", fx+"clash-pip", 0, 0, 450+i, alpha=0, scroll=(0, 0))
