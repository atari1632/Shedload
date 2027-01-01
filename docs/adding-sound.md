# Adding sound

Sounds are made with [PixelLab](https://www.pixellab.ai), kept as they came in `sound/source`, and turned into the game's own files by a script. The game works without any of them: whatever has no sound is silent.

## A new sound

1. **Make three takes.** Ask PixelLab's `create_sound_effect` for the same thing three times. It never gives the same answer twice. Say what makes the noise, how often and how close: "one single heavy robot footstep on dirt, a thud with a short hydraulic hiss". Ask for one of something, or you may get several. If the bang has to come first, say "straight away". Keep it under 1.6 seconds if you can, which costs the least.
2. **Save them** in `sound/source` as `<name>.flac`, `<name>_2.flac` and `<name>_3.flac`. PixelLab gives WAV files, and this turns one into a FLAC, which is smaller and loses nothing:

```bash
ffmpeg -i download.wav -map_metadata -1 sound/source/splash_2.flac
```

3. **Pack them.** This needs `ffmpeg`. Name a take to pack only that one:

```bash
python3 sound/pack.py
```

4. **Ask for it** wherever it should be heard. Which take is heard is up to chance, but it's never the one that was heard last:

```gdscript
SoundBox.cue("splash")
```

5. **Listen.** This opens a page that plays every take as loud as the game does, and keeps a list of the ones you tick:

```bash
python3 sound/listen.py
```

6. **Check** with `./check.sh`. The `sounds` check fails if a sound has fewer than three takes, if a script asks for one that isn't there, if one is never asked for, or if twenty at once would crackle.

There can be more than three takes. Number them without a gap, because the game stops looking at the first number that's missing.

## What the script does

`sound/pack.py` cuts the quiet off both ends, makes every sound equally loud to the ear, and holds the sharpest knocks down so that they don't crackle. It refuses one that's silent, which PixelLab gives now and then. A sound that goes on too long can be cut short in `UNTIL`.

If you delete an original and run it without a name, the game's copy goes too.

## How loud, how often and how high

These are in three tables at the top of `game/ui/sound.gd`. A sound that's in none of them gets the usual.

| Table | What it sets |
|---|---|
| `LEVELS` | How loud a sound is beside the others, in decibels. Nearer 0 is louder |
| `VARIES_BY` | How far its pitch wanders each time. It's 0 for tunes, or they'd be out of tune |
| `GAPS` | The least time between two of the same. Ten tiles that catch fire at once make one whoosh |

## What sounds like what

| Where | What decides |
|---|---|
| A shot | Its shape and its kind of damage, in `SHOTS` in `game/app/battle/noises.gd`. A new weapon needs no sound of its own |
| Anything else in a battle | The event, in the other tables in `noises.gd` |
| A machine on the move | How it gets about. The more armour it has, the deeper it sounds |
| The bench | How big the component is, in `sound_of` in `tinker_bench.gd` |
| The montage | The shot it's showing, in `NOISES` in `montage.gd` |
| A button | It clicks by itself, unless what it did made a sound |

## Button sounds

Those are six small sums in `sound/blips.py`, so they cost nothing. The script makes their three takes, each a little higher or lower than the last.

The falling piano is sums in the same file: a whistle on the way down, and every string at once at the bottom.

## What it costs

A take costs 1 generation up to 1.6 seconds, 2 up to 3.2 and 3 up to 4.8. PixelLab makes ten at a time, in about half a minute. The 216 takes that came with the game took 263 in all, including a few that were made again.

## Music

The songs are in `game/audio/music`, made with Suno. They're all as loud as each other (-18 LUFS). `game/ui/music.gd` says which is the theme, which are the runs' songs, and the second each goes back to when it reaches its end. `_song` in `game/app/app.gd` says which screen has which.

To add a song, put it in that folder, and add it to `SONGS` and `LOOPS`.
