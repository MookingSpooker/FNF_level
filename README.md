# Friday Night Funkin’ levels

On **Fighting_Version**, open **[Launch KAGE.cmd](Launch%20KAGE.cmd)** and select **Freeplay → Kage**. The first launch prepares a separate FNF 0.8.4 game folder at `dist\Fighting_Version` from the supplied game in Downloads. The original installation and the ENERGIZE launcher stay separate. Both copies use the same FNF profile and song ID, so controls, settings and scores can carry over.

| Launcher | Freeplay | Story Mode |
| --- | --- | --- |
| [Launch KAGE.cmd](Launch%20KAGE.cmd) | Kage | KAGE: VS SUMI |
| [Launch ENERGIZE.cmd](Launch%20ENERGIZE.cmd) | Energize | ENERGIZE: VS VOLT |

## KAGE vs Sumi · Fighting Version 2.2

At each of the five drops, Boyfriend rushes Sumi while he’s still levitating. The first punch lands half a beat later. Follow the usual arrows as they trade punches, kicks and aerial counters. Both fighters and Girlfriend change outfits with each scene. Watch the fighters step into low punches and pivot on one foot for side kicks. Downscroll framing gives their footwork more room above the arrows.

On the last accent, the camera closes in on their fists for a split second. A shockwave expands from the hit as the camera pulls wide and the fighters fly back to opposite ends of the station. They change back to the opening’s streetwear in midair, land, then return to their microphones. The charts, scene timing and recording are unchanged.

Punches have a short glove crack. Kicks add a lower thud and the swish of a shoe. The last double punch in each drop gets a wider boom that follows the shockwave. The five effects tracks play alongside the original song.

**After the last note**, Boyfriend gets one more exchange with Sumi before Results. His winning counter leads to a short victory tune and an illustrated finish. The scene lasts 5.26 seconds. Use the same skip button as the opening to go straight to Results.

**Build a combo.** Each Good or Sick hit adds one, including each note in a chord. Bad or worse, misses, penalized ghost presses and combo-breaking dropped holds clear the streak. The badge between the arrow lanes lights up at 1, 10, 25, 50 and 100. Boyfriend’s aura grows continuously as the count climbs. The badge and aura are visual effects. FNF still handles input, health and scoring.

### Opening

Kage’s drums and instrumental riff start with the fight at Last Stop. Sumi throws a double jab. Boyfriend slips the hook, counters, ducks low and springs into an uppercut. His taunt sets off Sumi’s red shockwave. The fight lasts **7.9 seconds**. The backing continues through the countdown to the first two kicks of the original song.

**Press Z once to skip to the musical countdown** with the current keyboard bindings. If you’ve changed controls, use the button shown at the bottom right. A retry goes straight to the countdown. Leave the level and select it again to replay the scene. The chart editor bypasses the opening.

Face Sumi, a fox-masked MC, at Last Stop. Look for Boyfriend’s cap emblem and Girlfriend’s tiny fox mask. The speaker rings change color with each outfit and pulse on the beat.

Each drop opens in its own setting. A 160 ms ink stroke crosses the center on each scene change. Cuts alternate between two settings, starting roughly every two beats and accelerating to at most one per beat. Between drops, the trio returns to the sunset station in matching streetwear.

Two beats before each of the five drops, the camera closes in on Sumi as he rises and draws light toward him. On the downbeat, his aura bursts outward in the new world’s colors. The camera pulls back in 219 ms. The shockwave fades within one beat, leaving a ring that follows Sumi until he lands. His light follows him across the stage while he fights.

**For reduced motion**, turn off Flashing Lights in FNF. Each drop keeps its first setting and uses dimmer auras. This disables the wipe, shake, aura burst, light pulses, contact flashes, afterimages, rising sparks and extra camera moves. Both fighters still move on the beat. Disabling camera zoom also suppresses the custom camera moves.

**Start on Normal** for the main rhythm on single keys. Hard adds short rolls and two-key accents. Erect and Nightmare build on Hard with more chords.

| Difficulty | Player notes | Doubles | Scroll speed |
| --- | ---: | ---: | ---: |
| Easy | 275 | 0 | 1.5 |
| Normal | 376 | 0 | 2 |
| Hard | 496 | 42 | 2.45 |
| Erect | 590 | 136 | 2.75 |
| Nightmare | 687 | 233 | 3.05 |

