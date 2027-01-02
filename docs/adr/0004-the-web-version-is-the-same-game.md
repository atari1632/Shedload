# The web version is the same game, with three things swapped

Shedload also runs in a browser, from the same project. Nothing was rewritten for it. `package-web.sh` makes a folder of plain files that any web server can hand out, and GitHub Pages does.

Browsers can't take three things that the desktop game relies on:

| On a desktop | In a browser | Why |
|---|---|---|
| Luau reads the scripts when the game starts | They're read when the game is packed, and go in as one text file, `content.baked` | Luau is C++ that throws exceptions, and we found nobody who has that working inside a Godot extension for browsers |
| Godot's Mobile renderer | Its Compatibility renderer | It's the only one browsers have |
| Loading in the background | One model a frame, behind the menu | Background work needs two headers that GitHub Pages can't send |

[ADR 0002](0002-scripts-are-read-once.md) is what makes the first one cheap. No script ever runs in a battle, so it doesn't matter when they're read. A test checks that the text gives exactly the same content as the scripts.

## Making the two renderers agree

The picture should be good in a browser, and a desktop should look exactly as it did. So every difference is behind `Picture.plain()` in GDScript, or `CURRENT_RENDERER` in a shader.

- **Colours.** The Mobile renderer gives shaders colours as amounts of light. Compatibility gives them as they're written, and converts only the result. Every mix in our shaders came out wrong: the tiles you can reach hardly showed on dark ground. Shaders call `to_light` and `from_light` from `light.gdshaderinc`, which do nothing on a desktop. **Any new shader has to do the same.**
- **The sun.** Compatibility adds a light with shadows to a picture that's ready for the screen, where it counts for far more. `Daylight.shine` weakens it to match.
- **The sky.** Compatibility takes no notice of how strong its light should be. `Daylight.soften` goes round that.
- **Values of their own.** A browser has room for 256 things with their own tint or fade, and the first area alone has more. Things past that vanished. There, whatever is in the same state shares a material: see `Paints.shaded`.

With that, all ten areas are within 4% of the desktop's brightness.

## Considered options

- **Godot's threads in a browser**, with a script that adds the missing headers: models would load sooner, but the script has to reload the page on the first visit, and some browsers refuse it.
- **Rewriting the scripts as data**, for every version: there would be one way to read them instead of two, but sums and shared values are why they're scripts.
- **Building Godot ourselves**, with the rules and Luau inside it: it would work, but every new Godot would be a day's work.

## Consequences

- The download is about 100 MB, and the models are most of it.
- It needs a nightly Rust, a fixed Emscripten and, for now, a patch to godot-rust.
- Saves stay in the browser they were made in. A browser says nothing when it throws them away.
- Phones are turned away. The game needs a mouse that can point without pressing.
