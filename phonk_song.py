"""Dark emotional phonk (whitearmor-style): dreamy cowbell lead over an 808.

New composition — reverbed-cowbell lead playing a legato, chord-tone melody
over an emotional minor progression, with 808 bass and hard phonk drums.
"""

from __future__ import annotations

from dataclasses import dataclass

PPQ = 96
STEP = 24          # 16th note
BEAT = 96          # quarter note
BAR = 384          # 4/4 bar (4 * 96)

# Channel indices matching the `phonk mano.flp` base template channels.
KICK = 2
SNARE = 5
CLAP = 4
HAT = 16       # FX Mano (used sparingly as percussive tick)
BASS = 21      # 808_shot
COW = 1        # cowbell — the dreamy lead
VOX = 25       # acapella
PERC = 9       # snare fill
CRASH = 14

# --- F minor (dark, emotional). MIDI note numbers. ---
F2, G2, Ab2, Bb2, C3, Db3, Eb3, F3 = 41, 43, 44, 46, 48, 49, 51, 53
G3, Ab3, Bb3, C4, Db4, Eb4, F4 = 55, 56, 58, 60, 61, 63, 65
G4, Ab4, Bb4, C5, Db5, Eb5, F5 = 67, 68, 70, 72, 73, 75, 77

# Emotional 4-bar progression: Fm(i) - Ab(III) - Db(VI) - Eb(VII)
# Each entry: (root_midi, [chord tones], [color tones for melody])
PROGRESSION = [
    (F2,  [F3, Ab3, C4],  [G3, Eb4]),   # Fm
    (Ab2, [Ab3, C4, Eb4], [Bb3, F4]),   # Ab
    (Db3, [Db4, F4, Ab4], [Eb4, Bb4]), # Db
    (Eb3, [Eb4, G4, Bb4], [F4, C5]),   # Eb
]


@dataclass(frozen=True)
class N:
    pos: int
    key: int
    len: int = STEP
    rack: int = 0
    vel: int = 100

    def to_note(self):
        from generate_alien_flp import Note
        return Note(
            position=self.pos,
            key=self.key,
            length=self.len,
            rack_channel=self.rack,
            velocity=self.vel,
        )


def _lead(start: int, bars: int, variation: int = 0) -> list[N]:
    """Dreamy sustained pad lead: slow, legato chord-tone melody.

    The cowbell channel is repointed to a sustained factory pad, so we use long
    notes (2-beat / whole-bar sustains) outlining each chord with one emotional
    color tone — a whitearmor-style singing pad line, not rapid notes (which
    would sound muddy on a sustained sample).
    """
    notes: list[N] = []
    for bar in range(bars):
        b = start + bar * BAR
        root, chord, color = PROGRESSION[bar % 4]
        if bar % 2 == 0:
            # Rise: hold the third, lift to the color tone, resolve to the fifth.
            shape = [
                (0,      chord[1], 2*BEAT),   # third, sustained 2 beats
                (2*BEAT,  color[0],  BEAT),   # color tone (7th/9th) — emotional lift
                (3*BEAT,  chord[2],  BEAT),   # resolve to fifth
            ]
        else:
            # Fall: descend from fifth through third to a color tone.
            shape = [
                (0,      chord[2], 2*BEAT),   # fifth, sustained
                (2*BEAT,  color[1],  BEAT),   # color tone
                (3*BEAT,  chord[0],  BEAT),   # resolve down to root tone
            ]
        for off, key, ln in shape:
            notes.append(N(b + off, key, len=ln, rack=COW, vel=92))
    return notes


def _choir(start: int, bars: int) -> list[N]:
    """Sustained dreamy choir pad holding each chord root for the whole bar.

    Played on the vocal channel (repointed to a factory choir sample). Long
    whole-bar drones under the lead — the harmonic bed of the whitearmor sound.
    """
    notes: list[N] = []
    for bar in range(bars):
        b = start + bar * BAR
        root = PROGRESSION[bar % 4][0]
        # Choir an octave above the bass, sustained the whole bar.
        notes.append(N(b, root + 24, len=BAR, rack=VOX, vel=82))
    return notes