The full 123.275-second recording of **kage by gunbaou** plays once through `Inst.ogg`. The vocals are part of the recording, so a miss cannot mute them separately. Two pickup kicks lead into 70 bars at 136.771 BPM.

| Start | Opening setting | Nightmare rhythm |
| --- | --- | --- |
| 14.48 s | Neon rooftop | Four kicks, short drum roll and snare |
| 35.53 s | Moonlit shrine | Same lanes and doubles as the first drop |
| 63.61 s | Bamboo grove | Same lanes and doubles again |
| 91.69 s | Aurora | Doubles follow the five syncopated kicks |
| 107.48 s | Volcanic fortress | The fourth kick lands early, then the final response drops out |

On Nightmare the first three drops repeat the same seven inputs every bar. Play **left+right, down+up, left+right, down, left, down+up, left+right**. The two singles lead straight into the fourth kick.

### Kage files and rebuild

The launcher uses `dist/Fighting_Version/Funkin.exe`. To refresh this copy after editing the mod, run `tools\Prepare-Fight.ps1`. Its optional `-GamePath` specifies the source installation on first setup. `Install-Mod.ps1 -Mod kage` also refreshes this copy unless you explicitly supply an installation path. The branch produces `dist/fighting/kage-mod.zip` and `dist/fighting/kage.fnfc`. Extracting the archive into the original game would replace the original Kage mod.

To edit the score, change [the phrase rows](tools/kage_chart.py). Each group of four characters represents one beat. Capitals mark the Normal rhythm and lowercase letters add Hard fills. Regenerating the archive replaces any edits made directly in `dist`.

```powershell
.\.audio-venv\Scripts\python.exe tools\build_kage.py
.\tools\Prepare-Fight.ps1
.\.audio-venv\Scripts\python.exe tools\validate_kage.py --game dist\Fighting_Version
node tools\test_kage_fight.js
```

The builder reuses the bundled Ogg by default. Pass `--encode --source "path to the original.mp3"` to encode it again. The validator uses FFmpeg and the source MP3 in Downloads or a path supplied with `--source`. Pass `--game "path to game"` to compare installed files too. The Node test simulates hit ratings, miss events, aura growth and all five drops. It checks costumes, camera changes, shockwaves and landing poses at 24, 60 and 144 fps with full and reduced effects.

Edit [the five exchanges](tools/kage_fight.py) for the playable drops. Each letter in `ROUNDS` maps to a drum accent, independent of the notes. See the [new fight poses and prompts](art/KAGE-RUSH.md).

Edit [fight audio](tools/kage_foley.py) to change the mix and [victory choreography](tools/kage_victory.py) to retime the ending. The build renders both independently of the song and the opening.

Edit the [opening choreography](tools/kage_duel.py) to change the poses and shots. The build reuses the shipped `sounds/kage-duel.ogg`. To change the music or the impact timing, run `.\.audio-venv\Scripts\python.exe tools\kage_intro_audio.py` before rebuilding. Regenerating this audio uses the local 44.1 kHz stereo stems `drums.wav`, `other.wav` and `bass.wav` in `analysis/stems/kage/`.

See [timing checks](analysis/kage-validation.json), [native tests](analysis/kage-playtest.json), [fight animation and prompts](art/KAGE-EXCHANGES.md), [original opening art](art/KAGE-OPENING.md), [stage and Sumi art](art/KAGE.md), [Boyfriend and Girlfriend costumes](art/KAGE-CAST.md), [extra animation frames](art/KAGE-MOTION.md), [airborne outfits](art/KAGE-FLIGHT.md) and [credits](mods/kage/CREDITS.md).

---

# ENERGIZE: VS VOLT — 1.4

A native Friday Night Funkin’ **0.8.4** level using the supplied **Energize — Tonytonychopper999** recording.

## Play

The mod is installed in `C:\Users\Leane\Downloads\funkin-windows-64bit\mods\energize`.
Open **Launch ENERGIZE.cmd**, choose **Freeplay → Energize**, and select Easy, Normal, Hard, Erect, or Nightmare.
Your normal controls, health, scoring, and game-over mechanics apply. The mod never enables bot play.

## Instrumental chart revision

Boyfriend follows instrumental synth motifs and the clear drum pulse. VOLT supplies lighter bass/drum accompaniment. Vocal and full-mix attack detectors no longer provide any notes. The supplied recording still plays intact, including its vocals; this changes what is charted, not the music.

