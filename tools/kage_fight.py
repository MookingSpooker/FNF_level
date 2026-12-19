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


# Extra sheets contain both characters, one per row. The original sprite
# sheets stay intact. The frame name also determines its runtime art layer.
STEP, STRIDE, LUNGE, SIDEKICK = range(12,16)
HEIGHTS.extend([449,393,375,470])


def sprites(name, rows):
    with Image.open(FX / (name+".png")) as sheet:
        ink = np.asarray(sheet.getchannel("A")) >= 128
    regions, _ = label(ink)
    boxes = {}
    for i, (ys,xs) in enumerate(find_objects(regions),1):
        if (xs.stop-xs.start)*(ys.stop-ys.start) < 2800:
            continue
        col = int((xs.start+xs.stop)*2/ink.shape[1])
        row = int((ys.start+ys.stop)*rows/2/ink.shape[0])
        key = 4*row+col
        assert key not in boxes, (name,key,xs,ys)
        boxes[key] = (xs.start,ys.start,xs.stop,ys.stop,i)
    assert sorted(boxes)==list(range(4*rows)), (name,boxes)
    return regions, boxes


def costumes(role, theme):
    steps = role is None
    name = f"steps-{theme}" if steps else f"rush-{role}-{theme}"
    atlas = ET.Element("TextureAtlas", imagePath=name+".png")
    regions, boxes = sprites(name, 2 if steps else 3)
    metrics = []
    for slot in range(len(boxes)):
        frame = STEP+slot%4 if steps else slot
        bf = slot>=4 if steps else role=="bf"
        sign = -1 if bf else 1
        x,y,x2,y2,idx = boxes[slot]
        # Sumi's trailing scarf reaches into the neighboring punch's column.
        # End the atlas window at the glove and keep that tip out of the kick.
        if steps and slot==3:
            x = max(x,boxes[2][2]+4)
        w, h = x2-x,y2-y
        assert min(x,y,regions.shape[1]-x2,regions.shape[0]-y2)>=2, (name,frame)
        cell = regions[y-2:y2+2,x-2:x2+2]
        assert ((cell!=0)&(cell!=idx)).sum()<70, (name,frame)
        size = round(HEIGHTS[frame]*(.91 if bf else 1)/h,5)
        yy,xx = np.where(cell==idx)
        center_x = w//2+2
        # Register all single-support poses to the SAME sole, even when the
        # outstretched leg or scarf shifts the drawing's bounding box.
        if frame in (STEP,8,SIDEKICK):
            center_x = round(np.median(xx[yy>=h-6]) + sign*28/size)
        assert 0 < 400-center_x < 800-(w+4)
        ET.SubElement(atlas, "SubTexture", name=f"pose{slot:04d}", x=str(x-2), y=str(y-2),
                      width=str(w+4), height=str(h+4), frameX=str(center_x-400),
                      frameY=str(h+2-700), frameWidth="800", frameHeight="800")
        # Store only the leading silhouette of each scanline, in stage units.
        edge = np.full(h+4,-999)
        np.maximum.at(edge, yy, sign*(xx-center_x))
        rows = np.flatnonzero(edge!=-999)
        metrics.append((size,edge[rows]*size,(rows-2-h)*size))
    ET.indent(atlas)
    ET.ElementTree(atlas).write(FX / (name+".xml"),encoding="utf-8",xml_declaration=True)
    return metrics


