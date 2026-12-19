"""Original short, non-looping sound design for Last Stop's opening."""
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
import subprocess

RATE = 44100
LENGTH = 11.6
OUTPUT = Path(__file__).resolve().parents[1] / "mods/kage/sounds/kage-duel.ogg"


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

    # Train rumble and two distant station chimes.
    t = axis(LENGTH)
    breeze = noise(t, 57, 245)*.029 + noise(t, 450, 1550)*.007
    put(0, breeze * (.6+.4*np.cos(1.7*t)) * np.minimum(1, t*4))
    t = axis(2.6)
    for at, f in ((.04, 659.25), (.39, 493.88)):
        bell = sum(np.sin(tau*f*h*t)/h for h in (1, 2.01, 3.14))
        put(at, bell*.08*np.exp(-2.8*t)*np.minimum(1,t*280), -.28)
    call(.81, .155, 330, 75, .145, .48)
    call(.96, .255, 415, -160, .135, .48)
    # First rush, guard, shove, a second swing that misses, then uppercut.
    air(1.29, .41, .080, -.5)
    air(1.58, .36, .235, -.2)
    smack(1.91, .86, .13)
    air(2.04, .52, .12, .47, 1.6)
    smack(2.43, .29, .53)
    air(2.73, .42, .22, .45)
    air(3.21, .29, .21, .33, .77)
    smack(3.46, 1.36, .1)
    t = axis(1.21)
    put(3.46, (.08*np.sin(tau*1760*t) + .04*np.sin(tau*2638*t)) * np.exp(-3.9*t), .12)
    air(4.01, .63, .125, -.4, .72)
    smack(4.81, .75, -.61)
    air(4.73, .51, .105, -.65, 1.5)
    # Two pitched bursts with a laughing, downward cadence.
    for at, pitch, bend in [(5.43, 493, 91), (5.6, 587, -181), (5.86, 490, -104), (6.02, 392, -91)]:
        call(at, .19, pitch, bend, .18, .52)
    # Sumi's heartbeat, charge, distorted vocal response and shockwave.
    for at in (6.37, 7.04, 7.55):
        t = axis(.48)
        put(at, .43*np.sin(tau*(51*t+1-np.exp(-64*t)))*np.exp(-10*t), -.38)
    t = axis(3.15)
    u = t/3.15
    hum = np.sin(tau*(59*t + 11*t**2)) + .66*np.sin(tau*(59.9*t + 11*t**2))
    put(6.31, .155*hum*u + .093*noise(t, 480, 2100)*u**2, -.22)
    air(7.36, .75, .17, -.44)
    smack(8.04, .92, -.2)
    for at, f, bend, duration in [(8.13, 118, 49, .245), (8.36, 149, -82, .81)]:
        call(at, duration, f, bend, .27, -.12)
        call(at, duration, f*.514, bend*.498, .22, .12)
    air(9.03, .48, .20, 0)
    smack(9.46, 1.46, -.37)
    air(9.46, .74, .22, .54, .52)
    t = axis(1.74)
    put(9.46, (.29*np.sin(tau*(40*t+2.7*(1-np.exp(-26*t)))) + .08*noise(t, 65, 1300))*np.exp(-2.65*t))
    smack(10.03, .46, .6)
    for at, pan in ((10.54, -.56), (10.72, .56)):
        air(at-.11, .16, .082, pan, 1.6)
        smack(at, .26, pan)
    # Small early reflections, then soft limit peaks and leave a clean lead-in.
    for delay, gain in ((.037, .145), (.087, .108), (.163, .075)):
        n = round(delay * RATE)
        mix[n:] += mix[:-n, ::-1] * gain
    mix = np.tanh(mix * 1.33) * .85
    mix[-RATE//2:] *= np.linspace(1, 0, RATE//2)[:, None]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE),
                    "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "6", str(OUTPUT)],
                   input=mix.astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    render()
