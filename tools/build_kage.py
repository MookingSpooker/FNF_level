"""Build the native Kage mod and both distribution formats from the supplied mix."""
import argparse
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image

from kage_art import menu, scenery, MOD
from kage_duel import opening
from kage_foley import render_bouts, render_victory
from kage_victory import victory
from kage_fight import fighting
from kage_chart import score, events, drop_cues, BPM, DIFFICULTIES, THEMES

ROOT = MOD.parents[1]
SOURCE = Path.home() / "Downloads/kage - gunbaou - APLMate.com.mp3"
OGG = MOD / "songs/kage/Inst.ogg"
SONG = MOD / "data/songs/kage"
DIST = ROOT / "dist/fighting"


def write(path, data, compact=False):
    target = MOD / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=None if compact else 2) + "\n", encoding="utf-8")


def character():
    # Rectangles enclose the complete ink silhouette, including the scarf.
    # Foot anchors keep the six different illustrations on the same baseline.
    frames = {
        "idle":  (16, 0, 430, 510, 261),
        "left":  (510, 0, 464, 510, 779),
        "down":  (1045, 70, 464, 440, 1275),
        "up":    (10, 512, 464, 510, 281),
        "right": (488, 531, 548, 486, 757),
        "peace": (1052, 512, 436, 511, 1285)
    }
    atlas = ET.Element("TextureAtlas", imagePath="sumi-fox.png")
    for action, (x, y, w, h, foot) in frames.items():
        bounce = [0, 3, 7, 9, 6, 3, 1, 0] if action in ("idle", "peace") else [0, 5, 8, 4, 1, 0]
        for i, lift in enumerate(bounce):
            ET.SubElement(atlas, "SubTexture", name=f"{action}{i:04d}", x=str(x), y=str(y),
                          width=str(w), height=str(h), frameX=str(foot - x - 300),
                          frameY=str(h - 534 - lift), frameWidth="600", frameHeight="548")
    ET.indent(atlas)
    for theme in ["fox", *THEMES]:
        atlas.set("imagePath", f"sumi-{theme}.png")
        ET.ElementTree(atlas).write(MOD / f"images/characters/sumi-{theme}.xml",
                                    encoding="utf-8", xml_declaration=True)
    poses = {"idle": "idle", "danceLeft": "idle", "danceRight": "peace", "cheer": "peace",
             **{"sing" + d.upper(): d for d in ("left", "down", "up", "right")}}
    write("data/characters/sumi-fox.json", {
        "version": "1.0.0", "name": "Sumi", "renderType": "sparrow",
        "assetPath": "characters/sumi-fox", "scale": 1, "singTime": 3,
        "danceEvery": 1, "startingAnimation": "idle", "isPixel": False,
        "healthIcon": {"id": "sumi-fox"}, "offsets": [0, 0], "cameraOffsets": [0, -30],
        "animations": [{"name": name, "prefix": prefix, "frameRate": 24, "looped": False}
                       for name, prefix in poses.items()]
    })


def cast_atlases():
    """Keep the original sheets intact. Frame offsets pin feet and seat across cuts."""
    # BF order: idle, left, down, up, right, miss. In the neon left pose
    # the microphone extends into the first 512px tile, so split at x=484.
    soles = {
        "station": [490, 491, 491, 1009, 1009, 1010],
        "neon":    [488, 487, 488, 1010, 1008, 1011],
        "tide":    [491, 490, 491, 1009, 1009, 1010],
        "grove":   [491, 491, 491, 1009, 1008, 1010],
        "frost":   [490, 489, 490, 1008, 1008, 1008],
        "ember":   [487, 487, 487, 1007, 1009, 1009],
    }
    for theme in ["station", *THEMES]:
        for role in ("bf", "gf"):
            path = MOD / "images/characters" / f"kage-{role}-{theme}"
            atlas = ET.Element("TextureAtlas", imagePath=path.name + ".png")
            for i in range(6):
                row, col = divmod(i, 3)
                y = row * 512
                if role == "bf":
                    x, w = [(44, 440), (484, 520), (1040, 450)][col]
                    feet = [261, 741, 1270, 239, 773, 1276]
                    if theme == "neon":
                        feet = [261, 717, 1265, 232, 765, 1275]
                    anchor_x = feet[i]
                    inset_y = 528 - (soles[theme][i] - y)
                else:
                    # GF order: left, center, right, smile, cheer, cry.
                    x, w = col * 512, 512
                    anchor_x = [250, 757, 1281, 249, 754, 1277][i]
                    inset_y = 384 - 361  # palms rest on the top of the cabinet
                ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(x), y=str(y),
                              width=str(w), height="512", frameX=str(anchor_x - x - 300),
                              frameY=str(-inset_y), frameWidth="600", frameHeight="560")
            ET.indent(atlas)
            ET.ElementTree(atlas).write(path.with_suffix(".xml"), encoding="utf-8", xml_declaration=True)


