"""Generate independent stereo fight effects and the skippable victory sting."""
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

from kage_art import MOD
from kage_intro_audio import BEAT, RATE

TAU = np.pi*2
KICKS = {"K", "F", "L", "H", "R"}
OUTRO_BEATS = 12


def axis(seconds):
    return np.arange(round(seconds*RATE))/RATE


class Soundtrack:
    def __init__(self, beats, seed):
        self.audio = np.zeros((round(beats*BEAT*RATE),2))
        self.rng = np.random.default_rng(seed)

    def put(self, at, samples, pan=0):
        i = round(at*RATE)
        n = min(len(samples),len(self.audio)-i)
        assert i>=0 and n>0
        self.audio[i:i+n] += samples[:n,None]*np.sqrt([1-pan,1+pan])

    def noise(self, t, low, high):
        band = butter(2,[low,high],btype="bandpass",fs=RATE,output="sos")
        filtered = sosfilt(band,self.rng.standard_normal(len(t)))
        return filtered/np.std(filtered)

    def swish(self, at, length, gain, pan):
        t = axis(length)
        u = t/length
        sweep = (1-u)*self.noise(t,240,900) + u*self.noise(t,840,4300)
        self.put(at, gain*np.sin(np.pi*u)**2*sweep, pan)

    def impact(self, at, move, pan, finish=False, gain=1):
        # A gloved jab is short and dry. The shoe hits lower, with a broader
        # cloth rush and a second sole slap. Only a finish gets the long tail.
        kick = move in KICKS
        weight = 1.14 if move in ("B","D","A","U","RUSH","C","X","L") else 1
        length = .146 if kick or finish else .086
        self.swish(at-length*.88, length, (.054 if finish else .030 if kick else .014)*gain, -pan)
        t = axis(.75 if finish else .205)
        pitch = self.rng.uniform(.92,1.08)
        base = 62 if finish else 100 if kick else 148
        tone = np.sin(TAU*pitch*(base*t+2.6*(1-np.exp(-102*t))))
        body = tone*np.exp(-(10 if finish else 21 if kick else 33)*t)
        knock = self.noise(t,245,960)*np.exp(-36*t)
        crack = self.noise(t,1050 if kick else 1450,6500)*np.exp(-71*t)
        hit = (.86 if kick else .66)*body + .48*knock + (.63 if kick else 1.21)*crack
        if finish:
            # The second attack coincides with the 0.105-beat camera release.
            hit += .55*np.sin(TAU*(44*t+1.6*(1-np.exp(-30*t))))*np.exp(-6*t)
            for direction in (-1,1):
                self.swish(at+.105*BEAT,.33,.041*gain,direction*.60)
                self.put(at+.105*BEAT, .034*gain*self.noise(t,115,1280)*np.exp(-6*t), direction*.6)
            self.put(at+.012,.054*gain*crack,-.25)
        elif kick:
            self.put(at+.020,.048*gain*knock,-pan)
        hit = np.tanh(hit*1.52)*np.minimum(1,t*2450)
        hit *= np.minimum(1,(t[-1]-t)*65)
        # Match the first 100 ms of each hit. Keep the transient below the
        # song even on a double strike. A short room reflection gives width.
        rms = np.mean(hit[:RATE//10]**2)**.5
        level = .166 if finish else weight*(.095 if kick else .082)*self.rng.uniform(.93,1.05)
        hit *= gain*level/rms
        self.put(at,hit,pan)
        self.put(at+(.092 if finish else .033),hit*(.23 if finish else .12),-pan)

    def write(self, name):
        audio = self.audio
        audio[:88] *= np.linspace(0,1,88)[:,None]
        audio[-1800:] *= np.linspace(1,0,1800)[:,None]
        assert np.isfinite(audio).all() and np.abs(audio).max()<.94
        path = MOD / "sounds" / (name+".ogg")
        subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(RATE),
                        "-ac","2","-i","pipe:0","-c:a","libvorbis","-q:a","6",
                        "-fflags","+bitexact",str(path)],input=audio.astype("<f4").tobytes(),check=True)


def render_bouts(rounds):
    for i,r in enumerate(rounds):
        mix = Soundtrack(r["end"]+2/3,890+i)
        # Skip the initial visual flare. Swing sounds lead their hits by
        # a fraction of a beat and are independent of the player's judgement.
        for hit in r["hits"][1:]:
            pan = np.clip((hit["x"]-700)/700,-.3,.3)
            mix.impact(hit["t"]*BEAT,hit["move"],pan,hit is r["hits"][-1])
        mix.write(f"kage-bout-{i+1}")


def render_victory():
    mix = Soundtrack(OUTRO_BEATS,1012)

    def note(beat, midi, duration, level, pan=0):
        t = axis(duration*BEAT)
        phase = TAU*440*2**((midi-69)/12)*t
        env = np.minimum(1,t*180)*np.minimum(1,(t[-1]-t)*10)
        wave = np.sin(phase)+.34*np.sin(2*phase)+.21*np.sin(3*phase+.3)
        tone = level*env*np.exp(-3.1*t)*wave
        mix.put(beat*BEAT,tone,pan)
        mix.put(beat*BEAT+.104,tone*.17,-pan)

    # A two-bar challenge and response, then one bar of victory music.
    for beat in (0,1,1.5,2,2.5,3,3.5,4,5.5,6,6.75,7.5,8,9,10,10.75):
        note(beat, 38 if beat<4 else 33 if beat<8 else 50,.68,.113)
    for beat,pitch in ((0,57),(.5,62),(1,65),(1.5,69),(5.5,57),(6,62),(6.5,66),(7,69),
                       (7.5,73),(8,74),(8.5,78),(9,81),(9.5,85),(10,86)):
        note(beat,pitch,1.7 if beat==10 else .68,.104, .28 if beat%1 else -.25)
    for beat in (8,10):
        for pitch in (50,57,62,66,69):
            note(beat,pitch,1.84,.045,(pitch-60)*.035)
    mix.swish(1.34*BEAT,.27,.078,-.34)
    mix.impact(2*BEAT,"B",.19,gain=2.1)
    mix.swish(2.76*BEAT,.20,.099,.23)
    mix.swish(3.42*BEAT,.24,.062,.28)
    mix.impact(4*BEAT,"U",0,True,1.54)
    mix.swish(4.44*BEAT,.34,.079,-.47)
    mix.impact(5.5*BEAT,"F",-.47,gain=1.63)
    mix.impact(5.75*BEAT,"P",.35,gain=1.1)
    mix.swish(7.7*BEAT,.20,.076,.25)
    mix.impact(8*BEAT,"C",0,gain=1.67)
    mix.audio = .81*np.tanh(1.34*mix.audio)
    mix.write("kage-victory")