def _bassline(start: int, bars: int) -> list[N]:
    """Long sustained 808 on each chord root — emotional, droning, not bouncy."""
    notes: list[N] = []
    for bar in range(bars):
        b = start + bar * BAR
        root = PROGRESSION[bar % 4][0]
        # Long 808 sustain across the whole bar, with a soft re-hit on beat 3.
        notes += [N(b, root, len=3*BEAT, rack=BASS, vel=105),
                  N(b + 3*BEAT, root, len=BEAT, rack=BASS, vel=85)]
    return notes


def _drums(start: int, bars: int, *, sparse: bool = False) -> list[N]:
    """Phonk drum loop. Sparse variant leaves space for the dreamy intro/break."""
    notes: list[N] = []
    for bar in range(bars):
        b = start + bar * BAR
        # Snare + clap backbeat on 2 and 4
        notes += [N(b + 1*BEAT, 60, len=STEP, rack=SNARE, vel=110),
                  N(b + 1*BEAT, 60, len=STEP, rack=CLAP, vel=98),
                  N(b + 3*BEAT, 60, len=STEP, rack=SNARE, vel=115),
                  N(b + 3*BEAT, 60, len=STEP, rack=CLAP, vel=103)]
        # Kick on 1 and the "and" of 3 (phonk bounce)
        notes += [N(b, 36, len=BEAT, rack=KICK, vel=120),
                  N(b + 2*BEAT + BEAT//2, 36, len=STEP, rack=KICK, vel=100)]
        # Hats: busy on drops, sparse elsewhere
        hat_steps = (0, 2, 4, 6, 8, 10, 12, 14) if not sparse else (0, 8)
        for s in hat_steps:
            notes += [N(b + s*STEP, 60, len=STEP, rack=HAT, vel=65)]
    return notes


def _perc(start: int, bars: int) -> list[N]:
    """Snare-fill perc at the end of every 4 bars for momentum into drops."""
    notes: list[N] = []
    for bar in range(bars):
        b = start + bar * BAR
        if bar % 4 == 3:
            for s in (12, 13, 14, 15):
                notes += [N(b + s*STEP, 60, len=STEP//2, rack=PERC, vel=88)]
    return notes


# --- Pattern definitions -----------------------------------------------------
# Pattern 1: Intro — dreamy pad lead + sustained choir, no drums.
PATTERN_1 = (
    _lead(0, 8)
    + _bassline(0, 8)
    + _choir(0, 8)
    + [N(0, 60, len=BAR, rack=CRASH, vel=90)]
)

# Pattern 2: Drop — full drums + 808 + pad lead + choir + perc.
PATTERN_2 = (
    _lead(0, 4)
    + _bassline(0, 4)
    + _drums(0, 4)
    + _choir(0, 4)
    + _perc(0, 4)
    + [N(0, 60, len=BAR, rack=CRASH, vel=105)]
)

# Pattern 3: Break — pad lead + bass + choir, drums drop out (dreamy respite).
PATTERN_3 = (
    _lead(0, 4)
    + _bassline(0, 4)
    + _choir(0, 4)
)

# Pattern 4: Outro — sparse pad lead + choir, fading.
PATTERN_4 = (
    _lead(0, 4)
    + _choir(0, 4)
    + [N(0, 60, len=BAR, rack=CRASH, vel=80)]
)

PATTERNS: dict[int, list] = {
    1: PATTERN_1,
    2: PATTERN_2,
    3: PATTERN_3,
    4: PATTERN_4,
}

PATTERN_BARS = {1: 8, 2: 4, 3: 4, 4: 4}

# --- Timeline arrangement ----------------------------------------------------
# (pattern, start_bar, length_bars, track)
ARRANGEMENT: list[tuple[int, int, int, int]] = [
    (1, 0,  8, 1),   # Intro: dreamy melody + ambient vocal (8 bars)
    (2, 8,  4, 1),   # Drop 1a
    (2, 12, 4, 1),   # Drop 1b
    (2, 16, 4, 1),   # Drop 1c
    (2, 20, 4, 1),   # Drop 1d
    (3, 24, 4, 1),   # Break: dreamy respite (4 bars)
    (2, 28, 4, 1),   # Drop 2a
    (2, 32, 4, 1),   # Drop 2b
    (2, 36, 4, 1),   # Drop 2c
    (4, 40, 4, 1),   # Outro (4 bars)
]

TOTAL_BARS = 44  # ~81 sec at 130 BPM



