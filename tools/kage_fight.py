"""Full-body, costume-specific cels and timed contacts for the playable fights."""
from math import cos, radians, sin, pi
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import find_objects, label, gaussian_filter1d

from kage_charge_art import draw_charge_art
from kage_chart import BPM, THEMES, drop_cues
from kage_duel import FX

ROLES = ("sumi","bf")
RATE = 24
# Guard, windup, sprint, jab, straight, cover, rising punch, landing,
# knee, flying kick, stagger, launch. Scale from the stance rather than
# shrinking the outstretched limbs into the same box as a crouch.
HEIGHTS = [459,451,368,445,436,438,469,343,456,390,431,347]


def costumes(role, theme):
    name = f"rush-{role}-{theme}"
    atlas = ET.Element("TextureAtlas", imagePath=name+".png")
    with Image.open(FX / (name+".png")) as sheet:
        ink = np.asarray(sheet.getchannel("A")) >= 128
    regions, _ = label(ink)
    boxes = {}
    for i, (ys,xs) in enumerate(find_objects(regions),1):
        if (xs.stop-xs.start)*(ys.stop-ys.start) < 2800:
            continue
        col = int((xs.start+xs.stop)*2/ink.shape[1])
        row = int((ys.start+ys.stop)*1.5/ink.shape[0])
        key = 4*row+col
        assert key not in boxes, (name,key,xs,ys)
        boxes[key] = (xs.start,ys.start,xs.stop,ys.stop,i)
    assert sorted(boxes)==list(range(12)), (name,boxes)
    metrics = []
    for frame in range(12):
        x,y,x2,y2,idx = boxes[frame]
        w, h = x2-x,y2-y
        assert min(x,y,ink.shape[1]-x2,ink.shape[0]-y2)>=2, (name,frame)
        cell = regions[y-2:y2+2,x-2:x2+2]
        assert ((cell!=0)&(cell!=idx)).sum()<70, (name,frame)
        ET.SubElement(atlas, "SubTexture", name=f"pose{frame:04d}", x=str(x-2), y=str(y-2),
                      width=str(w+4), height=str(h+4), frameX=str(w//2+2-400),
                      frameY=str(h+2-700), frameWidth="800", frameHeight="800")
        size = HEIGHTS[frame]*(.91 if role=="bf" else 1)/h
        # Locate the outer glove or the sole within its pose-specific band.
        # The kicking foot, not the trailing scarf, determines contact.
        yy,xx = np.where(cell==idx)
        sign = 1 if role=="sumi" else -1
        center = {4:.45,5:.43,6:.13,9:.64}.get(frame,.50)
        band = abs((yy-2)/h-center)<(.085 if frame==5 else .105)
        reach = sign*(xx-2-w//2)
        edge = np.max(reach[band])
        tip = band & (reach>edge-5)
        metrics.append((round(size,5),sign*(edge-8)*size,(np.median(yy[tip])-2-h)*size))
    ET.indent(atlas)
    ET.ElementTree(atlas).write(FX / (name+".xml"),encoding="utf-8",xml_declaration=True)
    return metrics

# Attacker, attacking pose, lean and lift. Two means both players strike.
MOVES = {
    "J": (0,4,0,0), "B": (0,4,12,0), "K": (0,9,-7,84),
    "H": (0,9,-21,95), "D": (0,4,14,114),
    "P": (1,4,2,0), "F": (1,9,-7,82), "R": (1,9,-18,112),
    "A": (1,4,13,105), "U": (1,6,9,12),
    "C": (2,4,0,0), "L": (2,9,-7,111), "X": (2,4,5,85),
    "RUSH": (1,4,3,100)
}


# One letter per existing accent. Each row is an eight-bar exchange.
ROUNDS = [
    "WJPBC JBKPF CPJPU PKJBL JJPBC BJPKU FPCKP JBCUX",
    "WKJFP HBPKC FKJDP JPKUL KFBJA DCHFP KPDAU HKPFL",
    "WBJPU KJBCF APHJC DBJPL FBKPA HJDPF CPBJU AKHFX",
    "WKPDA FKHPL DJAPK HRFCX KPHFA JDAPU HFKCP DAKFL",
    "WDPKL AFHCU KPJFD BPCKX HDKPA CFJPX KDHFA JPUX"
]


def impact(move, beat, number, outfits, finale):
    side, action, lean, lift = MOVES[move]
    sign = (-1)**(number+1)
    sweep = sin(beat*pi/8) if beat <= 16 else sin(beat*pi/4)
    center = round(700 + 78*sign*sweep + 32*sin(beat*pi/2))
    if move=="RUSH":
        center = 503
    elif beat==1:
        center = 609
    elif beat==1.5:
        center = 651
    if finale:
        center = 700
    offsets = []
    for actor, outfit in enumerate(outfits):
        attacks = side in (actor,2)
        pose = action if attacks else 5
        angle = (1-2*actor)*(lean if attacks else -3)
        _,dx,dy = outfit[pose]
        a = radians(angle)
        offsets.append((pose,angle,dx*cos(a)-dy*sin(a),dx*sin(a)+dy*cos(a)))
    y = round(870 + min(v[3] for v in offsets) - lift)
    targets = [(pose,center-dx,870-y+dy,angle) for pose,angle,dx,dy in offsets]
    return dict(t=beat,move=move,x=center,y=y,side=side),targets


def round_hits(number,drop,sheets):
    seq = "".join(ROUNDS[number].split())
    assert len(seq) == len(drop["hits"]) and seq[0] == "W"
    beats = [round((t-drop["start"])*BPM/60000,4) for t in drop["hits"]]
    hits = [dict(t=0,move="W",x=305,y=512,side=0)]
    targets = [None]
    for i, (t,move) in enumerate(zip([.5]+beats[1:],["RUSH"]+list(seq[1:])),1):
        # The final exchange is always a simultaneous flying cross.
        final = i==len(seq)
        if final:
            move = "X"
        cuts = sum(ms <= drop["start"]+t*60000/BPM+.01 for ms in drop["cuts"])
        theme = drop["primary" if cuts%2 else "answer"]
        hit,pair = impact(move,t,number,[sheets[r][theme-1] for r in ROLES],final)
        hits.append(hit)
        targets.append(pair)
    return hits,targets


def choreograph(actor, hits, targets, end):
    home = 305 if actor==0 else 1095
    direction = 1-2*actor
    keys = []

    def key(t,pose,x,h=0,angle=0):
        assert not keys or t > keys[-1][0], (keys[-1],t)
        keys.append([t,pose,x,h,angle])

    # The rush takes half a beat. The original, fully lit levitating
    # costume remains visible until the charging runner is almost on him.
    if actor==0:
        key(0,8,305,98,-4)
        key(.23,8,305,105,1)
        key(.33,0,309,109,-3)
        key(.41,5,311,105,-4)
    else:
        key(0,7,1095,0,-1)
        key(.08,1,1054,4,-10)
        key(.17,2,952,33,-7)
        key(.29,2,810,86,-2)
        key(.39,3,746,107,2)

    for i,hit in enumerate(hits[1:],1):
        t = hit["t"]
        pose,x,h,a = targets[i][actor]
        before = t-hits[i-1]["t"]
        attacks = hit["side"] in (actor,2)
        last = i==len(hits)-1
        if i>1:
            kick = pose==9
            drive = direction* (64 if attacks else 13)
            if before>=1:
                key(t-.35,8 if kick else 1 if attacks else 0,x-drive,12 if kick else 0,-direction*4)
            if attacks:
                key(t-.205,8 if kick else 7 if pose==6 else 1,x-drive*.87,h*.31, direction*4)
                key(t-.103,8 if kick else 3,x-drive*.50,h*.78,a*.57)
            else:
                key(t-.175,0,x-drive,h*.52,direction*2)
                key(t-.085,5,x-6*direction,h*.78,a*.61)
        key(t,pose,x,h,a)
        if last:
            # Hit stop, then fly clear of the center as the brush reveals
            # the sunset platform. Finish the arc *before* handing off to mics.
            fly = end+.375-t
            key(t+.086,pose,x+direction*3,h+3,a-2*direction)
            key(t+fly*.22,10,x+(home-x)*.15,h+38,-direction*6)
            key(t+fly*.45,11,x+(home-x)*.48,186,-direction*12)
            key(t+fly*.69,11,x+(home-x)*.82,143,-direction*4)
            key(t+fly*.86,8,home-direction*6,63,direction*4)
            key(t+fly,7,home-direction*12,0,direction*2)
            key(end+.49,7,home-direction*5,0,0)
            key(end+13/24,0,home,0,0)
            key(end+2/3,0,home,0,0)
            break
        after = hits[i+1]["t"]-t
        away = -direction*(36 if attacks else 56)
        heavy = hit["move"] in ("RUSH","U","A","D","R","K","F","H")
        if after == .5:
            # Follow the knockback into a fast counter rather than stopping
            # then trying to close the whole distance in a single frame.
            away = .55*(targets[i+1][actor][1]-x)+away*.45
        key(t+.072,pose,x+direction*(5 if attacks else -6),h+3,a+direction*(1 if attacks else -3))
        follow = (8 if pose==9 else 3) if attacks else (10 if heavy else 5)
        key(t+.18,follow,x+away*.62,h*.8+(0 if attacks else 23),-direction*4)
        if after>=.75:
            next_center = hits[i+1]["x"]
            mid = .65*hit["x"]+.35*next_center
            key(t+.314,1 if attacks else 5,x+away,h*.42,-direction*4)
            key(t+after*.51,7 if h>140 else 0,mid-direction*(240 if actor==0 else 226),0,direction*2)
    return keys


def compile_track(keys,hits):
    # Pose changes have their own exposure times. Body motion is continuous
    # at every render frequency, even through the held drawings.
    k = np.asarray(keys)
    times = np.arange(round(k[-1,0]*RATE)+1)/RATE
    motion = PchipInterpolator(k[:,0],k[:,2:])(times)
    soft = gaussian_filter1d(motion,1.95,axis=0,mode="nearest")
    for t in [h["t"] for h in hits]+[k[-1,0]]:
        i = round(t*RATE)
        lo,hi = max(0,i-5),min(i+6,len(times))
        bell = .5+.5*np.cos(np.arange(lo-i,hi-i)*pi/5)
        soft[lo:hi] += bell[:,None]*(motion[i]-soft[i])
    poses = k[np.searchsorted(k[:,0],times+.0005,side="right")-1,1]
    return [[int(frame),round(x,2),round(max(0,h),2),round(a,2)]
            for frame,(x,h,a) in zip(poses,soft.tolist())]


def battle(number,drop,sheets):
    hits,targets = round_hits(number,drop,sheets)
    end = round((drop["end"]-drop["start"])*BPM/60000,4)
    result = {"hits":hits,"rate":RATE,"end":end}
    for side,role in enumerate(ROLES):
        keys = choreograph(side,hits,targets,end)
        result[role] = compile_track(keys,hits)
    return result

def fighting(prop, write):
    draw_charge_art()
    sheets = {role:[costumes(role,theme) for theme in THEMES] for role in ROLES}
    scales = [[p[0] for p in outfit] for role in ROLES for outfit in sheets[role]]
    rounds = [battle(i,drop,sheets) for i,drop in enumerate(drop_cues())]
    write("data/kage-fight.json", {"rounds":rounds,"scales":scales}, compact=True)
    fx = "stages/last-stop-fx/"
    for side,role in enumerate(ROLES):
        for i,theme in enumerate(THEMES):
            slot = side*5+i
            for layer,z in (("Actor",215),("Trail",178)):
                prop(f"clash{layer}{slot}",fx+f"rush-{role}-{theme}",0,0,z+slot,alpha=0,frames="pose")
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
