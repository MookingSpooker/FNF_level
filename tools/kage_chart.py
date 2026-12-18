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


HOOK = Phrase("L... D.u. R.L. U.R.", "U... .... D... ..R.", ((0, 3), (4, 4)))
# Main kick, two short drum hits, kick, snare. Avoid the quieter 2/6
# subdivisions here so the break before the roll is audible in the chart.
ROLL = Phrase("L... D... R.Dl U.R.", "D... ..L. U... ..R.",
              ((0, 2), (4, 3), (8, 4), (12, 4), (14, 3)))
# Five loud bass hits. 8 and 12 are lighter answers, always single.
SYNC = Phrase("L... D.R. u.D. l.R.", "D... ..R. ..L. ..U.",
              ((0, 2), (4, 3), (6, 4), (10, 4), (14, 3)), (0, 4, 10, 14))
# Kick moves to 11. The last bar cuts the answer at 14.
LATE = Phrase("L... D... R..U ..R.", "D... U... L..R ..U.",
              ((0, 2), (4, 3), (8, 4), (11, 4), (14, 3)), (0, 4, 8, 11))
CUT = Phrase("L... D... R..U ....", "D... U... L..R ....", LATE.accents[:-1], LATE.easy)
REFRAIN = Phrase("U... D.l. U.R. L.d.", "D... L... ..R. ....")
BUILD = REFRAIN._replace(accents=HOOK.accents)

# Start bar, end (exclusive), primary stage and answering stage.
DROPS = ((8, 16, "neon", "tide"), (20, 28, "tide", "grove"),
         (36, 44, "grove", "frost"), (52, 60, "frost", "ember"),
         (61, 69, "ember", "neon"))
THEMES = [primary for _, _, primary, _ in DROPS]


def phrases():
    return [
        Phrase(".... D... L.u. R--.", "L... .... .... U..."),
        Phrase(".... D.l. U... R.d.", ".... R... .... D..."),
        Phrase("..l. D... ..u. R.d.", ".... L... .... U..."),
        Phrase("L.u. R.D. L..u ..R.", ".... U... R... ..L.", easy=(0, 4, 8, 14)),
        *([HOOK] * 4),
        *([ROLL] * 8),
        Phrase("L... U... R... D...", "U... .... D... ...."),
        Phrase(".... .... D.l. U.R.", "R... .... L... ..D.", easy=(8, 12, 14)),
        Phrase("L... D... U.r. D.L.", "U... .... R... ...."),
        Phrase("D... L... U.r. L.R.", "L... .... D... ..U.", ((4, 4),)),
        *([ROLL] * 8),
        *([REFRAIN] * 4),
        *([BUILD] * 3),
        Phrase("R... U..l ..D. L--.", "R... .... ..U. D..."),
        *([ROLL] * 8),
        *([HOOK] * 7),
        Phrase("L... D... U.R. L.U.", "L... U... D.R. ....", ((4, 4),)),
        *([SYNC] * 8),
        Phrase("D.l. R... U.L. D.R.", "R... L... U... ....", HOOK.accents),
        *([LATE] * 7), CUT,
        Phrase("L... R... D.U. L.R.", "D... U... .... L.R.",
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
    result = [{"t": 0, "e": "FocusCamera",
               "v": {"char": -1, "x": 660, "y": 550, "duration": 0, "ease": "INSTANT"}}]
    for bar, x, zoom in [(4, 737, .81), (8, 700, .77), (16, 628, .86), (18, 753, .83),
                         (20, 700, .77), (28, 648, .84), (32, 746, .81), (36, 700, .77),
                         (44, 648, .82), (48, 744, .82), (52, 700, .77), (60, 647, .84),
                         (61, 700, .77), (69, 700, .81)]:
        t = time_at(bar)
        result.extend([
            {"t": t, "e": "FocusCamera", "v": {"char": -1, "x": x, "y": 550,
                                                "duration": 8, "ease": "sineInOut"}},
            {"t": t, "e": "ZoomCamera", "v": {"zoom": zoom, "duration": 8,
                                               "mode": "direct", "ease": "sine", "easeDir": "InOut"}}
        ])
    return result
