#!/usr/bin/env python3
"""Turns the sounds in sound/source, which came from PixelLab, into the game's own files.

    python3 sound/pack.py              # all of them
    python3 sound/pack.py shot_gun     # only these

It needs ffmpeg. The game doesn't need this, only whoever adds a sound.

Each one has the quiet cut off both ends, so that it starts when it's asked for, and is
made as loud as all the others. How loud each is in the game is in game/ui/sound.gd.

The button sounds and the piano aren't in sound/source. They're made in blips.py.
"""
import array
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from blips import BLIPS, RATE

HERE = Path(__file__).parent
FROM, TO = HERE / "source", HERE.parent / "game" / "audio" / "effects"

LOUD = -16.0      # How loud each is at its loudest, in LUFS.
PEAK = 0.84       # The highest any sample may go. That's -1.5 dB.
SQUASH = 5.0      # How far a sharp knock may be pushed into that, in dB, to be as loud as the rest.
LATE = -20.0      # Anything this far under the loudest part is cut from the start, so that a bang isn't late.
QUIET = -34.0     # The same for the end, which may die away.
STEP = RATE // 100
# Where to stop, in seconds, for what would go on too long.
UNTIL = {"alarm": 2.9}


def ffmpeg(*words, given=None):
    done = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, words)], input=given or b"", capture_output=True)
    if done.returncode:
        raise SystemExit(done.stderr.decode())
    return done.stdout


RAW = ["-f", "f32le", "-ar", RATE, "-ac", 1]


def load(name):
    if name in BLIPS:
        return array.array("f", BLIPS[name]())
    return array.array("f", ffmpeg("-i", FROM / f"{name}.flac", *RAW, "-"))


def trimmed(name, samples):
    """Without the quiet at each end, and with both ends eased so that they don't tick."""
    samples = samples[:int(UNTIL.get(name.rstrip("_0123456789"), 60) * RATE)]
    heights = [math.sqrt(sum(x * x for x in samples[i:i + STEP]) / STEP) for i in range(0, len(samples), STEP)]
    if max(heights) < 0.003:
        raise SystemExit(f"{name} is silent. Make another.")
    first = next(i for i, height in enumerate(heights) if height > max(heights) * 10 ** (LATE / 20))
    last = max(i for i, height in enumerate(heights) if height > max(heights) * 10 ** (QUIET / 20))
    out = samples[max(first * STEP - STEP // 2, 0):(last + 1) * STEP]
    # One that stops while it's still loud needs longer to fade.
    end = max(heights[max(last - 4, 0):last + 1]) / max(heights)
    fade = min(int(RATE * (0.02 + 0.16 * end)), len(out) // 3)
    for i in range(min(60, len(out))):
        out[i] *= i / 60
    for i in range(fade):
        out[-1 - i] *= i / fade
    return out


def loudness(samples):
    """The loudest it gets, in LUFS, as an ear would judge it."""
    told = ffmpeg(*RAW, "-i", "-", "-af", "apad=pad_dur=0.5,ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-", "-f", "null", "-", given=samples.tobytes())
    return max(float(line.split("=")[1]) for line in told.decode().splitlines() if line.startswith("lavfi.r128.M="))


def pack(name):
    samples = trimmed(name, load(name))
    top = max(map(abs, samples))
    gain = min(10 ** ((LOUD - loudness(samples)) / 20), PEAK / top * 10 ** (SQUASH / 20))
    sound = array.array("f", (x * gain for x in samples))
    ffmpeg(*RAW, "-i", "-", "-af", f"alimiter=limit={PEAK}:level=false:attack=1:release=40", "-map_metadata", -1, "-fflags", "+bitexact", "-flags:a", "+bitexact",
           "-c:a", "libvorbis", "-q:a", 5, TO / f"{name}.ogg", given=sound.tobytes())
    return f"{name:14} {len(samples) / RATE:4.2f} s, {loudness(sound):6.1f} LUFS"


if __name__ == "__main__":
    TO.mkdir(parents=True, exist_ok=True)
    every = sorted([path.stem for path in FROM.glob("*.flac")] + list(BLIPS))
    wanted = sys.argv[1:] or every
    for name in wanted:
        if name not in every:
            raise SystemExit(f"There's no {name} in sound/source or blips.py.")
    with ThreadPoolExecutor() as pool:
        for line in pool.map(pack, wanted):
            print(line)
    if not sys.argv[1:]:
        for old in TO.glob("*.ogg"):
            if old.stem not in every:
                print(f"{old.stem} has no original any more, so it's gone from the game.")
                old.unlink()
                old.with_name(old.name + ".import").unlink(missing_ok=True)
