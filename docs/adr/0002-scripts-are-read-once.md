# Content is Luau, read once and turned into plain data

Each chassis, body, weapon, enemy and mission is a small Luau script, as in DeckGame. Unlike DeckGame, no script runs during a battle. The game reads each script once when it loads, checks it, and keeps the numbers and choices in Rust.

DeckGame's cards react to events in ways that are awkward to describe as data. A mech part is different: it's a set of numbers, a shape of attack, and a few named traits such as pushing or burning. The awkward part is geometry on the map, and that belongs in Rust.

## Considered options

- **Scripts that run in battle, as in DeckGame:** any part could do anything, but an automatic fight takes about four times as long, and content that holds a script can't be shared between processor cores.
- **Plain data files, such as TOML or JSON:** as fast, but with no sums, no shared values and no checker, and a second format to learn beside DeckGame's.

## Consequences

- Automatic battles run on every core at once.
- A new component, enemy or combination of traits needs only a script. A new kind of trait or attack shape needs Rust.
- If parts outgrow this, hooks can be added the way DeckGame does it, for those parts alone.
- Scripts still get no clock, files or chance of their own, and `luau-analyze` still checks them.
