# Research and implementation notes

## Kage vs Sumi

The [song guide](https://funkincrew.github.io/funkin-modding-docs/02-custom-songs-and-custom-levels/02-02-adding-the-custom-song.html) and [level guide](https://funkincrew.github.io/funkin-modding-docs/02-custom-songs-and-custom-levels/02-03-adding-a-custom-level.html) describe how the game indexes songs. The separate Polymod ID `kage-sumi` registers song and level `kage`. Character `sumi-fox` and stage `last-stop` have their own files. The existing ENERGIZE install remains independent. Both variations read the same audio. FNF can report that it found no separate vocal tracks because the supplied mix already contains vocals.

The [character guide](https://funkincrew.github.io/funkin-modding-docs/03-custom-characters/03-02-creating-a-character.html) informs the Sparrow atlas and animation names. The six drawings share a foot baseline. Idle and dance animations reuse the relaxed poses. Each singing direction has a distinct illustration. The [stage guide](https://funkincrew.github.io/funkin-modding-docs/04-custom-stages/04-01-creating-a-stage.html) describes prop names, z-order and camera coordinates. The stage script uses the song clock for the eclipse, leaves and train. During gameplay, FNF handles all note input. The stage reads the cutscene button only during the opening.

### Fighting Version · 2.1

The [0.8.4 play state](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/PlayState.hx#L2573-L2959) dispatches a hit event for both sides, including a `perfect` judgement during bot play. The stage filters by note ownership and counts the player's `sick`, `good` and `perfect` hits once per note head. The display has its own counter, since a Bad hit must clear it regardless of the native score rules. Only a penalized ghost press or a combo-breaking dropped sustain clears it. Neither the combo nor the fight changes gameplay state.

The [fight compiler](../tools/kage_fight.py) converts drum accents into two pose tracks. The renderer interpolates position, lift and rotation between samples spaced 1/24 of a beat apart. Each pose has a separate duration. The ten [costume sheets and five footwork sheets](../art/KAGE-RUSH.md) share a pose index for each fighter. The compiler compares the outlines at the glove or shoe’s height and adjusts horizontal spacing to meet there. The step, raised knee and side kick all use the same reference point under the supporting shoe. The validator checks that both drawings meet at each of the 199 contact points.

Boyfriend starts running on the drop while Sumi stays in his levitation pose for a quarter beat. The first punch lands half a beat into the drop. The stage tightens existing close shots during the exchange while preserving the original camera events in the chart. On downscroll, the fighters move farther upstage and the camera follows the floor to keep shoes visible above the receptors. The final accent triggers two simultaneous strikes. Knockback continues across the station wipe using the opening’s flight and landing drawings. The stage restores the mic poses two thirds of a beat after the wipe’s midpoint. FNF continues judging notes throughout.

The stage starts the close-up 0.21 beats before the last strike. The camera reaches 1.24 zoom on impact and pulls out to 0.78 as two rings expand from the point of contact. The last fight has a longer gap before the station returns. All five finishes use the strike time and leave the next chart camera event in control of the landing. The zoom requires both Camera Zooms and Flashing Lights. Turning off Flashing Lights also disables the shockwave.

### Timing and verification

The two opening kicks occupy one beat. The first full bar begins at 438.689 ms. Cross-correlation between repeated phrases 160 beats apart gives 136.77109 BPM. Chart timestamps use 136.771 BPM from time zero. The first three drops use a sixteenth-note fill on steps 10, 11 and 12 on Hard. The later kick pattern emphasizes steps 6, 10 and 14. Brief gaps follow the breaks in the recording.

Estimated drum, bass, other and vocal stems helped identify the patterns during authoring. The score is written by hand and builds without the stems. The validator compares the source and Ogg after decoding and checks distinct player timestamps against positive spectral changes in the Ogg. It searches within 33 ms and requires a peak above the fixed threshold. The reported distances measure proximity to those peaks. They cannot establish perceived alignment on a particular keyboard or audio device. The shipped files passed the checks in [the report](../analysis/kage-validation.json).

### Repeating drums and scene changes in 1.1

The original chart rotated directions every bar and varied the doubles across repeated drum loops. The revision uses identical rows for bars 8–15, 20–27 and 36–43, counting the first full bar as zero. The recurring drum attacks land at sixteenths 0, 4, 8, 10, 11, 12 and 14. Removing the quieter subdivisions at 2 and 6 gives the main kicks space. The second rhythm uses 0, 4, 6, 8, 10, 12 and 14. The last uses 0, 4, 8, 11 and 14, with 14 omitted in bar 68 where the response cuts out.

The validator compares both singers' complete bar patterns, including the direction of each note, hold length and simultaneous keys, on all five difficulties. It separately checks the drop timing in the packaged Nightmare chart against the audio. The [before and after figures](../analysis/kage-playtest.json) reflect changes in which attacks are charted. The audio and global offset are unchanged.

Each Nightmare double inside a drop supplies a 165 ms backdrop movement in `data/kage-drops.json`. Scene changes use a subset of those attacks and always leave at least one beat between changes. All five costumes use the same frame order, anchor and frame dimensions as Sumi. The original opponent continues to process note hits. The active costume reads the opponent's frame index, so a change of costume can happen mid-animation. Turning off Flashing Lights holds one scene per drop and removes the backdrop impulse.

### Choreography in 1.3

I examined the supplied Windows installation’s `assets/data/songs/spaghetti/spaghetti-chart.json`, the Hard notes, `assets/data/stages/sserafim.json`, `assets/scripts/stages/sserafim.hxc` and the Sakura character script. SPAGHETTI has 178 zoom cues, 86 focus cues and 103 changes to camera bounce. Its set uses different scroll factors, four drifting dust layers and timed light pulses. Character scripts select singing variants and handle lip movement. The Hard chart has 707 notes on the player lanes. The stage script can hide the opponent lanes. That setup would lose the visible duet in Kage.

Kage keeps both lanes. Its new camera track pairs focus and zoom, alternating slow verse pans with short pulls out to the full group. A 160 ms brushstroke reveals the incoming plate. Its midpoint, the outfit swap and the original scene cue share a timestamp. The six settings use separate weather drawings and two colors of moving light. Note hits drive independent floor rings and a short directional lean on each side. The singer shows a second full-body drawing after 114 ms or the end of a longer hold. Faster hits take priority. Girlfriend sways around her seat and cheers at the opening of each drop.

The 1.2 charts provided the baseline for the player note hashes in [the validator](../tools/validate_kage.py). Sumi keeps all 256 original notes and gains 256 more. The timing check for Sumi excludes the pickup at time zero because no earlier audio exists for comparison. [The validation report](../analysis/kage-validation.json) records the distance to detected onsets, along with camera counts and player chart comparisons.

### Skippable fight in 1.6

I checked the supplied build’s `assets/scripts/stages/sserafim.hxc`, `assets/scripts/stages/props/SserafimCutsceneSprite.hxc` and `assets/scripts/songs/spaghetti.hxc`. Spaghetti intercepts the first countdown, hides the HUD and uses the stage for the opening. Its first advance input displays a hint and a second skips the scene. KAGE puts the mapped button in the lower bar from the start. One press after the first 200 ms skips the fight.

The [stage script](../mods/kage/scripts/stages/last-stop.hxc) animates the fighters at Last Stop. The close-ups and letterbox bars stay on the cutscene camera while the stage camera tracks the fight. The separate 11.6-second effects track drives the [pose and camera timeline](../tools/kage_duel.py). The track ends before the song countdown and adds no offset to the chart. Disabling Flashing Lights removes the shake, reduces the glow and holds the camera steady. Disabling camera zoom also holds the camera steady.

Watching and skipping both call `finishDuel` to stop the sound, clear the overlays, recenter the camera and restore the HUD and pause controls. The first countdown sets `playedIntro` so that calling `startCountdown()` or retrying the song can’t restart the fight. Building the stage again resets the flag. Chart previews bypass the opening.

### Faster fight and musical countdown in 1.7

The [fight timeline](../tools/kage_duel.py) uses beats at 136.771 BPM for the pose changes, camera and hit accents. A typical action drawing lasts one eighth of a beat, about 55 ms. Brief holds give each impact weight. Trails use the pose sampled 0.14 beats earlier. The [validator](../tools/validate_kage.py) checks the ink near the five punch contacts and the space between the fighters during the dodges. Turning off Flashing Lights removes the afterimages, streaks and hit sparks.

The [opening arrangement](../tools/kage_intro_audio.py) starts at the first drop in the separated drums and instrumental parts. It uses 23 beats so that the original song’s one-beat pickup completes the sixth bar. The fight takes 18 beats. [FNF 0.8.4’s PlayState](https://raw.githubusercontent.com/FunkinCrew/Funkin/v0.8.4/source/funkin/play/PlayState.hx) starts its countdown five beats before the first note. The same opening audio keeps playing under that countdown. Pressing the skip key seeks directly to beat 18. The stage releases the sound at song start, retry or exit. The music file used for scoring and both singers’ notes remain unchanged.

The following implementation history applies to ENERGIZE.

## Engine identification

The user's supplied `CHANGELOG.md` and the running game identify version **0.8.4**. This is the official V-Slice engine with Polymod support. Psych Engine Lua or legacy section-based charts would not be suitable here.

## Primary references

- [Official modding documentation](https://funkincrew.github.io/funkin-modding-docs/)
- [Song installation and folder layout](https://funkincrew.github.io/funkin-modding-docs/02-custom-songs-and-custom-levels/02-02-adding-the-custom-song.html)
- [Registering a custom level in Story Mode and Freeplay](https://funkincrew.github.io/funkin-modding-docs/02-custom-songs-and-custom-levels/02-03-adding-a-custom-level.html)
- [Character definitions and Sparrow atlases](https://funkincrew.github.io/funkin-modding-docs/03-custom-characters/03-02-creating-a-character.html)
- [Stage definitions and character anchors](https://funkincrew.github.io/funkin-modding-docs/04-custom-stages/04-01-creating-a-stage.html)
- [Version-pinned song schema](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/data/song/SongData.hx)
- [Version-pinned mod API compatibility](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/modding/PolymodHandler.hx)
- [Version-pinned health icon implementation](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/components/HealthIcon.hx)
- [Version-pinned Freeplay icon implementation](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/ui/PixelatedIcon.hx)
- [Version-pinned editable archive manifest](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/data/song/importer/ChartManifestData.hx)

## Decisions

- Add a self-contained mod with unique `energize`, `volt`, and `dynamo` IDs.
- Use metadata schema 2.2.4, chart schema 2.0.0, character schema 1.0.0 and stage schema 1.0.1, verified against native data and source.
- Native chart lanes **0–3 are the player's notes**, and **4–7 are the opponent's notes**. Timestamps and hold lengths are milliseconds.
- Register a Story Mode level so the song also appears in Freeplay.
- Explicitly set both vocal lists to empty. The provided full mix is the instrumental playback track; duplicate vocal copies would double the volume.
- Keep image PNGs unchanged and define the six poses and subtle movement through Sparrow XML frame rectangles and offsets. The atlas contains 36 references to six illustrated poses, not 36 separately drawn images.
- Preserve the original mechanics. The stage HScript changes visual props and character angles only; it adds no input rules, scoring changes, or engine patches.

## Musical arrangement and timing (1.2)

Research informed a separation-first approach: estimate drums, bass, other instruments, and vocals locally; combine the latter two into a lead-oriented signal. These are imperfect model estimates, not original studio stems. The exact existing `Inst.ogg` remains the playback source.

- [Demucs, official repository and inference instructions](https://github.com/facebookresearch/demucs)
- [librosa: onset backtracking to energy minima](https://librosa.org/doc/0.11.0/generated/librosa.onset.onset_backtrack.html)
- [librosa: spectral pitch tracking](https://librosa.org/doc/0.11.0/generated/librosa.piptrack.html)
- [librosa: harmonic/percussive separation concepts](https://librosa.org/doc/main/auto_tutorials/03-advanced/plot_hprss.html)

`htdemucs` runs locally with zero random shifts and 25% overlap. Stems preserve the decoded recording’s sample count and timeline. No song upload is involved. A 1,024-sample centered STFT with 110-sample hops at 22,050 Hz measures separate attacks. Backtracking is bounded to four frames, then refined by the flux half-rise so a sustained pad cannot push a timestamp into the previous note. A circular fit to strong drum attacks establishes a 36.25 ms phase at 160 BPM. Chart timestamps use the stable sixteenth grid; an estimated attack must lie within 33 ms. These numerical bounds measure detector agreement, not human perception.

The old full-mix attack stream and fixed eight-beat turn switching are no longer used. Authored sections keep the player on lead in drops and VOLT on lead in simpler passages. The other character plays independently selected bass and drum accents. Four pitch registers guide lead direction; fast repeated pitches alternate fingers. Doubles require a simultaneous lead and drum accent. The source of every note is recorded in `analysis/note-provenance.json`.

## Difficulties and reactive visuals

- [Official variation documentation](https://funkincrew.github.io/funkin-modding-docs/02-custom-songs-and-custom-levels/02-04-what-are-variations.html)
- [Version-pinned instrumental selection](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/song/Song.hx)
- [Stage script callbacks and character access](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/stage/Stage.hx)
- [Character animation and scale behavior](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/character/BaseCharacter.hx)
- [Camera zoom event parameters](https://github.com/FunkinCrew/Funkin/blob/v0.8.4/source/funkin/play/event/ZoomCameraSongEvent.hx)

Default metadata registers Easy, Normal, and Hard plus the `erect` variation. That variation contains Erect and Nightmare and explicitly selects the empty instrumental suffix to reuse the same recording. Its time changes match the default metadata.

The visual envelope samples separated bass, lead, drums, and combined level every 40 ms. The stage samples the current song position with interpolation. Lighting intensity and lead-side halos follow the same section map as the charts. Native note-hit callbacks add character lean and halo accents. Repeated character scaling was removed after native testing exposed global-offset accumulation in Boyfriend’s renderer.

All new effect props render below character z-order. The native Flashing Lights preference reduces effect brightness and disables lightning and sharp beat pulses. The stage does not enable bot play, change note timing, or modify scoring.

## Foreground rhythm correction (1.3)

User feedback overrides the earlier assumption that the separated “other + vocals” signal always represents the perceived lead. The player preferred the original chart and wants the sound a listener would hum, with VOLT on accompaniment even in quieter sections.

Comparison with original commit `3d1aa1c` found 127 stronger original Hard attacks assigned only to VOLT in version 1.2. It also found 84 Hard player notes below the original full-mix strength floor. Stem normalization and forced role switching were therefore a poor guide to perceptual prominence; passing a grid-distance check did not validate musical feel.

The correction preserves every original foreground attack, including the opponent’s former main phrases, on Boyfriend with no timestamp shift. Original lane motifs and holds are retained wherever lane spacing allows. Advanced charts preserve the complete Hard core and add only audible full-mix attacks, with doubles supported by strong drum accents. VOLT gets sparse separated bass/drum accompaniment. This is a conservative, feedback-based approximation of the foreground, not a claim of automatic hummable-melody transcription.

The original grid reference is 34 ms, but notes retain acoustic timestamps rather than being forcibly quantized. Existing art, audio, stage geometry and script are unchanged. The section table now keeps Boyfriend as the foreground owner throughout; it still drives changes in visual intensity.

`analysis/reference-v1-chart.json` stores the original chart so rebuilding does not require Git history. Regression checks lock the original timestamps onto the player and prevent Erect/Nightmare from replacing the Hard core with unrelated rhythms. A native playtest can verify playback and rendering; the user remains the judge of musical feel.

## Instrumental-only phrases (1.4)

The latest request explicitly excludes vocal phrasing and permits instrumental synth melodies. Version 1.3’s preservation of full-mix attacks conflicts with that requirement, so its reference-chart and full-mix constraints are superseded. The new analyzer reads only `other.wav`, `bass.wav`, and `drums.wav`. It never merges vocals into the synth evidence. Source separation is imperfect, so authored rhythmic masks restrict which attacks may become notes.

Normalized waveform correlation places the September 24 clip at 25.212 seconds, with the matching reprise 78 seconds later. The September 22 clip begins at 37.624 seconds. The musical riff boundaries are 25.534–37.534 and 103.534–115.534; the following streams span 37.534–49.534 and 115.534–127.534. Both follow six attacks per bar, at sixteenth-step offsets 0, 3, 6, 9, 12, and 14. Hard and above use doubles throughout each riff, with chord pairs changing every two bars. Streams use single notes with a recurring anchor.

The installed official `assets/data/songs/milf/milf-chart.json` supplies a local reference for alternating anchors and recurring directional motifs. Its note timestamps are not copied. ENERGIZE’s own synth rhythm determines the timing and density. The original 160 BPM/34 ms grid keeps phrases consistent; each authored hit must also have separate instrumental evidence within 35 ms. No global audio delay is changed.

Regression checks independently verify the complete six-hit motifs, both repeated passages, every riff double, and Hard-core preservation in advanced charts. Short FNFC practice archives trim only copies of the music, preserve sample alignment, and shift chart notes by the same amount. They use the standard stage so the main stage’s song-position envelopes are not played against a shifted clock. The full installed song and visuals remain unchanged.
