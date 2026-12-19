"""Hand-authored Kage score. One row is one bar, following a one-beat pickup."""
from typing import NamedTuple

BPM = 136.771
STEP = 15000 / BPM
DIFFICULTIES = ("easy", "normal", "hard", "erect", "nightmare")
LANES = "LDUR"


def time_at(bar, step=0):
    return round((4 + bar * 16 + step) * STEP, 3)


# Rows use four groups of four sixteenths. Capitals are Normal, lowercase
# adds Hard subdivisions, and '-' extends the previous note. Each accent
# pairs a step with the minimum tier for adding a second key (Hard = 2).
# The same phrase drives the lanes, chord positions and scenery impulses.
class Phrase(NamedTuple):
    player: str
    opponent: str
    accents: tuple = ()
    easy: tuple = (0, 4, 8, 12)


# Sumi answers the hook with the high vocal chops, then doubles the drums.
# Retain his original entries and fill around them, leaving both pickups intact.
HOOK = Phrase("L... D.u. R.L. U.R.", "U... L.R. D.L. U.R.", ((0, 3), (4, 4)))
# Main kick, two short drum hits, kick, snare. Avoid the quieter 2/6
# subdivisions here so the break before the roll is audible in the chart.
ROLL = Phrase("L... D... R.Dl U.R.", "D... R.L. U.RD L.R.",
              ((0, 2), (4, 3), (8, 4), (12, 4), (14, 3)))
# Five loud bass hits. 8 and 12 are lighter answers, always single.
SYNC = Phrase("L... D.R. u.D. l.R.", "D... L.R. U.L. D.U.",
              ((0, 2), (4, 3), (6, 4), (10, 4), (14, 3)), (0, 4, 10, 14))
# Kick moves to 11. The last bar cuts the answer at 14.
LATE = Phrase("L... D... R..U ..R.", "D... U.R. L.DR L.U.",
              ((0, 2), (4, 3), (8, 4), (11, 4), (14, 3)), (0, 4, 8, 11))
CUT = Phrase("L... D... R..U ....", "D... U.R. L.DR L...", LATE.accents[:-1], LATE.easy)
REFRAIN = Phrase("U... D.l. U.R. L.d.", "D... L.U. .DR. U.L.")
BUILD = REFRAIN._replace(accents=HOOK.accents)

# Start bar, end (exclusive), primary stage and answering stage.
DROPS = ((8, 16, "neon", "tide"), (20, 28, "tide", "grove"),
         (36, 44, "grove", "frost"), (52, 60, "frost", "ember"),
         (61, 69, "ember", "neon"))
THEMES = [primary for _, _, primary, _ in DROPS]


def phrases():
    return [
        Phrase(".... D... L.u. R--.", "L... U... R.D. U.L."),
        Phrase(".... D.l. U... R.d.", "D.U. R.L. U... D.R."),
        Phrase("..l. D... ..u. R.d.", "D.R. L.U. R.D. U.L."),
        Phrase("L.u. R.D. L..u ..R.", "R.L. U.D. R... ..L.", easy=(0, 4, 8, 14)),
        *([HOOK] * 4),
        *([ROLL] * 8),
        Phrase("L... U... R... D...", "U... L... D... R..."),
        Phrase(".... .... D.l. U.R.", "R... U... L... R.D.", easy=(8, 12, 14)),
        Phrase("L... D... U.r. D.L.", "U.L. D.U. R... D.R."),
        Phrase("D... L... U.r. L.R.", "L... R... D.L. R.U.", ((4, 4),)),
        *([ROLL] * 8),
        *([REFRAIN] * 4),
        *([BUILD] * 3),
        Phrase("R... U..l ..D. L--.", "R..D ..L. ..U. D..."),
        *([ROLL] * 8),
        *([HOOK] * 7),
        Phrase("L... D... U.R. L.U.", "L.R. U... D.R. L...", ((4, 4),)),
        *([SYNC] * 8),
        Phrase("D.l. R... U.L. D.R.", "R.D. L... U.L. D.R.", HOOK.accents),
        *([LATE] * 7), CUT,
        Phrase("L... R... D.U. L.R.", "D... U... R.D. L.R.",
               ((0, 2), (14, 2)), (0, 4, 8, 12, 14))
    ]


def score():
    bars = phrases()
    assert len(bars) == 70
    charts = {}
    for tier, difficulty in enumerate(DIFFICULTIES):
        notes = [{"t": 0, "d": 5}, {"t": time_at(0, -2), "d": 7}]
        for bar, phrase in enumerate(bars):
            doubles = {step for step, required in phrase.accents if tier >= required}
            for side, row in enumerate((phrase.player, phrase.opponent)):
                row = row.replace(" ", "")
                assert len(row) == 16 and set(row.upper()) <= set(LANES + ".-"), row
                for step, key in enumerate(row):
                    if key in ".-":
                        continue
                    if side == 0:
                        if key.islower() and tier < 2:
                            continue
                        if tier == 0 and step not in phrase.easy:
                            continue
                    lane = LANES.index(key.upper())
                    note = {"t": time_at(bar, step), "d": lane + side * 4}
                    tail = row[step + 1:]
                    length = len(tail) - len(tail.lstrip("-"))
                    if length:
                        note["l"] = round(length * STEP, 3)
                    notes.append(note)
                    if side == 0 and step in doubles:
                        # Outer or inner pair. Never vary chord shape by bar number.
                        notes.append({"t": note["t"], "d": 3 - lane})
        charts[difficulty] = sorted(notes, key=lambda n: (n["t"], n["d"]))
    return charts


