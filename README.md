# Shedload

A turn-based mech game for tinkerers, in 3D. Build a war machine from barrels, engines, armour plate and whatever else you can find, cross hostile country in it a tile at a time, and take what you beat home to build with.

![The title screen: a mech on a grassy road, and a house and a red phone box buried in the side of the map](docs/screenshots/title.jpg)

- **Build your own mech** from 275 components. Legs, wheels, tracks or a hover skirt underneath, and a weapon on each side.
- **Think before you move.** Enemies show what they're about to hit, no shot ever misses, and damage is never rolled.
- **Cross ten areas,** each with its own country, weather and enemies, and something large at the far end.
- **Meet 101 enemies.** Somewhere out there is also a cannon that fires lions.

This is an early build. The music was made with Suno.

## Screenshots

Every map has something buried in its side.

**The Long Dry.** Red stripes show what will be hit when you end your turn.

![A battle in the desert, with a giant rubber duck buried in the side of the map](docs/screenshots/the-long-dry.jpg)

**Low Tide.** An anchor crab has hold of the mech, and the sea is on its way in.

![A battle on the beach, with the Statue of Liberty buried in the side of the map](docs/screenshots/low-tide.jpg)

**Whiteout.** Snow golems mind a flamethrower more than they mind bullets.

![A battle in the snow, with a flying saucer buried in the side of the map](docs/screenshots/whiteout.jpg)

## Play in your browser

**[Play Shedload](https://atari1632.github.io/Shedload/)** in Chrome, Edge or Firefox, on a computer with a mouse and a keyboard. It's the whole game, and about 100 MB the first time.

Your saves stay in that browser, and clearing its data deletes them. To keep a long game safe, download it instead.

## Download and play

Get it from the [latest release](https://github.com/atari1632/Shedload/releases/latest). There's nothing to install. You need a mouse, a keyboard and a graphics card that supports Vulkan.

### Windows

For 64-bit Windows 10 or later.

1. Download the file ending `windows-x86_64.zip`.
2. Unpack it anywhere.
3. Start `Shedload.exe`.

The program isn't signed, so Windows may warn you the first time. Choose **More info**, then **Run anyway**.

### Linux

For 64-bit Linux from about 2022 onwards, such as Ubuntu 22.04.

1. Download the file ending `.AppImage`.
2. Allow it to run: in most file managers, this is in the file's **Properties**.
3. Open it.

Or do the same from a terminal, in the folder you downloaded it to:

```bash
chmod +x Shedload-*-x86_64.AppImage
./Shedload-*-x86_64.AppImage
```

## How to play

### Build

Your mech is a chassis to move on, a body to carry things, and weapons. You start with three guns and a chainsaw, and get the rest by beating enemies: about half of them are carrying something. Fit what you like from your bins, as often as you like, for nothing. **Test fire** lets you try it on targets that don't shoot back.

### Fight

You get three actions a turn. A move, a turn on the spot, a shot and a gadget take one each.

- **Red stripes** show what will be hit when you end your turn. Step off them, and enemies may hit each other.
- **Which way you face matters.** A hit from the front strikes your body, from either side the weapon on that side, and from behind your chassis.
- **Don't hang about.** On turn 3 a storm arrives behind you, and it gains on you every turn after.

### Bring it home

A run is four maps across one area, with a boss on the last. Between maps you salvage something useful, then repair and rebuild in a workshop.

If your mech is destroyed, you lose what was fitted to it, apart from the plain components that never run out. Everything in your bins is safe. You can drive home early from any workshop and keep the lot.

Every map you finish earns cores to spend in your garage, even if the run goes wrong. Clear an area to open the roads beyond it.

## Controls

In battle, **H** shows these in the game.

| To | Do this |
|---|---|
| Move | Click a lit tile |
| Choose which way to face | Hold and drag from the tile, or press **Q** and **E** |
| Aim a weapon | **1**, **2** or **3** |
| Use a gadget | **4**, **5** or **6** |
| Fire | Click |
| Stop aiming | Right-click or **Esc** |
| Take back a move | **Z** |
| End your turn | **Space** or **Enter** |
| Look around | Drag with the right button, or use the arrow keys or **WASD** |
| Zoom | Mouse wheel |
| Turn the view | Drag with the middle button, or press **V** |
| Go back to your mech | **C** |
| Sound off and on | **M** |

## Saving

The game saves after everything you do, so you can stop at any time. There's room for three games.

Your saves are here:

- **Windows:** `%APPDATA%\Godot\app_userdata\Shedload`
- **Linux:** `~/.local/share/godot/app_userdata/Shedload`
- **In a browser:** inside the browser, where nothing else can get at them. They can't be moved to the downloaded game.

A save you throw away isn't deleted. To get it back in the downloaded game, find its files in the `saves`, `saves_2` or `saves_3` folder and remove `.thrown-away-` and the number from the end of each name.

## Help

**It runs slowly.** Open **Settings** and choose **Low** under Picture.

**I want to try everything.** There's a separate garage with every road open and three of every component, and your own game isn't touched. To open it:

- **Windows:** make a shortcut to `Shedload.exe`, open its **Properties**, and add ` -- unlocked` to the end of **Target**.
- **Linux:** in a terminal, run `./Shedload-*-x86_64.AppImage unlocked`.
- **In a browser:** add `?unlocked` to the end of the address.

**Something's broken.** [Report it here](https://github.com/atari1632/Shedload/issues), and say which file you downloaded, or which browser you used.

---

Want to build the game or change it? See [docs/developing.md](docs/developing.md).
