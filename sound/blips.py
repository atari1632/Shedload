"""The button sounds, which are too small to be worth recording, and a piano, which nobody was
going to drop for us. Each is a few sums.

A blip is a function that gives samples from -1 to 1, at RATE a second. pack.py makes them
all equally loud, so only the balance inside each one matters.

Each has three takes, like every other sound. They differ by a little pitch and a little
grit, so a blip only has to be written once.
"""
import math
import random

RATE = 44100


TAKES = {"": 1.0, "_2": 0.93, "_3": 1.06}  # How high each take is.
_high = 1.0


def tone(start, long, low, high, loud, reedy=0.0, fall=3.0):
    """A note that slides from one pitch to another."""
    phase = 0.0
    for i in range(int(long * RATE)):
        t = i / (long * RATE)
        phase += math.tau * _high * (low + (high - low) * t) / RATE
        x = math.sin(phase)
        x += reedy * (max(-1.0, min(1.0, 3 * x)) - x)
        yield int(start * RATE) + i, x * loud * min(i / 90, 1.0) * (1 - t) ** fall


def tick(start, long, dull, loud, fall=2.0):
    """A knock: noise, with everything above `dull` taken off."""
    luck = random.Random(f"{start} {long} {dull} {_high}")
    part, a, b = 1 - math.exp(-math.tau * _high * dull / RATE), 0.0, 0.0
    for i in range(int(long * RATE)):
        t = i / (long * RATE)
        a += (luck.uniform(-1, 1) - a) * part
        b += (a - b) * part
        yield int(start * RATE) + i, b * loud * min(i / 40, 1.0) * (1 - t) ** fall


def mixed(*layers):
    found = [spot for layer in layers for spot in layer]
    out = [0.0] * (max(i for i, _ in found) + 1)
    for i, x in found:
        out[i] += x
    return out


def string(start, long, pitch, loud, dies):
    """A piano string, hit hard: its note and a few above it, each a little sharp, and the high ones gone first."""
    for n in range(1, 6):
        each = math.tau * _high * pitch * n * math.sqrt(1 + 0.0006 * n * n) / RATE
        for i in range(int(long * RATE)):
            yield int(start * RATE) + i, math.sin(each * i) * loud / n * math.exp(-i / RATE * dies * (1 + 0.5 * n)) * min(i / 60, 1.0) * min((long * RATE - i) / 900, 1.0)


def piano():
    """Every string at once, the case giving way, and after a moment one last note."""
    luck = random.Random(f"piano {_high}")
    strings = [string(luck.uniform(0, 0.035), luck.uniform(0.5, 0.95), 55 * 2 ** (luck.randrange(48) / 12), 0.22, 2.0) for _ in range(16)]
    wood = [tick(0, 0.1, 1600, 3.2), tick(0.03, 0.07, 4400, 1.6), tick(0.11, 0.12, 900, 1.8), tick(0.22, 0.05, 2600, 1.1), tick(0.34, 0.04, 3400, 0.8), tick(0.47, 0.03, 4200, 0.5)]
    return mixed(*strings, *wood, tone(0, 0.26, 110, 36, 1.9), string(1.15, 0.5, 784, 0.55, 4.0))


ONCE = {
    # A big switch: down, and back up.
    "click": lambda: mixed(tick(0, 0.02, 3800, 1.6), tone(0, 0.05, 420, 260, 0.5), tick(0.045, 0.02, 2600, 0.8)),
    # Lighter, for turning from one page to another.
    "tab": lambda: mixed(tick(0, 0.016, 5200, 1.2), tone(0, 0.035, 900, 640, 0.35)),
    # Two notes up: ready.
    "aim": lambda: mixed(tone(0, 0.06, 520, 540, 0.6, 0.4), tone(0.06, 0.11, 780, 800, 0.6, 0.4), tick(0, 0.015, 4000, 0.7)),
    # A dull double buzz.
    "refused": lambda: mixed(*(tone(at, 0.09, 150, 138, 0.8, 0.9, 0.6) for at in (0, 0.12))),
    # The same two notes, down again.
    "undo": lambda: mixed(tone(0, 0.06, 760, 700, 0.6, 0.3), tone(0.06, 0.13, 520, 420, 0.6, 0.3), tick(0, 0.015, 3000, 0.6)),
    # A heavy lever.
    "end_turn": lambda: mixed(tick(0, 0.03, 2400, 1.3), tone(0.05, 0.22, 170, 62, 1.2, 0.2), tick(0.05, 0.05, 1500, 2.2), tone(0.05, 0.16, 392, 388, 0.2)),
    # Something heavy whistling down, as heard from underneath.
    "piano_falls": lambda: mixed(tone(0, 0.65, 1500, 430, 0.8, 0.15, 0.35)),
    "piano_lands": piano,
}


def _take(make, high):
    def blip():
        global _high
        _high = high
        return make()
    return blip


BLIPS = {name + end: _take(make, high) for name, make in ONCE.items() for end, high in TAKES.items()}
