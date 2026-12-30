# Decisions

Choices made while building, with the reason and how hard each is to undo. The ones most worth a look are marked **Check this**.

## Before the first playtest

| # | Decision | Reason | To undo |
|---|---|---|---|
| 1 | **Check this.** The strip runs from top left to bottom right | You see the mech's front and both weapons. The other way, you mostly see its back. Press V to compare | Easy until there's art: `Iso.down` in `game/app/battle/iso.gd` |
| 2 | **Check this.** Facing decides which part a hit lands on, and which weapon can answer | It makes where you put your armour matter, and gives every move a second question | Hard |
| 3 | A wrecked part isn't lost. It stops working until it's repaired | Permanent losses were too stiff in DeckGame's playtest | Easy |
| 4 | **Check this.** Enemies aim at tiles, not at the mech | Stepping away works, and enemies can be made to hit each other | Hard |
| 5 | Scripts are read once and become plain data. DeckGame runs its scripts during a fight | Automatic battles run on every core, so balance can be measured in seconds. See [ADR 0002](adr/0002-scripts-are-read-once.md) | Moderate |
| 6 | Sentry guns cover all four lanes, husk walkers swing at three tiles, and groups have three or four enemies | With smaller threats, a careful automatic player almost never lost any armour | Easy |
| 7 | A side with no working weapon can ram, for 1 damage and a shove | With both weapons wrecked, a Clear map couldn't be won | Easy |
| 8 | You can move, fire, then move again with what's left | Tried both ways with automatic players, before 6, and win rates hardly changed. This way allows more plans | Easy |
| 9 | The map generator never blocks the route, whatever the chassis | Being stuck because of what you chose at the garage would feel unfair | Moderate |
| 10 | Mechs can't be shoved into water. Enemies can, and are destroyed | Losing a run to one shove would be too harsh | Easy |
| 11 | Everything is drawn in code from boxes, at half size and shown doubled | It costs no PixelLab credits, and pictures of the same size can replace the boxes one by one | Easy |
| 12 | The colours are olive plate, amber for what you can act on, blue for where you can go and red for danger. Danger is striped as well | It suits chapter 1, and stripes can be told apart without seeing red | Easy |
| 13 | There's no sound yet | Planned with the art, in step 7 | |

| 14 | **Check this.** Over 1,200 battles with random mechs, a careful automatic player wins 93% and one that ignores threats wins 59%. The Warden is hardest for the second, at 35% | The careful one hardly loses any armour, and nearly all it doesn't win are battles it never finishes. So this may be too easy once you know what you're doing | Easy, in `game/content` |