def motion_atlases():
    # Use the shoe line to align each recovery drawing with its attack pose.
    # The ink bounds vary slightly between jackets, scarves and high tops.
    for theme in ["station", *THEMES]:
        for role in ("bf", "sumi"):
            path = MOD / "images/characters" / f"follow-{role}-{theme}"
            atlas = ET.Element("TextureAtlas", imagePath=path.name + ".png")
            with Image.open(path.with_suffix(".png")) as image:
                alpha = image.getchannel("A")
                for i in range(6):
                    row, col = divmod(i, 3)
                    x, y = col * 512, row * 512
                    # Measure only. No sprite pixels are resampled or rewritten.
                    shoes = alpha.crop((x, y + 453, x + 512, y + 512))
                    left, _, right, sole = shoes.point(lambda a: 255 if a >= 96 else 0).getbbox()
                    center = (left + right) // 2
                    if role == "bf" and i == 4:
                        center += 13
                    baseline = 528 if role == "bf" else 534
                    ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(x), y=str(y),
                                  width="512", height="512", frameX=str(center - 300),
                                  frameY=str(453 + sole - baseline), frameWidth="600", frameHeight="560")
            ET.indent(atlas)
            ET.ElementTree(atlas).write(path.with_suffix(".xml"), encoding="utf-8", xml_declaration=True)
    atlas = ET.Element("TextureAtlas", imagePath="weather.png")
    for i in range(6):
        ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(i * 64), y="0", width="64", height="64")
    ET.indent(atlas)
    ET.ElementTree(atlas).write(MOD / "images/stages/last-stop-fx/weather.xml", encoding="utf-8", xml_declaration=True)


def flight_atlases():
    # Absolute source rectangles followed by the neck pivot in sheet pixels.
    # Leave room for the raised glove and pointing hand across the grid lines.
    frames = [
        (0, 0, 480, 480, 276, 362),        # mask
        (500, 0, 500, 493, 753, 106),      # open palm
        (1000, 0, 536, 520, 1274, 110),   # left
        (0, 520, 480, 504, 247, 646),     # down
        (480, 493, 500, 531, 772, 640),   # up
        (980, 520, 556, 504, 1253, 650),  # right
    ]
    for theme in ["station", *THEMES]:
        path = MOD / "images/characters" / f"float-{theme}"
        atlas = ET.Element("TextureAtlas", imagePath=path.name + ".png")
        for i, (x, y, w, h, neck_x, neck_y) in enumerate(frames):
            ET.SubElement(atlas, "SubTexture", name=f"pose{i:04d}", x=str(x), y=str(y),
                          width=str(w), height=str(h), frameX=str(neck_x - x - 512),
                          frameY=str(neck_y - y - 512), frameWidth="1024", frameHeight="1024")
        ET.indent(atlas)
        ET.ElementTree(atlas).write(path.with_suffix(".xml"), encoding="utf-8", xml_declaration=True)


