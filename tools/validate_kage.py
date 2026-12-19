"""Audit shipped files, note spacing and acoustic timing, independently of chart generation."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
from scipy.signal import find_peaks, correlate

from build_kage import ROOT, MOD, OGG, SOURCE, SONG, DIST

RATE = 44100
LEVELS = ("easy", "normal", "hard", "erect", "nightmare")
# Freeze both sides of the 1.4 score independently of the camera event list.
NOTES_V14 = {
    "": "23993765f3acc0cfc1999679b563b877f28520a0ab1c231f99d8d4ba08f8ef3b",
    "-erect": "2295ff3137ad4b40fffc82111ef0c8408b23a3bf011e3d3a078f6daa301e9710",
}
# SHA-256 of each 1.2 player row, including exact timestamps, lanes and holds.
PLAYER_V12 = {
    "easy": "36521382ca67759ebdb8b5ff062e8f1bca8c4d8fce1e3128ceb9cb732c4055f3",
    "normal": "275e45222cecab09131747408f41f33711057b875acde1c8c0f599c9182016ab",
    "hard": "cc1905cf000a702e79c9548db9e85116fa8acd77852a8cbcaf8e353f738f24ef",
    "erect": "f1184986afee7880c66731d492c497d314277f5d60655a3b2722c24d7ed56e2b",
    "nightmare": "5c336c025a3b16e52b45ed0ee97d8ab0aeb76612b8468e57867ffd3ef6d95002",
}


def read(path):
    return json.loads((MOD / path).read_text(encoding="utf-8"))


def decode(path, channels=1):
    return np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", str(channels),
        "-ar", str(RATE), "-f", "f32le", "-"
    ]), dtype="<f4")


def audio_checks(source):
    ref, mix = decode(source), decode(OGG)
    assert len(ref) == len(mix), "Audio length changed"
    similarity = float(np.corrcoef(ref, mix)[0, 1])
    assert similarity > .995
    # Compare identical five-second phrases 40 bars apart. This estimate
    # involves neither metadata time changes nor generated note times.
    start = RATE * 8
    later = RATE * 78
    window = RATE * 5
    corr = correlate(ref[later:later + window + RATE], ref[start:start + window], mode="valid")
    period = (later + int(corr.argmax()) - start) / RATE / 160
    return {"samples": len(ref), "rate_hz": RATE, "duration_ms": len(ref) / RATE * 1000,
            "mono_correlation": round(similarity, 7), "measured_bpm": round(60 / period, 5)}, mix


def onset_errors(mix, times):
    # Positive spectral change in a ~23 ms window, every 2 ms. Use
    # the strongest distinct attack within 33 ms of each authored hit.
    x = np.lib.stride_tricks.sliding_window_view(np.pad(mix[::2], 256), 512)[::44]
    spectrum = np.sqrt(abs(np.fft.rfft(x * np.hanning(512))))
    flux = np.maximum(0, spectrum[2:] - spectrum[:-2]).sum(axis=1)
    peaks = find_peaks(flux, distance=14, height=24)[0]
    attacks = (peaks + 1) * 88000 / RATE + 3
    errors = []
    for t in sorted(times):
        nearby = np.flatnonzero(abs(attacks - t) <= 33)
        assert len(nearby), f"No mix attack near {t} ms"
        best = nearby[np.argmax(flux[peaks[nearby]])]
        errors.append(abs(attacks[best] - t))
    return dict(zip(("median", "p95", "max"), np.round(np.percentile(errors, [50, 95, 100]), 2).tolist()))


def check_cast(props):
    images = MOD / "images"
    assert props["cabinet"]["position"] == props["leds"]["position"] == [408, 498]
    for name in ("cabinet", "leds"):
        assert Image.open(images / (props[name]["assetPath"] + ".png")).size == (584, 300)
    for i, theme in enumerate(("station", "neon", "tide", "grove", "frost", "ember")):
        for prefix, role, z in [("player", "bf", 301), ("dancer", "gf", 101),
                                ("reply", "sumi", 202), ("release", "bf", 302)]:
            p = props[f"{prefix}{i}"]
            path = images / p["assetPath"]
            sheet = "follow" if prefix in ("release", "reply") else "kage"
            assert path.stem == f"{sheet}-{role}-{theme}"
            assert p["zIndex"] == z and p["alpha"] == 0
            assert p["animType"] == "sparrow" and p["animations"][0]["prefix"] == "pose"
            assert p["position"] == props[prefix + "0"]["position"]
            atlas = ET.parse(path.with_suffix(".xml")).getroot()
            assert atlas.get("imagePath") == path.name + ".png"
            assert [f.get("name") for f in atlas] == [f"pose{j:04d}" for j in range(6)]
            with Image.open(path.with_suffix(".png")) as sprite:
                assert sprite.mode == "RGBA" and sprite.size == (1536, 1024)
                ink = np.asarray(sprite.getchannel("A")) > 128
            seen = np.zeros_like(ink)
            for f in atlas:
                x, y, w, h = [int(f.get(k)) for k in ("x", "y", "width", "height")]
                dx, dy = -int(f.get("frameX")), -int(f.get("frameY"))
                assert 0 <= dx <= int(f.get("frameWidth")) - w
                assert 0 <= dy <= int(f.get("frameHeight")) - h
                cell = ink[y:y+h, x:x+w]
                assert cell.shape == (h, w) and cell.sum() > 70000
                assert not cell[[0, -1], :].any() and not cell[:, [0, -1]].any()
                assert not seen[y:y+h, x:x+w].any()
                seen[y:y+h, x:x+w] = True
                X, Y = p["position"]
                scale = p["scale"][0]
                assert X + 300 * scale == {"bf": 1095, "gf": 700, "sumi": 305}[role]
                if role != "gf":
                    sole = np.where(cell.any(axis=1))[0][-1] + 1
                    assert abs(Y + (dy + sole) * scale - (878 if role == "bf" else 870)) <= 1
                else:
                    assert Y + (dy + 361) * scale == 514
            assert not ink[~seen].any()


def check_flight(props):
    for z, name in enumerate(("shockwave", "rays", "echo"), 94):
        p = props[name]
        assert p["zIndex"] == z and p["alpha"] == 0 and p["scroll"] == [1, 1]
        assert p["position"] == [-79, 128]
        with Image.open(MOD / "images" / (p["assetPath"] + ".png")) as sprite:
            assert sprite.size == (768, 768) and sprite.mode == "RGBA"
            alpha = np.asarray(sprite.getchannel("A"))
            assert alpha.max() == 255 and not alpha[279:489, 279:489].any()
            assert not (alpha[0].any() or alpha[-1].any() or alpha[:, 0].any() or alpha[:, -1].any())
    for name in ["halo", "orbit", "seal", *(f"spark{i}" for i in range(12))]:
        assert props[name]["alpha"] == 0 and props[name]["zIndex"] < 98
    for i, world in enumerate(("station", "neon", "tide", "grove", "frost", "ember")):
        for part, z, scale in (("mask", 203, .63), ("body", 204, .76)):
            prop = props[f"{part}{i}"]
            assert prop["zIndex"] == z and prop["alpha"] == 0
            assert prop["scale"] == [scale, scale]
            assert prop["assetPath"] == f"characters/float-{world}"
            assert prop["animations"][0]["prefix"] == "pose"
        path = MOD / "images" / prop["assetPath"]
        atlas = ET.parse(path.with_suffix(".xml")).getroot()
        assert atlas.get("imagePath") == path.name + ".png" and len(atlas) == 6
        with Image.open(path.with_suffix(".png")) as sheet:
            assert sheet.mode == "RGBA" and sheet.size == (1536, 1024)
            ink = np.asarray(sheet.getchannel("A")) >= 128
        covered = np.zeros_like(ink)
        for j, frame in enumerate(atlas):
            assert frame.get("name") == f"pose{j:04d}"
            assert frame.get("frameWidth") == frame.get("frameHeight") == "1024"
            x, y, w, h, dx, dy = [int(frame.get(k)) for k in ("x", "y", "width", "height", "frameX", "frameY")]
            cell = ink[y:y+h, x:x+w]
            assert cell.shape == (h, w) and .15 < cell.mean() < .7
            assert not (cell[0].any() or cell[-1].any() or cell[:, 0].any() or cell[:, -1].any())
            assert cell[512+dy, 512+dx], (world, j, "empty neck pivot")
            assert not covered[y:y+h, x:x+w].any()
            covered[y:y+h, x:x+w] = True
        assert not ink[~covered].any()


def outline(duel, masks, side, beat):
    keys = duel[side]
    i = max(i for i, k in enumerate(keys) if k["t"] <= beat)
    key = keys[i].copy()
    if key["t"] != beat:
        # The dodging fighter may still be easing through the same cel.
        assert key["curve"] == "smooth"
        following = keys[i+1]
        u = (beat - key["t"]) / (following["t"] - key["t"])
        for name in ("angle", "height", "x"):
            key[name] += (following[name]-key[name])*u*u*(3-2*u)
    is_player = side == "bf"
    scale = .91 if is_player else 1.02
    frame = key["frame"]
    slot = frame + 24*is_player
    x, y = masks[slot]
    pivot = 220 if key["height"] > 0 else 0
    y = y + pivot
    angle = np.deg2rad(key["angle"] + np.sin(beat * 3.14159))
    c, s = np.cos(angle)*scale, np.sin(angle)*scale
    return (key["x"] + x*c - y*s,
            870 - key["height"] - pivot*scale + x*s + y*c)


def battle_sheets(props):
    sheets = []
    for i in range(10):
        theme = ("neon","tide","grove","frost","ember")[i%5]
        frames = []
        for prefix,total in (("clash",12),("step",8)):
            actor = props[f"{prefix}Actor{i}"]
            path = MOD / "images" / actor["assetPath"]
            assert actor["assetPath"] == props[f"{prefix}Trail{i}"]["assetPath"]
            name = "rush-" + ("sumi-" if i<5 else "bf-") if total==12 else "steps-"
            assert path.name == name + theme
            atlas = ET.parse(path.with_suffix(".xml")).getroot()
            assert len(atlas) == total and atlas.get("imagePath") == path.name+".png"
            with Image.open(path.with_suffix(".png")) as sheet:
                ink = np.asarray(sheet.getchannel("A")) >= 128
            for j, frame in enumerate(atlas):
                if total==8 and j//4 != i//5:
                    continue
                assert frame.get("name") == f"pose{j:04d}"
                x,y,w,h,dx,dy = [int(frame.get(k)) for k in ("x","y","width","height","frameX","frameY")]
                assert 0<=-dx<=800-w and 0<=-dy<=800-h
                cell = ink[y:y+h,x:x+w]
                assert cell.shape == (h,w) and .15 < cell.mean() < .85
                assert not cell[[0,-1]].any()
                # Sumi's long scarf crosses the vertical cell boundary.
                if total==8 and j in (2,3):
                    assert cell[:,[0,-1]].sum()<45
                else:
                    assert not cell[:,[0,-1]].any()
                yy,xx = np.where(cell)
                assert yy.max()-dy == 699
                frames.append((xx-dx-400, yy-dy-700))
        sheets.append(frames)
    return sheets


def check_fights(props):
    timeline = read("data/kage-drops.json")
    data = read("data/kage-fight.json")
    rounds = data["rounds"]
    sheets = battle_sheets(props)
    assert len(rounds) == len(timeline["drops"]) == 5
    for name,p in props.items():
        if name.startswith(("clash","step")):
            assert p["alpha"] == 0
            if name.startswith(("clashMeter","clashPip")):
                assert p["scroll"] == [0,0] and p["zIndex"] > 400
    beat_ms = 60000 / timeline["bpm"]
    gaps, errors, grounded = [], [], []
    plant_count = 0
    for track,drop in zip(rounds,timeline["drops"]):
        hits = track["hits"]
        assert len(hits) == len(drop["hits"])+1
        assert hits[0]["move"] == "W" and hits[1]["move"] == "RUSH" and hits[1]["t"] == .5
        assert hits[-1]["move"] == "X" and hits[-1]["side"] == 2
        assert {h["side"] for h in hits} == {0, 1, 2}
        rate = track["rate"]
        end = track["end"]
        assert abs(end*beat_ms + drop["start"] - drop["end"]) < .01
        for role,home in (("sumi",305),("bf",1095)):
            keys = np.asarray(track[role])
            assert len(keys) == round((end+2/3)*rate)+1
            assert keys[0,1] == home and list(keys[-1,1:]) == [home,0,0]
            assert 0 <= keys[:,0].min() and keys[:,0].max() < 16
            assert {12,13,15}.issubset(keys[:,0])
            grounded.append(keys[:,2]<=3)
            assert grounded[-1].mean()>.80
            assert 0 <= keys[:,2].min() and keys[:,2].max() < 255
            assert np.max(np.linalg.norm(np.diff(keys[:,1:3],axis=0),axis=-1)) < 52
            if role == "bf":
                assert keys[5,0] == 13 and keys[12,1] < 780
            else:
                assert keys[0,2] > 90 and keys[12,2] > 75
            # Contact, airborne recoil, landing, then a grounded handoff.
            finish = keys[round(hits[-1]["t"]*rate):]
            assert finish[0,0] == 4 and 11 in finish[:,0] and 7 in finish[:,0]
            assert finish[:,2].max() > 155
        for hit,time in zip(hits[:1]+hits[2:],drop["hits"]):
            errors.append(abs(drop["start"]+hit["t"]*beat_ms-time))
        for hit in hits[1:]:
            time = drop["start"]+hit["t"]*beat_ms
            count = sum(t <= time+.01 for t in drop["cuts"])
            theme = drop["primary" if count%2 else "answer"]
            for side,role in enumerate(("sumi","bf")):
                slot = side*5+theme-1
                pose,x,h,a = track[role][round(hit["t"]*rate)]
                assert pose in (4,5,6,9,14,15)
                assert hit["theme"]==theme
                if pose==15:
                    plant_count += 1
                    index = round(hit["t"]*rate)
                    plant = np.array(track[role][index-3:index+4])
                    assert plant[0,0]==8 and np.all(plant[:,1:]==[x,0,0])
                    for f in (8,12,15):
                        sx,sy = sheets[slot][f]
                        sole = np.median(sx[sy>=-8])*data["scales"][slot][f]
                        assert abs(sole-(side*2-1)*28)<1, (slot,f,sole)
                px,py = sheets[slot][pose]
                scale = data["scales"][slot][pose]
                # Project the contact point back into that costume's original ink.
                c,s = np.cos(np.deg2rad(a)), np.sin(np.deg2rad(a))
                dx,dy = hit["x"]-x, hit["y"]-(870-h)
                gap = np.min(np.hypot(px*scale-dx*c-dy*s,py*scale+dx*s-dy*c))
                assert gap < 6, (role,hit,gap)
                gaps.append(gap)
    assert max(errors) < .01
    return {"accents_per_drop": [len(r["hits"])-1 for r in rounds], "contacts":len(gaps)//2,
            "grounded_percent":round(float(np.concatenate(grounded).mean()*100),2),
            "planted_kicks":plant_count, "full_body_drawings":sum(map(len,sheets)), "rushes":len(rounds), "mutual_finishes":len(rounds),
            "max_gap_px":round(float(max(gaps)),2), "max_timing_error_ms":round(max(errors),4)}


def check_contacts(duel, masks):
    """Match the two drawn silhouettes at contact and check room for each dodge."""
    # The first five bursts must touch both hand-drawn fighters.
    distances = []
    for hit in duel["hits"][:5]:
        for side in ("sumi", "bf"):
            x, y = outline(duel, masks, side, hit["t"])
            gap = np.min(np.hypot(x-hit["x"], y-hit["y"]))
            assert gap <= 15, (side, hit["t"], gap)
            distances.append(gap)

    # On misses, compare silhouettes in horizontal strips above the knees.
    for beat in (3, 5, 7, 7.125, 7.5):
        edges = np.full((2, 256), 2000.)
        for i, side in enumerate(("sumi", "bf")):
            x, y = outline(duel, masks, side, beat)
            np.minimum.at(edges[i], (y / 4).astype(int), x if i else -x)
        assert np.min(edges[:, :173].sum(axis=0)) > 0, beat
    return round(float(max(distances)), 2)


def check_victory(props, masks, beat):
    win = read("data/kage-victory.json")
    assert win["cardBeat"] == 8 and win["beats"] == 12
    assert props["duelVictory"]["zIndex"] > props["duelBar0"]["zIndex"]
    with Image.open(MOD / "images" / (props["duelVictory"]["assetPath"]+".png")) as card:
        assert abs(card.width/card.height-16/9)<.01
    for side in ("sumi","bf"):
        keys = win[side]
        assert keys[0]["t"]==0 and keys[-1]["t"]==win["cardBeat"]
        assert min(np.diff([k["t"] for k in keys]))>0
        assert all(0<=k["frame"]<24 and k["height"]>=0 for k in keys)
        for hit in win["hits"][:2]:
            x,y = outline(win,masks,side,hit["t"])
            assert np.min(np.hypot(x-hit["x"],y-hit["y"]))<=15
    assert win["sumi"][-1]["frame"]==4 and win["bf"][-1]["frame"]==4
    cue = decode(MOD / "sounds/kage-victory.ogg",2).reshape(-1,2)
    assert len(cue)==round(win["beats"]*beat*RATE)
    assert .3 < abs(cue).max() < .9
    errors = onset_errors(cue.mean(axis=1),[h["t"]*beat*1000 for h in win["hits"]])
    assert errors["max"]<12
    return {"duration_s":round(beat*win["beats"],3),"card_at_s":round(beat*win["cardBeat"],3),
            "impact_error_ms":errors}


def check_foley():
    timeline = read("data/kage-drops.json")
    rounds = read("data/kage-fight.json")["rounds"]
    music = decode(OGG,2).reshape(-1,2)
    beat = 60/timeline["bpm"]
    regular, finishes, levels, errors = [], [], [], []
    def relative_db(foley, song):
        return float(10*np.log10(np.mean(foley**2)/np.mean(song**2)))

    for i,(drop,r) in enumerate(zip(timeline["drops"],rounds),1):
        fx = decode(MOD / f"sounds/kage-bout-{i}.ogg",2).reshape(-1,2)
        assert len(fx)==round((r["end"]+2/3)*beat*RATE)
        assert np.isfinite(fx).all() and abs(fx).max()<.6
        start = round(drop["start"]*RATE/1000)
        song = music[start:start+len(fx)]
        levels.append(relative_db(fx,song))
        times = [hit["t"]*beat for hit in r["hits"][1:]]
        errors.append(onset_errors(fx.mean(axis=1),np.array(times)*1000)["max"])
        for j,t in enumerate(times):
            # First 100 ms of the same stereo passage in both recordings.
            sample = round(t*RATE)
            window = slice(sample,sample+RATE//10)
            db = relative_db(fx[window],song[window])
            if j==len(times)-1:
                finishes.append(db)
            else:
                regular.append(db)
    assert len(regular)==194 and len(finishes)==5
    assert max(errors)<12 and max(levels)<-18
    assert -21<min(regular) and max(regular)<-12
    assert -13<min(finishes) and max(finishes)<-9
    return {"impacts":len(regular)+len(finishes),"max_onset_error_ms":max(errors),
            "effects_vs_music_db":[round(db,2) for db in levels],
            "median_hit_vs_music_db":round(float(np.median(regular)),2),
            "finish_vs_music_db":[round(db,2) for db in finishes]}


def check_intro(props):
    masks = {}
    duel = read("data/kage-duel.json")
    track = decode(MOD / "sounds/kage-duel.ogg", 2).reshape(-1, 2)
    beat, fight = duel["beatSeconds"], duel["fightBeats"]
    assert abs(beat - 60 / read("data/kage-drops.json")["bpm"]) < 1e-8
    assert fight == 18 and duel["countdownBeats"] == 5
    assert len(track) == round((fight + 5) * beat * RATE)
    assert np.abs(track[[0, -1]]).max() < .02
    assert all(np.mean(chunk**2)**.5 > .12 for chunk in np.array_split(track[round(fight*beat*RATE):], 5))
    impacts = [hit["t"] for hit in duel["hits"]]
    assert impacts == [2, 2.5, 4, 6, 8, 9.5, 15, 16]
    cues = impacts + list(range(fight, fight+5))
    errors = onset_errors(track.mean(axis=1), [b * beat * 1000 for b in cues])
    assert errors["max"] < 10
    for i in range(8):
        assert props[f"duelActor{i}"]["assetPath"] == props[f"duelTrail{i}"]["assetPath"]
    assert len([n for n in props if n.startswith("duelLine")]) == 12
    assert np.isfinite(track).all() and .5 < np.max(np.abs(track)) < 1
    for role in ("sumi", "bf"):
        keys = duel[role]
        assert keys[0]["t"] == 0 and keys[-1]["t"] < fight
        assert set(k["frame"] for k in keys) == set(range(24))
        exchanges = [k["t"] for k in keys if 1.5 <= k["t"] <= 8]
        assert max(np.diff(exchanges))*beat < .12
        assert min(np.diff([k["t"] for k in keys])) > 0
        assert all(k["height"] >= 0 and 0 < k["x"] < 1400 for k in keys)
    for shot in duel["shots"]:
        assert 0 <= shot["t"] + shot["duration"] <= fight
    for name, p in props.items():
        if not name.startswith("duel"):
            continue
        assert p["alpha"] == 0 and p["zIndex"] > 101
        path = MOD / "images" / p["assetPath"]
        if name.startswith("duelCard"):
            with Image.open(path.with_suffix(".png")) as card:
                assert abs(card.width/card.height - 16/9) < .01
        if not name.startswith("duelActor"):
            continue
        atlas = ET.parse(path.with_suffix(".xml")).getroot()
        assert atlas.get("imagePath") == path.name + ".png" and len(atlas) == 6
        with Image.open(path.with_suffix(".png")) as sheet:
            assert sheet.mode == "RGBA" and sheet.size == (1536, 1024)
            ink = np.asarray(sheet.getchannel("A")) >= 128
        for i, frame in enumerate(atlas):
            assert frame.get("name") == f"pose{i:04d}"
            x, y, w, h, dy = [int(frame.get(k)) for k in ("x", "y", "width", "height", "frameY")]
            cell = ink[y:y+h, x:x+w]
            assert cell.shape == (h, w) and .15 < cell.mean() < .75
            assert not (cell[0].any() or cell[-1].any() or cell[:, 0].any() or cell[:, -1].any())
            assert np.where(cell)[0].max() + 1 - dy == 540
            yy, xx = np.where(cell[::2, ::2])
            slot = int(name[-1])*6 + i
            masks[slot] = (2*xx - int(frame.get("frameX")) - 300, 2*yy - dy - 540)
    max_gap = check_contacts(duel, masks)
    return check_fights(props), check_victory(props,masks,beat), {"poses": len(masks), "max_distance_to_impact_px": max_gap, "keyframes": len(duel["sumi"]) + len(duel["bf"]),
            "fight_s": round(fight*beat, 6), "countdown_s": round(5*beat, 6),
            "impact_and_countdown_onset_error_ms": errors}


def assets():
    level = read("data/levels/kage.json")
    assert level["visible"] and level["songs"] == ["kage"]
    assert (MOD / "images" / (level["titleAsset"] + ".png")).is_file()
    stage = read("data/stages/last-stop.json")
    assert set(stage["characters"]) == {"bf", "gf", "dad"}
    props = {p["name"]: p for p in stage["props"]}
    check_cast(props)
    check_flight(props)
    combat, victory, intro = check_intro(props)
    assert len(props) == len(stage["props"])
    assert props["outfit0"]["assetPath"] == "characters/sumi-fox"
    assert len([n for n in props if n.startswith("weather")]) == 42
    for i in range(1, 6):
        for field in ("position", "scale", "scroll"):
            assert props[f"scene{i}"][field] == props["station"][field]
    for prop in stage["props"]:
        if prop["name"].startswith("outfit"):
            assert prop["zIndex"] == 201 and prop["alpha"] == 0
        elif not prop["name"].startswith(("player", "dancer", "reply", "release", "mask", "body", "duel", "clash", "step")):
            assert prop["zIndex"] < 100
        if not prop["assetPath"].startswith("#"):
            assert (MOD / "images" / (prop["assetPath"] + ".png")).is_file()
    assert (MOD / "scripts/stages/last-stop.hxc").is_file()
    character = read("data/characters/sumi-fox.json")
    path = MOD / "images" / character["assetPath"]
    atlas = ET.parse(path.with_suffix(".xml")).getroot()
    image = Image.open(path.with_suffix(".png"))
    assert image.mode == "RGBA" and image.getchannel("A").getextrema()[0] == 0
    assert atlas.get("imagePath") == path.name + ".png"
    for i, theme in enumerate(["neon", "tide", "grove", "frost", "ember"], 1):
        skin = MOD / "images" / props[f"outfit{i}"]["assetPath"]
        bg = MOD / "images" / props[f"scene{i}"]["assetPath"]
        assert skin.stem == f"sumi-{theme}" and bg.stem == f"kage-{theme}"
        assert Image.open(bg.with_suffix(".png")).size == (1536, 1024)
        costume = ET.parse(skin.with_suffix(".xml")).getroot()
        assert costume.get("imagePath") == skin.name + ".png"
        assert [f.attrib for f in costume] == [f.attrib for f in atlas]
        sprite = Image.open(skin.with_suffix(".png"))
        assert sprite.mode == "RGBA" and sprite.size == image.size
        # All six drawings must be isolated inside their rectangles.
        alpha = np.asarray(sprite.getchannel("A"))
        for frame in costume:
            x, y, w, h = [int(frame.get(k)) for k in ("x", "y", "width", "height")]
            cell = alpha[y:y+h, x:x+w]
            assert (cell > 128).sum() > 35000
            assert max(cell[[0, -1], :].max(), cell[:, [0, -1]].max()) < 128
    for frame in atlas:
        for axis, pos in (("Width", "x"), ("Height", "y")):
            size = int(frame.get(axis.lower()))
            offset = -int(frame.get("frame" + pos.upper()))
            assert 0 <= offset <= int(frame.get("frame" + axis)) - size
            assert 0 <= int(frame.get(pos)) <= getattr(image, axis.lower()) - size
    for animation in character["animations"]:
        assert any(f.get("name").startswith(animation["prefix"]) for f in atlas)
    assert Image.open(MOD / "images/icons/icon-sumi-fox.png").size == (300, 150)
    assert Image.open(MOD / "images/freeplay/icons/sumi-foxpixel.png").size == (32, 32)
    return intro, combat, victory


def check_repeats(notes, bpm):
    bars = [[] for _ in range(70)]
    for note in notes:
        bar, step = divmod(round(note["t"] * bpm / 15000) - 4, 16)
        if bar >= 0:
            bars[bar].append((step, note["d"], note.get("l", 0)))
    for group in [(*range(4, 8), *range(44, 51)),
                  (*range(8, 16), *range(20, 28), *range(36, 44)),
                  range(28, 32), range(32, 35), range(52, 60), range(61, 68)]:
        for bar in group:
            assert bars[bar] == bars[group[0]], f"Pattern drift at bar {bar}"
    assert bars[68] == [hit for hit in bars[61] if hit[0] < 14]


def check_drops(counts, bpm):
    timeline = read("data/kage-drops.json")
    drops = timeline["drops"]
    assert timeline["bpm"] == bpm and len(drops) == 5
    assert sum(len(d["cuts"]) for d in drops) == 112
    period = 60000 / bpm
    for current, following in zip(drops, drops[1:]):
        assert current["end"] + 1.16 * period < following["start"] - 2 * period
    inside = set()
    for i, (start, drop) in enumerate(zip((8, 20, 36, 52, 61), drops)):
        def ms(bar, step=0):
            return round((4 + bar * 16 + step) * 15000 / bpm, 3)
        assert (drop["start"], drop["end"]) == (ms(start), ms(start + 8))
        assert drop["primary"] == i + 1 and drop["answer"] == (i + 1) % 5 + 1
        assert drop["cuts"][0] == drop["start"] and set(drop["cuts"]) <= set(drop["hits"])
        assert min(np.diff(drop["cuts"])) >= 60000 / bpm - .001
        times = {t for t in counts if drop["start"] <= t < drop["end"]}
        assert sorted(t for t in times if counts[t] == 2) == drop["hits"]
        for bar in range(start, start + 8):
            steps = (0, 4, 8, 10, 11, 12, 14) if i < 3 else (
                (0, 4, 6, 8, 10, 12, 14) if i == 3 else (0, 4, 8, 11, 14))
            assert {t for t in times if ms(bar) <= t < ms(bar + 1)} == {
                ms(bar, s) for s in steps if not (bar == 68 and s == 14)}
        inside.update(times)
    return inside


def check_camera(events):
    assert [e["t"] for e in events] == sorted(e["t"] for e in events)
    assert len(set((e["t"], e["e"]) for e in events)) == len(events)
    shots = [e for e in events if e["e"] == "FocusCamera"]
    zooms = [e for e in events if e["e"] == "ZoomCamera"]
    assert len(shots) == len(zooms)
    timeline = read("data/kage-drops.json")
    step_ms = 15000 / timeline["bpm"]
    for drop in timeline["drops"]:
        i = next(i for i, shot in enumerate(shots) if shot["t"] == drop["start"])
        charge, release = shots[i-1], shots[i]
        assert abs(charge["t"] + 8 * step_ms - drop["start"]) < .002
        assert charge["v"]["char"] == -1 and charge["v"]["duration"] == 7
        assert abs(charge["v"]["x"] - 305) <= 25 and abs(charge["v"]["y"] - 470) <= 10
        assert 1.2 <= zooms[i-1]["v"]["zoom"] <= 1.26
        assert release["v"]["x"] == 700 and release["v"]["duration"] == 2
        assert release["v"]["ease"] == "quadOut" and zooms[i]["v"]["zoom"] == .775
    prior = 0
    for shot, lens in zip(shots, zooms):
        a, b = shot["v"], lens["v"]
        assert shot["t"] == lens["t"] and a["duration"] == b["duration"]
        assert shot["t"] >= prior - .002
        prior = shot["t"] + a["duration"] * step_ms
        assert a["ease"] == b["ease"] and a["ease"] in {"INSTANT","quadIn","quadOut","expoOut","sineInOut"}
        # Account for the plate's .86/.95 parallax and the 7px kick offset.
        for coordinate, half, scroll, start, span in [(a["x"],640,.86,-245,1536), (a["y"],360,.95,-201,1024)]:
            center = coordinate - (coordinate - half) * (1-scroll)
            assert start + 8 < center - half / b["zoom"]
            assert center + half / b["zoom"] < start + 1.23 * span - 8
    return dict(Counter(e["e"] for e in events))


def validate(source, game):
    intro, combat, victory = assets()
    audio, mix = audio_checks(source)
    report = {"audio": audio, "opening": intro, "combat": combat,
              "foley":check_foley(), "victory":victory, "difficulties": {}}
    previous = set()
    opponent = None
    camera = None
    for suffix, levels in [("", LEVELS[:3]), ("-erect", LEVELS[3:])]:
        chart = read(SONG / f"kage-chart{suffix}.json")
        assert hashlib.sha256(json.dumps(chart["notes"], sort_keys=True).encode()).hexdigest() == NOTES_V14[suffix]
        if camera is None:
            camera = chart["events"]
            report["camera"] = check_camera(camera)
        assert camera == chart["events"]
        meta = read(SONG / f"kage-metadata{suffix}.json")
        play = meta["playData"]
        cast = play["characters"]
        assert cast["player"] == "bf" and cast["girlfriend"] == "gf"
        assert play["stage"] == "last-stop" and cast["opponent"] == "sumi-fox"
        assert not cast["playerVocals"] and not cast["opponentVocals"]
        assert play["songVariations"] == ([] if suffix else ["erect"])
        assert not suffix or cast["instrumental"] == ""
        assert set(chart["notes"]) == set(chart["scrollSpeed"]) == set(play["difficulties"]) == set(levels)
        bpm = meta["timeChanges"][0]["bpm"]
        assert abs(bpm - audio["measured_bpm"]) < .002 and meta["offsets"]["instrumental"] == 0
        for level in levels:
            notes = chart["notes"][level]
            row = [n for n in notes if n["d"] < 4]
            assert hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest() == PLAYER_V12[level]
            cpu = [n for n in notes if n["d"] >= 4]
            if opponent is None:
                opponent = cpu
            assert cpu == opponent and len(cpu) == 512
            assert min(np.diff([n["t"] for n in cpu])) > 100
            check_repeats(notes, bpm)
            assert notes == sorted(notes, key=lambda n: (n["t"], n["d"]))
            last = [-1000] * 8
            for n in notes:
                t, lane, length = n["t"], n["d"], n.get("l", 0)
                assert 0 <= lane < 8 and t >= 0 and length >= 0 and t + length < audio["duration_ms"]
                assert t - last[lane] >= 200, (level, n)
                last[lane] = t + length
                assert abs(t - round(t * bpm / 15000) * 15000 / bpm) < .001
            player = {(n["t"], n["d"], n.get("l", 0)) for n in notes if n["d"] < 4}
            assert previous < player, level
            previous = player
            counts = Counter(t for t, d, length in player)
            assert max(counts.values()) <= (1 if level in LEVELS[:2] else 2)
            assert min(np.diff(sorted(counts))) >= (200 if level in LEVELS[:2] else 100)
            report["difficulties"][level] = {
                "player": len(player), "opponent": len(notes) - len(player),
                "doubles": len(player) - len(counts), "holds": sum(l > 0 for t, d, l in player),
                "speed": chart["scrollSpeed"][level]
            }
    report["distinct_player_times"] = len(counts)
    report["player_rows_match_v1.2"] = True
    # The pickup at sample zero has no preceding audio for the flux window.
    assert opponent[0]["t"] == 0
    report["opponent_after_pickup_absolute_onset_error_ms"] = onset_errors(mix, [n["t"] for n in opponent[1:]])
    drop_times = check_drops(counts, bpm)
    report["drop_player_times"] = len(drop_times)
    report["drop_absolute_onset_error_ms"] = onset_errors(mix, drop_times)
    report["player_absolute_onset_error_ms"] = onset_errors(mix, set(counts))
    with zipfile.ZipFile(DIST / "kage-mod.zip") as archive:
        for path in MOD.rglob("*"):
            if path.is_file():
                assert archive.read(path.relative_to(MOD.parent).as_posix()) == path.read_bytes()
                if game:
                    assert (game / "mods" / path.relative_to(MOD.parent)).read_bytes() == path.read_bytes()
    with zipfile.ZipFile(DIST / "kage.fnfc") as archive:
        assert json.loads(archive.read("manifest.json"))["songId"] == "kage"
        for path in [OGG, *SONG.glob("*.json")]:
            assert archive.read(path.name) == path.read_bytes()
    result = json.dumps(report, indent=2)
    (ROOT / "analysis/kage-validation.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--game", type=Path, help="Also compare every installed Kage file.")
    args = parser.parse_args()
    validate(args.source, args.game)
