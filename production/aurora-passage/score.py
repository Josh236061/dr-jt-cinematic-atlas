"""Original 24-second instrumental score for The Aurora Passage."""

import math
from pathlib import Path
import wave

import numpy as np

SAMPLE_RATE = 48_000
PROGRESSION = (
    (0.00, 4.33, (38, 45, 53, 57, 64)),
    (4.07, 3.80, (34, 46, 53, 57, 60)),
    (7.50, 4.21, (41, 48, 55, 60, 64)),
    (11.41, 4.16, (36, 43, 50, 55, 62)),
    (15.00, 4.03, (43, 50, 58, 62, 69)),
    (18.71, 5.29, (38, 45, 53, 60, 64, 69)),
)
MELODY = (
    (.83, 69, .57), (2.02, 72, .47), (2.89, 76, .40), (3.59, 74, .42),
    (4.86, 72, .48), (6.03, 69, .48), (6.86, 65, .37),
    (7.54, 72, .54), (8.79, 76, .51), (9.67, 79, .46), (10.60, 76, .45),
    (11.78, 74, .52), (13.13, 67, .41), (14.41, 69, .40),
    (15.09, 74, .49), (16.32, 77, .43), (17.30, 81, .38), (18.14, 77, .39),
    (19.03, 76, .47), (20.43, 72, .39), (21.25, 69, .42), (22.11, 65, .35),
)


def frequency(note):
    return 440. * 2. ** ((note - 69.) / 12.)


def tape(strings):
    return np.sin(np.asarray(strings) * math.tau)


def felt_piano(time, hz, phase):
    envelope = (1. - np.exp(-time * 113.)) * np.exp(-time * 1.42)
    fundamental = tape(hz * time + phase)
    paired = tape(hz * 1.0021 * time + phase * .71)
    second = tape(hz * 2.001 * time + phase * .5) * np.exp(-time * 1.8)
    third = tape(hz * 3.008 * time + .17) * np.exp(-time * 3.0)
    hammer = tape(hz * 5.11 * time + phase) * np.exp(-time * 44.)
    return envelope * (.55 * fundamental + .37 * paired + .18 * second + .062 * third + .12 * hammer)


def bowed(time, hz, phase):
    vibrato = .031 * np.sin(time * 2.8 + phase * 3.)
    fundamental = tape(time * hz + vibrato + phase)
    octave = tape(time * hz * 2.002 + vibrato * 1.55 + phase) * .28
    fifth = tape(time * hz * 2.998 + vibrato * 2.2 - phase) * .095
    return (fundamental + octave + fifth) * .71


def mix_note(output, second, note, length, volume, pan, layer, phase):
    start = round(second * SAMPLE_RATE)
    count = min(round(length * SAMPLE_RATE), output.shape[0] - start)
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    if layer == "piano":
        audio = felt_piano(t, frequency(note), phase)
        audio *= np.minimum(1., (length - t) * 5.)
    else:
        envelope = np.sin(np.pi * np.minimum(1., t / length)) ** 1.30
        audio = bowed(t, frequency(note), phase) * envelope
    left, right = math.sqrt((1. - pan) * .5), math.sqrt((1. + pan) * .5)
    output[start:start + count] += audio[:, None] * (volume * left, volume * right)


def save_score(path: Path, duration: float):
    sound = np.zeros((round(SAMPLE_RATE * duration), 2), dtype=np.float64)
    for chord_number, (start, span, notes) in enumerate(PROGRESSION):
        for i, note in enumerate(notes):
            mix_note(sound, start, note, span, .075 if i < 2 else .041, -.45 + i * .19,
                     "bow", .123 * (i + 1) * (chord_number + 1))
        mix_note(sound, start + .18, notes[1], 3.0, .132, -.22, "piano", .37)
        mix_note(sound, start + .47, notes[3], 2.8, .105, .14, "piano", .49)
    for i, (start, note, emphasis) in enumerate(MELODY):
        mix_note(sound, start, note, 3.7, emphasis * .62, -.09 + .17 * math.sin(i * 1.47),
                 "piano", .06 + i * .172)

    dry = sound.copy()
    for delay, gain in ((.087, .21), (.151, .13), (.221, .12), (.346, .10), (.49, .073), (.66, .044)):
        samples = round(delay * SAMPLE_RATE)
        sound[samples:] += dry[:-samples, ::-1] * gain

    time = np.arange(len(sound)) / SAMPLE_RATE
    sound *= np.minimum(1., time / .36)[:, None]
    sound *= (np.clip((duration - time) / 2.30, 0., 1.) ** 1.4)[:, None]
    sound *= .68 / max(.68, np.max(np.abs(sound)))
    with wave.open(str(path), "wb") as score:
        score.setparams((2, 2, SAMPLE_RATE, len(sound), "NONE", "not compressed"))
        score.writeframes(np.rint(sound * 32767.).astype("<i2").tobytes())
