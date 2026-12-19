"""Score the fight and five-beat count-in with the supplied Kage recording."""
from pathlib import Path
import subprocess
import numpy as np
from scipy.signal import butter, sosfilt
from kage_chart import BPM

ROOT = Path(__file__).resolve().parents[1]
RATE = 44100
BEAT = 60 / BPM
FIGHT = 18
COUNTDOWN = 5
LENGTH = (FIGHT + COUNTDOWN) * BEAT
OUTPUT = ROOT / "mods/kage/sounds/kage-duel.ogg"

# Beat, screen x and y, burst size, punch strength, stereo pan. These cues
# drive the sound, hit sparks and camera response from one set of timings.
HITS = [
    (2, 821, 591, .67, .92, .21),        # jab into crossed guard
    (2.5, 921, 608, .48, .57, .28),      # quick second jab
    (4, 730, 594, .72, .87, -.08),       # open palm catches the counter
    (6, 718, 688, .61, .82, .02),        # body shot
    (8, 772, 517, 1.18, 1.48, .08),      # rising uppercut
    (9.5, 344, 856, .56, .68, -.56),     # Sumi skids
    (15, 305, 573, 3.27, 1.65, -.31),    # eruption
    (16, 1158, 853, .42, .52, .6),       # Boyfriend lands
]


def music():
    """Cut six instrumental bars of the first drop, surrendering the last beat
    to the two pickup kicks at the beginning of the unmodified gameplay Ogg."""
    n = round(LENGTH * RATE)
    start = round((1 + 8*4) * BEAT * RATE)
    folder = ROOT / "analysis/stems/kage"

    def excerpt(name):
        # The source stems are float WAVs aligned to the original MP3.
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(folder / (name + ".wav")),
            "-af", f"atrim=start_sample={start}:end_sample={start+n}",
            "-ar", str(RATE), "-ac", "2", "-f", "f32le", "-"
        ])
        return np.frombuffer(raw, dtype="<f4").reshape(n, 2).astype(float)

    drums = excerpt("drums")
    riff = excerpt("other") + excerpt("bass")
    b = np.arange(n) / (RATE * BEAT)

    def gain(points):
        beats, values = zip(*points)
        return np.interp(b, beats, values)[:, None]

    # Let the first punch open the filter. Pull the kick down under the
    # close-ups, then bring the riff into focus underneath Ready / Set / Go.
    rhythm = gain([(0, .54), (1.7, .82), (7.94, .82), (8, .38), (8.8, .62),
                   (11, .45), (13.5, .28), (14.96, .24), (15.8, .84), (18, .66),
                   (20, .58), (22, .76), (22.52, .41), (22.92, .08)])
    opened = gain([(0, .05), (1.2, .28), (2, 1), (7.9, 1), (8.04, .18), (10, .72),
                   (12, .24), (14.85, .08), (15.1, 1), (17.9, .92), (19, .65), (22, 1)])
    track = drums * rhythm + riff * gain([(0, .68), (2, .84), (8, .78), (11, .72),
                                         (14, .55), (15, .81), (18, .76), (22.6, .9)])
    low = sosfilt(butter(2, 690, fs=RATE, output="sos"), track, axis=0)
    return low + opened * (track - low)