def stage():
    props = []

    def prop(name, asset, x, y, z, scale=(1, 1), alpha=1, scroll=(1, 1), frames=None):
        props.append({"name": name, "assetPath": asset, "position": [x, y],
                      "scale": scale, "scroll": scroll, "zIndex": z, "alpha": alpha})
        if frames:
            props[-1].update(animType="sparrow", danceEvery=0, startingAnimation="idle",
                             animations=[{"name": "idle", "prefix": frames, "frameRate": 24}])

    fx = "stages/last-stop-fx/"
    opening(prop, write)
    fighting(prop, write)
    victory(prop, write)
    distance = (.86, .95)
    prop("station", "stages/last-stop", -245, -201, 0, (1.23, 1.23), scroll=distance)
    for i, theme in enumerate(THEMES, 1):
        prop(f"scene{i}", f"stages/kage-{theme}", -245, -201, 0, (1.23, 1.23), 0, distance)
    write("data/kage-drops.json", {"bpm": BPM, "drops": drop_cues()})
    prop("dusk", "#16122E", -245, -201, 1, (1890, 1260), .09)
    prop("moon", fx + "eclipse", 517, 91, 2, alpha=0, scroll=distance)
    prop("train", fx + "train", -800, 477, 3, scroll=distance)
    prop("brush", fx + "brush", 0, -40, 8, alpha=0, scroll=distance)
    prop("edge", fx + "edge", 0, -40, 9, alpha=0, scroll=distance)
    for i, center in enumerate((305, 1095)):
        prop(f"beam{i}", fx + "beam", center - 128, -120, 6, alpha=0, scroll=(.94, .97))
        prop(f"pool{i}", fx + "pool", center - 270, 821, 10, alpha=0)
        prop(f"ripple{i}", fx + "ripple", center - 300, 815, 11, alpha=0)
    for i in range(42):
        depth = .77 + (i % 3) * .19
        scale = .26 + .12 * (i % 3)
        prop(f"weather{i}", fx + "weather", -400, -100, 7 if i % 3 != 2 else 97,
             (scale, scale), 0, (depth, depth), "pose")
    prop("leftShadow", fx + "shadow", 95, 834, 4)
    prop("centerShadow", fx + "shadow", 493, 768, 4)
    prop("rightShadow", fx + "shadow", 916, 841, 4, (.85, .85))
    prop("cabinet", fx + "cabinet", 408, 498, 98)
    prop("leds", fx + "leds", 408, 498, 99)
    prop("halo", fx + "halo", -55, 256, 91, alpha=0)
    prop("orbit", fx + "seal", 5, 316, 92, alpha=0)
    prop("seal", fx + "seal", 5, 563, 12, alpha=0)
    for z, name in enumerate(("shockwave", "rays", "echo"), 94):
        prop(name, fx + ("rays" if name == "rays" else "shockwave"), -79, 128, z, alpha=0)
    for i in range(12):
        prop(f"spark{i}", fx + "spark", 0, 0, 93, alpha=0)
    for i, theme in enumerate(["station", *THEMES]):
        base = "fox" if i == 0 else theme
        prop(f"outfit{i}", f"characters/sumi-{base}", 5, 342, 201, alpha=0, frames="idle")
        for name, scale, z in [("mask", .63, 203), ("body", .76, 204)]:
            prop(f"{name}{i}", f"characters/float-{theme}", -207, 56, z,
                 (scale, scale), alpha=0, frames="pose")
        for name, role, x, y, z, scale, baseline in [
            ("player", "bf", 1095, 878, 301, .9, 528),
            ("reply", "follow-sumi", 305, 870, 202, 1, 534),
            ("release", "follow-bf", 1095, 878, 302, .9, 528),
            ("dancer", "gf", 700, 514, 101, .8, 384),
        ]:
            asset = role if role.startswith("follow-") else "kage-" + role
            prop(f"{name}{i}", f"characters/{asset}-{theme}",
                 x - 300 * scale, round(y - baseline * scale, 2), z, (scale, scale), 0, frames="pose")
    for i in range(18):
        size = .32 + .115 * (i % 5)
        prop(f"maple{i}", fx + "maple", -400, -200, 5, (size, size))
    write("data/stages/last-stop.json", {
        "version": "1.0.1", "name": "Last Stop", "cameraZoom": .8, "props": props,
        "characters": {
            "bf": {"zIndex": 300, "position": [1095, 878], "cameraOffsets": [-210, -70]},
            "dad": {"zIndex": 200, "position": [305, 880], "cameraOffsets": [210, -40]},
            "gf": {"zIndex": 100, "position": [700, 798], "cameraOffsets": [0, 0], "scale": .85}
        }
    })