- **25.534–37.534 seconds:** the six-hit synth riff uses simultaneous pairs on Hard, Erect, and Nightmare. Four spaced hits lead into two quicker hits. Pairs change every two bars: left+right, down+up, left+up, then down+right.
- **37.534–49.534 seconds:** Boyfriend plays a continuous, repeating synth stream with a recurring down-arrow anchor. It follows this song’s syncopation rather than borrowing MILF’s timestamps.
- The same patterns return at **103.534–115.534** and **115.534–127.534 seconds**.
- Easy uses fewer attacks. Normal keeps single notes. Advanced charts retain every Hard note and add supported drum fills and accents elsewhere.

The opening uses repeating synth phrases. Snare builds use a steady percussion pulse. Loud drops use the kick/snare as their anchor with distinct synth offbeats. Quiet texture attacks are not automatically converted into filler notes. This revision intentionally has fewer notes than 1.3.

| Difficulty | Player notes | Doubles | Scroll speed |
| --- | ---: | ---: | ---: |
| Easy | 263 | 0 | 1.5 |
| Normal | 582 | 0 | 2 |
| Hard | 751 | 96 | 2.5 |
| Erect | 832 | 145 | 2.8 |
| Nightmare | 889 | 195 | 3.1 |

Timing uses **160 BPM** and the original **34 ms** grid reference. Each note requires an instrumental attack within 35 ms; repeating phrases keep consistent spacing instead of following detector jitter. Separated stems are estimates and can contain leakage. These checks do not replace human listening and playtesting.

## Short practice runs

Open **Practice ENERGIZE riff.cmd** or **Practice ENERGIZE repeat.cmd**. Choose a difficulty, then **Playtest Song**. Each run is 28.5 seconds long: the doubles start at 3 seconds and the synth stream at 15 seconds. Practice uses the standard stage and the same shifted chart notes, making it easy to review the rhythm without replaying the opening. These clips do not alter the installed song or its full recording.

## Stage and characters

The Dynamo retains its reactor rings, beams, lightning, sparks, equalizer, floor rings, reactive character halos, and camera changes. Effects remain behind the characters and native interface. The game’s **Flashing Lights** preference reduces brightness and disables lightning and sharp pulses.

The full **187.5708-second** recording, original artwork, character definitions, stage geometry, and stage script remain unchanged. Missing notes affects health and score but cannot mute individual instruments inside the supplied full mix.

## Verification

All five charts pass checks for audio identity, asset references, spacing, collisions, instrumental provenance, riff doubles, repeated motifs, and difficulty progression. Erect and Nightmare preserve the complete Hard core. See `analysis/validation.json`, `analysis/chart-report.json`, `analysis/v14-clip-alignment.json`, and `analysis/practice-validation.json`. Native integration observations are recorded separately in `analysis/native-playtest-v14.json`. Bot play verifies loading and rendering, not subjective timing feel.

## Install and rebuild

Copy `mods/energize` into an FNF 0.8.4 installation’s `mods` folder, or run:

```powershell
.\tools\Install-Mod.ps1 -GamePath 'C:\path\to\funkin-windows-64bit'
```

The installer backs up the existing ENERGIZE mod under `backups`. `dist/energize-mod.zip` contains the complete mod; `dist/energize.fnfc` is its editable native chart archive.

Development uses Python 3.12, FFmpeg, and `tools/requirements-audio.txt`. The existing `.audio-venv` contains the required packages. The chart builder needs `analysis/instrumental-parts.json`; audio analysis needs the locally estimated stems. Legacy `analyze_parts.py` still produces visual envelopes only, so its combined lead signal cannot supply chart notes.

```powershell
.\.audio-venv\Scripts\python.exe tools\separate_audio.py
.\.audio-venv\Scripts\python.exe tools\analyze_parts.py
.\.audio-venv\Scripts\python.exe tools\analyze_instrumental.py
.\.audio-venv\Scripts\python.exe tools\build_mod.py
.\.audio-venv\Scripts\python.exe tools\validate_mod.py
.\.audio-venv\Scripts\python.exe tools\package_mod.py
.\.audio-venv\Scripts\python.exe tools\package_practice.py
```

See `research/MODDING.md` for references and implementation decisions. Read the music and asset credits before sharing.