def render():
    mix = np.zeros((round(RATE * LENGTH), 2))
    rng = np.random.default_rng(411)
    tau = 2 * np.pi

    def axis(seconds):
        return np.arange(round(seconds * RATE)) / RATE

    def put(at, sound, pan=0):
        i = round(at * RATE)
        n = min(len(sound), len(mix) - i)
        mix[i:i+n] += sound[:n, None] * np.sqrt([1 - pan, 1 + pan])

    def noise(t, low, high):
        filtered = sosfilt(butter(2, [low, high], btype="bandpass", fs=RATE, output="sos"),
                           rng.standard_normal(len(t)))
        return filtered / np.std(filtered)

    def air(at, length, volume, pan, pitch=1):
        t = axis(length)
        u = t / length
        swept = noise(t, 125*pitch, 600*pitch) * (1-u) + noise(t, 550*pitch, 3100*pitch) * u
        env = np.sin(u * np.pi)**2
        put(at, volume * swept * env, pan)

    def smack(at, power, pan):
        t = axis(.74)
        kick = np.sin(tau * (48*t + 2.8*(1-np.exp(-75*t)))) * np.exp(-11*t)
        crack = noise(t, 400, 6900) * np.exp(-52*t) + noise(t, 110, 510) * np.exp(-19*t)
        put(at, power * (kick * .67 + crack * .31) * np.minimum(1, t*2100), pan)
        put(at+.091, power * .105 * crack, -pan)

    def call(at, length, pitch, bend, gain, pan):
        t = axis(length)
        u = t / length
        wave = tau * np.cumsum(pitch + bend*u + 3*np.sin(36*t)) / RATE
        voice = np.sin(wave) + .47*np.sin(2*wave+.4) + .28*np.sin(3*wave) + .16*np.sin(5*wave)
        out = np.tanh(voice * 1.7) * np.minimum(1, t*100) * (1-u**2)**2
        put(at, gain*out, pan)
        put(at+.117, gain*.14*out, -pan)

    # Air rushes lead the fists. Misses sweep past without the impact crack.
    call(.46*BEAT, .12, 330, 75, .17, .45)
    call(.78*BEAT, .16, 415, -160, .15, .45)
    for at, duration, gain, pan, pitch in [
        (1.72, .29, .11, -.45, .68), (2, .15, .18, .16, 1.24),
        (2.5, .15, .14, .30, 1.56), (3, .23, .19, .56, .82),
        (3.5, .13, .12, .39, 1.52), (4, .18, .16, -.09, 1.23),
        (4.5, .17, .15, -.41, 1.54), (5, .24, .20, -.57, .81),
        (6, .18, .19, -.04, 1.17), (6.75, .13, .16, .21, 1.65),
        (7, .19, .22, .39, .82), (7.5, .16, .11, .26, 1.43),
        (8, .21, .22, -.04, .74), (9.5, .41, .15, -.49, .88),
        (12.75, .34, .12, -.46, 1.15), (15, .42, .24, 0, .74),
    ]:
        air(at*BEAT - duration*.67, duration, gain, pan, pitch)
    for at, _, _, _, power, pan in HITS:
        smack(at*BEAT, power, pan)
    t = axis(1.05)
    put(8*BEAT, (.085*np.sin(tau*1760*t) + .038*np.sin(tau*2638*t)) * np.exp(-3.9*t), .12)
    air(9.5*BEAT, .25, .085, -.63, 1.45)
    for at, pitch, bend in [(10, 493, 91), (10.4, 587, -181), (10.86, 490, -104), (11.25, 392, -91)]:
        call(at*BEAT, .169, pitch, bend, .225, .52)

    # The growl climbs over four kicks, then the shockwave sweeps left to right.
    for at in (11, 12, 13):
        t = axis(.38)
        put(at*BEAT, .29*np.sin(tau*(51*t+1-np.exp(-64*t)))*np.exp(-10*t), -.38)
    t = axis(4*BEAT)
    u = t / (4*BEAT)
    hum = np.sin(tau*(59*t + 18*t**2)) + .66*np.sin(tau*(60.3*t + 18*t**2))
    put(11*BEAT, .143*hum*u + .078*noise(t, 480, 2100)*u**2, -.22)
    smack(13.5*BEAT, .82, -.2)
    for at, f, bend, duration in [(13.51, 118, 49, .171), (13.91, 149, -82, .51)]:
        call(at*BEAT, duration, f, bend, .296, -.12)
        call(at*BEAT, duration, f*.514, bend*.498, .218, .12)
    air(15*BEAT, .52, .21, .54, .52)
    t = axis(1.21)
    put(15*BEAT, (.24*np.sin(tau*(40*t+2.7*(1-np.exp(-26*t)))) + .08*noise(t, 65, 1300))*np.exp(-3.5*t))
    for at, pan in ((16.75, -.56), (17.25, .56)):
        air(at*BEAT-.11, .16, .075, pan, 1.6)
        smack(at*BEAT, .29, pan)
    # Only the fight gets station reflections. A reversed breath leads into
    # the pickup to let the first unfiltered kick come through cleanly.
    for delay, gain in ((.037, .145), (.087, .108), (.163, .075)):
        n = round(delay * RATE)
        mix[n:] += mix[:-n, ::-1] * gain
    t = axis(BEAT * 1.5)
    put(21.5*BEAT, .096*noise(t, 750, 5200)*(t/t[-1])**2)
    mix = .872 * np.tanh(music()*1.42 + mix*1.29)
    # Suppress clicks at the beginning, skip point and sample boundary.
    mix[:88] *= np.linspace(0, 1, 88)[:, None]
    cut = round(FIGHT * BEAT * RATE)
    mix[cut-80:cut+80] *= np.abs(np.linspace(-1, 1, 160))[:, None]
    mix[-920:] *= np.linspace(1, 0, 920)[:, None]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE),
                    "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "6", str(OUTPUT)],
                   input=mix.astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    render()