def level():
    write("_polymod_meta.json", {
        "id": "kage-sumi", "title": "KAGE: VS SUMI", "api_version": "0.8.4", "mod_version": "2.2.0",
        "description": "Fighting Version. Fight Sumi across five worlds and build your combo aura in Kage by gunbaou.",
        "contributors": [{"name": "gunbaou", "role": "Music"},
                         {"name": "Leane + Codex", "role": "Level design, chart, artwork and integration"}],
        "license": "See CREDITS.md"
    })
    write("data/levels/kage.json", {
        "version": "1.0.0", "name": "KAGE: VS SUMI", "titleAsset": "storymenu/titles/kage",
        "background": "#CB392C", "songs": ["kage"], "visible": True, "capsule": {"name": "SUMI"},
        "props": [
            {"assetPath": "characters/sumi-fox", "scale": .65, "offsets": [65, 35],
             "animations": [{"name": "idle", "prefix": "idle", "frameRate": 18, "looped": True}]},
            {"assetPath": "storymenu/props/bf", "scale": 1, "offsets": [150, 80],
             "animations": [{"name": "idle", "prefix": "idle0", "frameRate": 24},
                            {"name": "confirm", "prefix": "confirm0", "frameRate": 24}]}
        ]
    })


def chart():
    all_notes = score()
    credits = "Kage 1.3"
    for suffix, levels, speeds, ratings in [
        ("", DIFFICULTIES[:3], [1.5, 2, 2.45], [3, 6, 9]),
        ("-erect", DIFFICULTIES[3:], [2.75, 3.05], [12, 15])
    ]:
        cast = {"player": "bf", "girlfriend": "gf", "opponent": "sumi-fox",
                "playerVocals": [], "opponentVocals": [], "altInstrumentals": []}
        if suffix:
            cast["instrumental"] = ""
        write(SONG / f"kage-metadata{suffix}.json", {
            "version": "2.2.4", "songName": "Kage", "artist": "gunbaou", "charter": "Leane + Codex",
            "timeFormat": "ms", "offsets": {"instrumental": 0}, "generatedBy": credits,
            "timeChanges": [{"t": 0, "b": 0, "bpm": BPM, "n": 4, "d": 4, "bt": [4, 4, 4, 4]}],
            "playData": {"songVariations": [] if suffix else ["erect"], "difficulties": levels,
                         "characters": cast, "stage": "last-stop", "noteStyle": "funkin",
                         "ratings": dict(zip(levels, ratings)), "album": "volume1",
                         "previewStart": .0605, "previewEnd": .2313}
        })
        write(SONG / f"kage-chart{suffix}.json", {
            "version": "2.0.0", "scrollSpeed": dict(zip(levels, speeds)), "events": events(),
            "notes": {d: all_notes[d] for d in levels}, "generatedBy": credits
        }, compact=True)


def package():
    DIST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DIST / "kage-mod.zip", "w", zipfile.ZIP_DEFLATED) as out:
        for path in sorted(MOD.rglob("*")):
            if path.is_file():
                out.write(path, path.relative_to(MOD.parent))
    with zipfile.ZipFile(DIST / "kage.fnfc", "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("manifest.json", json.dumps({"version": "1.0.0", "songId": "kage"}))
        for path in sorted(SONG.glob("*.json")):
            out.write(path, path.name)
        out.write(OGG, OGG.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--encode", action="store_true", help="Refresh the bundled Ogg from source.")
    args = parser.parse_args()
    if args.encode or not OGG.is_file():
        OGG.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(args.source), "-map", "0:a:0",
                        "-c:a", "libvorbis", "-q:a", "8", "-map_metadata", "-1",
                        "-metadata", "artist=gunbaou", "-metadata", "title=kage", str(OGG)], check=True)
    menu()
    scenery()
    character()
    cast_atlases()
    motion_atlases()
    flight_atlases()
    stage()
    render_bouts(json.loads((MOD / "data/kage-fight.json").read_text())["rounds"])
    render_victory()
    level()
    chart()
    package()
    print("Built mods/kage and the archive and chart in dist/fighting.")