def drop_cues():
    bars = phrases()
    cues = []
    for start, end, primary, answer in DROPS:
        hits = []
        for bar in range(start, end):
            for step, _ in bars[bar].accents:
                # Cut on the half-bar, then on the main kicks as the phrase
                # builds. Leave at least one full beat between scene changes.
                hits.append(time_at(bar, step))
        cuts = []
        for t in hits:
            spacing = STEP * (8 if t < time_at(start + 4) else 4)
            if not cuts or t - cuts[-1] >= spacing - .001:
                cuts.append(t)
        cues.append({"start": hits[0], "end": time_at(end), "hits": hits, "cuts": cuts,
                     "primary": THEMES.index(primary) + 1, "answer": THEMES.index(answer) + 1})
    return cues


def events():
    """Shots in musical steps. Overscan covers the complete pan, even at the widest cut."""
    result = []

    def cue(t, kind, **values):
        result.append({"t": t, "e": kind, "v": values})

    def shot(bar, step, x, y, zoom, duration, ease="sineInOut"):
        t = time_at(bar, step)
        cue(t, "FocusCamera", char=-1, x=x, y=y, duration=duration, ease=ease)
        cue(t, "ZoomCamera", zoom=zoom, mode="direct", duration=duration, ease=ease)

    def bop(bar, rate, intensity):
        cue(time_at(bar), "SetCameraBop", rate=rate, offset=1, intensity=intensity)

    # Open on Sumi, follow Boyfriend's answer, then trade the lead.
    shot(0, -4, 700, 540, .8, 0, "INSTANT")
    shot(0, -3, 560, 542, .94, 4, "quadOut")
    bop(0, 2, .55)
    shot(0, 2, 803, 550, .86, 11)
    shot(1, 0, 662, 527, .79, 14)
    shot(2, 0, 592, 553, .88, 8)
    shot(3, 0, 815, 569, .91, 12)
    shot(4, 0, 649, 541, .82, 6, "quadOut")
    shot(5, 0, 754, 559, .86, 14)
    shot(6, 0, 635, 552, .87, 12)

    # A quiet wide shot after the first drop, two close exchanges, a reset.
    bop(16, 4, .25)
    shot(16, 0, 700, 515, .78, 6, "quadOut")
    shot(16, 8, 519, 557, 1.01, 14)
    shot(17, 8, 894, 570, 1.02, 10)
    shot(18, 8, 640, 546, .85, 8)

    # The sung refrain pans over two bars. The reprise starts on the other side.
    for start, sign in ((28, -1), (44, 1)):
        bop(start, 2, .55)
        shot(start, 0, 700 + sign*135, 560, .89, 9)
        shot(start + 1, 0, 700 - sign*155, 567, .94, 22)
        shot(start + 2, 8, 700, 531, .79, 8)
        shot(start + 3, 0, 700 + sign*65, 539, .85, 12)
        shot(start + 4, 0, 700 - sign*122, 551, .91, 8)
        shot(start + 5, 0, 700 + sign*85, 555, .85, 12)
        shot(start + 6, 0, 700 - sign*70, 542, .83, 12)

    # Pull in before each downbeat. Release wide on the drop. The pan changes
    # every two bars while shorter pushes underline the fills and final kicks.
    for number, (start, end, _, _) in enumerate(DROPS):
        side = 1 if number % 2 else -1
        bop(start - 1, 1, .7)
        shot(start - 1, 0, 700, 520, .93, 10)
        shot(start - 1, 10, 700, 506, 1.005, 6, "quadIn")
        bop(start, 2, .85)
        shot(start, 0, 700, 532, .775, 3, "expoOut")
        shot(start, 4, 700 + side*83, 553, .853, 18)
        shot(start + 1, 8, 700 + side*123, 559, .91, 6)
        shot(start + 2, 0, 700, 535, .795, 5, "quadOut")
        shot(start + 2, 6, 700 - side*111, 554, .88, 18)
        shot(start + 3, 10, 700 - side*149, 562, .96, 6)
        bop(start + 4, 1, .75)
        shot(start + 4, 0, 700, 531, .78, 4, "expoOut")
        for j in (4, 5, 6, 7):
            sign = side if j % 2 == 0 else -side
            shot(start+j, 5, 700 + sign*74, 553, .865, 8)
            if j < 7:
                shot(start+j+1, 0, 700, 541, .803, 4, "quadOut")

    bop(69, 2, .4)
    shot(69, 0, 700, 540, .788, 4, "quadOut")
    shot(69, 8, 700, 522, .91, 5)
    shot(69, 14, 700, 534, .81, 2, "quadOut")
    return sorted(result, key=lambda event: event["t"])