# (Attacker, action, lean, lift). The supporting shoe is on the stage for
# jabs, lunges, standing kicks and counters. Save flight for deliberate jumps.
MOVES = {
    "J": (0,4,0,0), "B": (0,LUNGE,0,0), "K": (0,SIDEKICK,0,0),
    "H": (0,9,-14,93), "D": (0,LUNGE,0,0),
    "P": (1,4,0,0), "F": (1,SIDEKICK,0,0), "R": (1,9,-14,93),
    "A": (1,LUNGE,0,0), "U": (1,6,6,28),
    "C": (2,4,0,0), "L": (2,SIDEKICK,0,0), "X": (2,4,5,85),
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
    # Resolve contact along the two actual silhouettes. Choose a shared
    # vertical band at the striking glove or boot, then solve horizontally.
    # This avoids hauling a shorter fighter into the air to line up a guard.
    figures = []
    for actor,outfit in enumerate(outfits):
        attacks = side in (actor,2)
        pose = action if attacks else 5
        angle = lean if attacks else 0
        _,reach,dy = outfit[pose]
        a = radians(angle)
        dx = reach*cos(a)-dy*sin(a)
        dy = reach*sin(a)+dy*cos(a)
        h = lift if attacks or move=="RUSH" else 0
        figures.append((pose,h,angle,dx,dy-h))
    strike = figures[min(side,1)]
    center_y = {4:.45, 6:.14, 9:.60, LUNGE:.53, SIDEKICK:.56}[action]
    ref = HEIGHTS[action]*(.91 if side==1 else 1)
    band = abs(strike[4]+lift+ref*(1-center_y))<ref*.165
    tip_y = np.median(strike[4][band & (strike[3]>strike[3][band].max()-6)])
    altitudes = np.arange(round(tip_y)-18,round(tip_y)+19)
    def reach_at(actor,altitude):
        _,_,_,dx,dy = figures[actor]
        return dx[abs(dy-altitude)<2.5].max(initial=-999)
    level = int(max(altitudes,key=lambda y: reach_at(0,y)+reach_at(1,y)-.25*abs(y-tip_y)))
    targets = []
    for actor,(pose,h,angle,_,_) in enumerate(figures):
        reach = reach_at(actor,level)
        assert reach > 20, (move,actor,level)
        sign = 1-2*actor
        targets.append((pose,center-sign*(reach-6),h,sign*angle))
    return dict(t=beat,move=move,x=center,y=870+level,side=side),targets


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
        hit["theme"] = theme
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

    # Boyfriend pushes off, strides, brings his knee through, then comes
    # up to meet Sumi. Sumi keeps the original hover for the first 1/4 beat.
    if actor==0:
        key(0,8,305,98,-4)
        key(.23,8,305,105,1)
        key(.33,0,309,109,-3)
        key(.41,5,311,105,-4)
    else:
        key(0,7,1095)
        key(.062,2,1061)
        key(.164,STRIDE,961)
        key(.28,8,828,38,-4)
        key(.39,3,746,87,-2)

    for i,hit in enumerate(hits[1:],1):
        t = hit["t"]
        pose,x,h,a = targets[i][actor]
        before = t-hits[i-1]["t"]
        attacks = hit["side"] in (actor,2)
        last = i==len(hits)-1
        kick = pose in (9,SIDEKICK)
        if i>1:
            # Load the supporting leg, then drive through. A standing kick
            # pivots over the same shoe from chamber through retraction.
            drive = direction*(63 if pose==LUNGE else 37 if attacks else 8)
            if before>=1:
                if kick:
                    key(t-.30,STEP,x-direction*11)
                elif pose==LUNGE:
                    key(t-.30,STRIDE,x-drive)
                else:
                    key(t-.30,1 if attacks else 0,x-drive)
            if pose==SIDEKICK:
                key(t-.16,8,x)
            elif kick:
                key(t-.16,8,x-direction*18,16,-direction*3)
            elif h>0:
                key(t-.16,7 if pose==6 else 2,x-drive,0)
                key(t-.08,3 if pose==4 else 1,x-drive*.45,h*.6,a*.5)
            elif attacks:
                key(t-.16,2 if pose==LUNGE else 1,x-drive*.67)
                key(t-.08,3,x-drive*.33)
            else:
                key(t-.16,0,x-drive)
                key(t-.08,5,x)

        key(t,pose,x,h,a)
        if last:
            # A brief stop on the double punch, then explode apart. The
            # shutter opens with the shockwave, before the brush wipe.
            fly = end+.375-t
            key(t+.113,pose,x+direction*2,h+1,a)
            key(t+.205,10,x+(home-x)*.15,h+38,-direction*6)
            key(t+fly*.45,11,x+(home-x)*.48,186,-direction*12)
            key(t+fly*.69,11,x+(home-x)*.82,143,-direction*4)
            key(t+fly*.86,8,home-direction*6,63,direction*4)
            key(t+fly,7,home-direction*12,0,direction*2)
            key(end+.49,7,home-direction*5,0,0)
            key(end+13/24,0,home,0,0)
            key(end+2/3,0,home,0,0)
            break

        after = hits[i+1]["t"]-t
        next_x = targets[i+1][actor][1]
        step = next_x-x
        stagger = not attacks and hit["move"] in ("RUSH","U","A","D","R","K","F","H")
        rebound = -direction*(14 if attacks else 32)
        retract = 8 if kick else 3 if attacks else 10 if stagger else 5
        key(t+.081,pose,x,h,a)
        if pose==SIDEKICK:
            key(t+.153,8,x)
        else:
            key(t+.153,retract,x+rebound*.54,h*.72,-direction*4 if h else 0)
        if after<.75:
            # Quick counter: one compact passing step fits between accents.
            via = STEP if abs(step)>52 else 0
            key(t+.248,via,x+.46*step,0)
        else:
            # Step under the hips before widening back out to the guard.
            # Alternate catch steps with a longer stride for a forward chase.
            retreat = x+rebound
            travel = next_x-retreat
            key(t+.288,7 if h>65 else 1 if attacks else 5,retreat)
            step_pose = STRIDE if travel*direction>92 else STEP
            if abs(travel)<32 and pose!=LUNGE:
                step_pose = 0 if attacks else 5
            key(t+.385,step_pose,retreat+travel*.32)
            advance = 2 if travel*direction>92 else 0
            key(t+min(.569,.68*after),advance,retreat+travel*.66)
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
    # Ease into a locked support foot. This also keeps feet planted when the
    # neighboring keys are smoothed, especially in the half-beat exchanges.
    for hit in hits:
        i = round(hit["t"]*RATE)
        if poses[i]==SIDEKICK:
            for j in range(i-5,i+6):
                strength = min(1,(6-abs(i-j))/3)
                soft[j] += (motion[i]-soft[j])*strength
        elif poses[i]==4 and hit is hits[-1]:
            soft[i:i+3] = motion[i]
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
    for i,theme in enumerate(THEMES):
        steps = costumes(None,theme)
        for side,role in enumerate(ROLES):
            sheets[role][i].extend(steps[4*side:4*side+4])
    scales = [[p[0] for p in outfit] for role in ROLES for outfit in sheets[role]]
    rounds = [battle(i,drop,sheets) for i,drop in enumerate(drop_cues())]
    write("data/kage-fight.json", {"rounds":rounds,"scales":scales}, compact=True)
    fx = "stages/last-stop-fx/"
    for side,role in enumerate(ROLES):
        for i,theme in enumerate(THEMES):
            slot = side*5+i
            for layer,z in (("Actor",215),("Trail",178)):
                prop(f"clash{layer}{slot}",fx+f"rush-{role}-{theme}",0,0,z+slot,alpha=0,frames="pose")
                prop(f"step{layer}{slot}",fx+f"steps-{theme}",0,0,z+slot,alpha=0,frames="pose")
    prop("clashPulse", fx+"clash-flare", 0, 0, 308, alpha=0)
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
