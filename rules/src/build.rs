//! Putting things together: which components fit, what they come to, and a mech in pieces
//! on a bench.
//!
//! Whatever is on a bench always works. A place that's left empty is filled with something
//! plain, because there's always more of that.

use crate::components::{Component, Place, Size, Stat, Sums};
use crate::content::Content;
use crate::map::Drive;
use crate::parts::{Arc, Attack, Body, Chassis, Gadget, Kind, PARTS, Part, Rig, Shape, Side, Weapon};

/// Damage a cone loses for each tile further out, in percent, before anything changes it.
const FALLOFF: i32 = 25;
/// The furthest a cone can reach.
const WIDEST: i32 = 5;
/// The most that any armour takes off, in percent.
const MOST_RESIST: i32 = 75;
/// The most letters in a name that's painted on.
pub const LONGEST_NAME: usize = 24;
/// Words from its components in the name of a weapon.
const WORDS: usize = 3;

/// Something that can't be done, in words for the player.
type Done = Result<(), String>;

fn no<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

/// One part, put together.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Item {
    pub kind: Kind,
    /// Components by id, in the order of [`Place::ALL`], so the main one is first.
    pieces: Vec<String>,
    /// Painted on by the player, or empty.
    pub name: String,
}

impl Item {
    /// The main component with the plainest of everything else.
    pub fn new(content: &Content, main: &str) -> Result<Item, String> {
        Item::of(content, &[main])
    }

    /// From some of its components, with something plain in the other places. The main one
    /// comes first.
    pub fn of(content: &Content, pieces: &[&str]) -> Result<Item, String> {
        let first = pieces.first().and_then(|id| content.component(id)).ok_or("There's no such component.")?;
        if first.place != Place::main(first.place.kind()) {
            return no(format!("Nothing can be built around {}.", first.name));
        }
        let mut item = Item { kind: first.place.kind(), pieces: vec![first.id.clone()], name: String::new() };
        // An adapter goes on first, or what needs it wouldn't fit.
        let mut rest = Vec::new();
        for id in &pieces[1..] {
            rest.push(content.component(id).ok_or_else(|| format!("There's no {id}."))?);
        }
        rest.sort_by_key(|c| std::cmp::Reverse(c.place));
        for piece in rest {
            item.can_fit(content, piece)?;
            item.put(content, piece);
        }
        item.settle(content);
        Ok(item)
    }

    pub fn pieces(&self) -> &[String] {
        &self.pieces
    }

    /// Items are only ever made from the content's own ids.
    pub fn components<'a>(&'a self, content: &'a Content) -> impl Iterator<Item = &'a Component> {
        self.pieces.iter().map(|id| content.component(id).expect("a component that exists"))
    }

    pub fn main<'a>(&'a self, content: &'a Content) -> &'a Component {
        self.components(content).next().expect("there's always a main one")
    }

    pub fn at<'a>(&'a self, content: &'a Content, place: Place) -> Option<&'a Component> {
        self.components(content).find(|c| c.place == place)
    }

    pub fn size(&self, content: &Content) -> Size {
        self.main(content).size()
    }

    /// How much bigger or smaller one piece can be than the rest.
    fn give(&self, content: &Content) -> i32 {
        self.at(content, Place::Extra).map_or(0, |e| if e.tags.iter().any(|t| t == "sleeve") { -1 } else { i32::from(e.tags.iter().any(|t| t == "collar")) })
    }

    /// The piece that only fits because of an adapter.
    pub fn adapted<'a>(&'a self, content: &'a Content) -> Option<&'a Component> {
        let size = self.size(content);
        self.components(content).skip(1).find(|c| c.too_big(size) != 0)
    }

    /// Whether a component would go on it as it is now, or why not.
    pub fn can_fit(&self, content: &Content, piece: &Component) -> Done {
        let main = self.main(content);
        if piece.place == main.place {
            return Ok(());
        }
        if !main.takes.contains(&piece.place) {
            return no(format!("{} has no place for a {}.", main.name, piece.place.name().to_lowercase()));
        }
        if !piece.suits(main) {
            return no(format!("{} doesn't fit {}.", piece.name, main.name));
        }
        let gap = piece.too_big(main.size());
        if gap == 0 {
            return Ok(());
        }
        let (is, wants) = (piece.sizes.iter().map(|s| s.id()).collect::<Vec<_>>().join(" or "), main.size().id());
        if gap.abs() > 1 || gap != self.give(content) {
            let with = [(-1, "A Sleeve Adapter"), (1, "A Collar Adapter")].into_iter().find(|w| w.0 == gap);
            let help = with.map_or(String::new(), |w| format!(" {} would hold it.", w.1));
            return no(format!("{} is {is}, and this takes {wants}.{help}", piece.name));
        }
        match self.adapted(content) {
            Some(held) if held.place != piece.place => no(format!("The adapter is already holding the {}.", held.name)),
            _ => Ok(()),
        }
    }

    /// Puts a piece in its place, and gives back the one that was there.
    fn put(&mut self, content: &Content, piece: &Component) -> Option<String> {
        let old = self.pieces.iter().position(|id| content.component(id).is_some_and(|c| c.place == piece.place)).map(|at| self.pieces.remove(at));
        let at = self.components(content).take_while(|c| c.place < piece.place).count();
        self.pieces.insert(at, piece.id.clone());
        old
    }

    /// Takes off whatever doesn't fit, and fills the gaps with something plain. Gives back
    /// what came off.
    fn settle(&mut self, content: &Content) -> Vec<String> {
        let mut off = Vec::new();
        // The extra first, because it might be an adapter.
        for id in self.pieces[1..].iter().rev().cloned().collect::<Vec<_>>() {
            let piece = content.component(&id).expect("a component that exists");
            if self.can_fit(content, piece).is_err() {
                self.pieces.retain(|p| *p != id);
                off.push(id);
            }
        }
        for place in self.main(content).takes.clone() {
            if place.spare() || self.at(content, place).is_some() {
                continue;
            }
            let plain = content.components.iter().find(|c| c.place == place && c.plain && self.can_fit(content, c).is_ok());
            if let Some(plain) = plain {
                self.put(content, plain);
            }
        }
        off
    }

    /// Whether every place that needs something has it.
    pub fn whole(&self, content: &Content) -> bool {
        self.main(content).takes.iter().all(|p| p.spare() || self.at(content, *p).is_some())
    }

    // ---- What it comes to ----

    fn sums(&self, content: &Content) -> Sums {
        self.components(content).fold(Sums::default(), |mut all, c| {
            if c.place.gadget() {
                // The rest of what a gadget has is its own affair.
                for stat in [Stat::Weight, Stat::Armour, Stat::Draw] {
                    all.set(stat, all.get(stat) + c.adds.get(stat));
                }
            } else {
                all.add(&c.adds);
            }
            all
        })
    }

    /// What it does for every weapon on the mech.
    fn shared(&self, content: &Content) -> Sums {
        if self.kind == Kind::Body { self.sums(content).shared() } else { Sums::default() }
    }

    /// Whether there's somewhere on it for a roof gun.
    pub fn has_roof(&self, content: &Content) -> bool {
        self.main(content).tags.iter().any(|t| t == "roof")
    }

    /// What it's called, unless something else is painted on it. Plain pieces go without
    /// saying.
    pub fn plain_name(&self, content: &Content) -> String {
        let shown = [Place::Barrel, Place::Lens, Place::Nozzle, Place::Head, Place::Calibre, Place::Feed, Place::Load];
        let words = shown.iter().filter_map(|p| self.at(content, *p)).filter(|c| !c.plain).map(|c| c.word.as_str()).filter(|w| !w.is_empty());
        words.take(WORDS).chain([self.main(content).name.as_str()]).collect::<Vec<_>>().join(" ")
    }

    pub fn called(&self, content: &Content) -> String {
        if self.name.is_empty() { self.plain_name(content) } else { self.name.clone() }
    }

    /// Armour when it's as good as new.
    pub fn full(&self, content: &Content) -> i32 {
        self.sums(content).get(Stat::Armour).max(1)
    }

    pub fn chassis(&self, content: &Content) -> Chassis {
        let (main, sums) = (self.main(content), self.sums(content));
        Chassis {
            pieces: self.pieces.clone(),
            id: main.id.clone(),
            name: self.called(content),
            look: main.look.clone(),
            drive: main.drive.unwrap_or(Drive::Legs),
            speed: sums.get(Stat::Speed).max(1),
            capacity: sums.get(Stat::Carries).max(0),
            armour: self.full(content),
            grip: sums.get(Stat::Grip),
            floats: sums.get(Stat::Floats).clamp(0, 2),
            climbs: sums.has(Stat::Climbs),
            scrub: sums.has(Stat::Scrub),
            road: sums.get(Stat::Road).max(0),
            braced: sums.get(Stat::Braced).max(0),
            weight: sums.get(Stat::Weight).max(0),
            heat: sums.get(Stat::Idle).max(0),
            supply: sums.get(Stat::Supply).max(0),
            draw: sums.get(Stat::Draw).max(0),
            free_turns: sums.has(Stat::FreeTurns),
            spikes: sums.get(Stat::Spikes).max(0),
        }
    }

    pub fn body(&self, content: &Content) -> Body {
        let (main, sums) = (self.main(content), self.sums(content));
        Body {
            pieces: self.pieces.clone(),
            id: main.id.clone(),
            name: self.called(content),
            look: main.look.clone(),
            armour: self.full(content),
            cooling: sums.get(Stat::Cooling).max(0),
            heat_limit: sums.get(Stat::HeatLimit).max(10),
            supply: sums.get(Stat::Supply).max(0),
            weight: sums.get(Stat::Weight).max(0),
            cool_first: sums.has(Stat::CoolFirst),
            plate: sums.get(Stat::Plate).max(0),
            plating: sums.get(Stat::Plating).max(0),
            resist: [Stat::Ballistic, Stat::Explosive, Stat::Energy, Stat::Chemical].map(|s| sums.get(s).min(MOST_RESIST)),
            front: sums.get(Stat::Front).min(MOST_RESIST),
            rear: sums.get(Stat::Rear).min(MOST_RESIST),
            guards: sums.get(Stat::Guards).min(MOST_RESIST),
            draw: sums.get(Stat::Draw).max(0),
            heat: sums.get(Stat::Idle).max(0),
            mends: sums.get(Stat::Mends).max(0),
            zaps: sums.get(Stat::Zaps).max(0),
            caged: sums.has(Stat::Caged),
            insulated: sums.has(Stat::Insulated),
            unseen: sums.get(Stat::Unseen),
            magnet: sums.get(Stat::Magnet).max(0),
            last_stand: sums.has(Stat::LastStand),
            thrift: sums.get(Stat::Thrift).clamp(0, 90),
            roof: self.has_roof(content),
            gadgets: Place::GADGETS.map(|p| self.at(content, p).and_then(gadget)),
        }
    }

    /// The weapon by itself, whatever it's on.
    pub fn weapon(&self, content: &Content) -> Weapon {
        self.weapon_on(content, &Sums::default())
    }

    fn weapon_on(&self, content: &Content, shared: &Sums) -> Weapon {
        let mut sums = self.sums(content);
        sums.add(shared);
        let (mut shape, mut kind, mut arc) = Default::default();
        // The last to say anything has its way.
        for c in self.components(content) {
            shape = c.shape.unwrap_or(shape);
            kind = c.kind.unwrap_or(kind);
            arc = c.arc.unwrap_or(arc);
        }
        let n = |stat| sums.get(stat);
        let least = |stat| sums.get(stat).max(0);
        let if_shape = |shapes: &[Shape], n: i32| if shapes.contains(&shape) { n } else { 0 };
        let straight = [Shape::Line, Shape::Cross];
        let damage = (n(Stat::Damage) * (100 + n(Stat::Power)).max(10) / 100).max(1);
        let (uses, near) = (1 + least(Stat::Barrels), if_shape(&[Shape::Lob], least(Stat::Near)));
        let rounds = n(Stat::Rounds).max(1) * uses;
        let reach = match shape {
            Shape::Next | Shape::Sweep => 1,
            Shape::Cone => n(Stat::Reach).clamp(1, WIDEST),
            _ => n(Stat::Reach).max(near + 1),
        };
        let attack = Attack {
            shape,
            kind,
            damage,
            rounds,
            reach,
            near,
            falloff: if_shape(&[Shape::Cone], damage * (FALLOFF + n(Stat::Falloff)).max(0) / 100),
            splash: if_shape(&[Shape::Lob, Shape::Line, Shape::Corner], damage * least(Stat::Splash) / 100),
            push: least(Stat::Push),
            pull: if_shape(&[Shape::Line], least(Stat::Pull)),
            through: if_shape(&straight, least(Stat::Through)),
            chain: if_shape(&[Shape::Next, Shape::Line, Shape::Corner, Shape::Beam, Shape::Lob], least(Stat::Chain)),
            pierce: n(Stat::Pierce),
            bayonet: least(Stat::Bayonet),
            acid: least(Stat::Acid),
            fire: least(Stat::Fire),
            pool: least(Stat::Pool),
            smoke: least(Stat::Smoke),
            mark: least(Stat::Mark),
            mines: sums.has(Stat::Mines),
            split: sums.has(Stat::Split) && matches!(shape, Shape::Line | Shape::Beam),
            above: sums.has(Stat::Above),
            shock: sums.has(Stat::Shock),
            slow: sums.has(Stat::Slow),
            sees: sums.has(Stat::Sees),
            quiet: sums.has(Stat::Quiet),
            calls: self.components(content).find_map(|c| c.calls),
            ..Attack::default()
        };
        let endless = sums.has(Stat::Endless);
        Weapon {
            id: self.pieces[0].clone(),
            name: self.called(content),
            attack,
            arc,
            holds: if endless { 0 } else { (n(Stat::Holds) * (100 + n(Stat::Ammo)) / 100).max(uses) },
            uses,
            reload: if endless { 0 } else { least(Stat::Reload) },
            pulls: 1 + least(Stat::Pulls),
            heat: (n(Stat::Heat) * rounds).max(0) * (100 + n(Stat::Warmth)).max(0) / 100,
            cool_first: sums.has(Stat::CoolFirst),
            recoil: least(Stat::Recoil),
            settles: sums.has(Stat::Settles) && !sums.has(Stat::Steady),
            draw: least(Stat::Draw),
            weight: least(Stat::Weight),
            armour: self.full(content),
            scrap: least(Stat::Scrap),
            pieces: self.pieces.clone(),
        }
    }
}

fn gadget(c: &Component) -> Option<Gadget> {
    let n = |stat| c.adds.get(stat).max(0);
    Some(Gadget { id: c.id.clone(), name: c.name.clone(), trick: c.does?, power: n(Stat::Damage), reach: n(Stat::Reach), heat: n(Stat::Heat), wait: n(Stat::Reload) })
}

/// A mech in pieces: what's fitted, how damaged it is, and what's lying beside it.
#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Bench {
    /// In the order of [`Part::ALL`]. The chassis and body are always there.
    items: [Option<Item>; PARTS],
    /// Armour lost from each. It stays with the part, whatever is swapped on it.
    pub damage: [i32; PARTS],
    pub wrecked: [bool; PARTS],
    /// Components that aren't fitted, by id, in order. Plain ones are never in here,
    /// because there are always more.
    pub bins: Vec<String>,
}

/// One thing done to a mech at a bench. All of them are free, and can be undone by hand.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Tinker {
    /// Puts a component in its place on a part.
    Fit { part: Part, piece: String },
    /// Takes one off, and puts back something plain.
    Drop { part: Part, place: Place },
    /// Takes a whole weapon off.
    Strip { part: Part },
    /// Swaps the arms over.
    Swap,
    /// Paints a name on. An empty one takes it off again.
    Name { part: Part, name: String },
}

impl Bench {
    /// A mech from the pieces of each part, main ones first. An empty list leaves a
    /// weapon off.
    pub fn new(content: &Content, chassis: &[&str], body: &[&str], weapons: [&[&str]; 3]) -> Result<Bench, String> {
        let weapon = |pieces: &[&str]| if pieces.is_empty() { Ok(None) } else { Item::of(content, pieces).map(Some) };
        let [left, right, roof] = weapons;
        let items = [Some(Item::of(content, body)?), Some(Item::of(content, chassis)?), weapon(left)?, weapon(right)?, weapon(roof)?];
        if Part::ALL.iter().any(|p| items[*p as usize].as_ref().is_some_and(|i| i.kind != p.kind())) {
            return no("Those don't go there.");
        }
        let bench = Bench { items, damage: [0; PARTS], wrecked: [false; PARTS], bins: Vec::new() };
        if let Some(gun) = bench.item(Part::Roof) {
            bench.roof_takes(content, gun.main(content))?;
        }
        Ok(bench)
    }

    /// The mech, without what's in the bins.
    pub fn bare(&self) -> Bench {
        Bench { bins: Vec::new(), ..self.clone() }
    }

    pub fn item(&self, part: Part) -> Option<&Item> {
        self.items[part as usize].as_ref()
    }

    pub(crate) fn replace(&mut self, part: Part, item: Option<Item>) {
        self.items[part as usize] = item;
    }

    /// Whether a type of weapon could go on the roof, or why not.
    fn roof_takes(&self, content: &Content, main: &Component) -> Done {
        if !self.item(Part::Body).is_some_and(|b| b.has_roof(content)) {
            return no("This body has nowhere for a roof gun.");
        }
        if main.size() != Size::Light { no("Only something light goes on the roof.") } else { Ok(()) }
    }

    /// Takes off a roof gun that has nowhere to go any more.
    pub(crate) fn check_roof(&mut self, content: &Content) {
        if self.item(Part::Roof).is_some_and(|gun| self.roof_takes(content, gun.main(content)).is_err()) {
            let gun = self.items[Part::Roof as usize].take().expect("there is one");
            gun.pieces.iter().for_each(|id| self.give(content, id));
        }
    }

    pub fn rig(&self, content: &Content) -> Rig {
        let shared = self.item(Part::Body).map_or(Sums::default(), |b| b.shared(content));
        let weapon = |side: Side| {
            let made = self.item(side.part())?.weapon_on(content, &shared);
            // Nothing is in a roof gun's way.
            Some(if side == Side::Roof { Weapon { arc: Arc::Every, ..made } } else { made })
        };
        Rig {
            chassis: self.items[Part::Chassis as usize].as_ref().expect("always there").chassis(content),
            body: self.items[Part::Body as usize].as_ref().expect("always there").body(content),
            weapons: Side::ALL.map(weapon),
        }
    }

    /// Armour when it's as good as new.
    pub fn full(&self, content: &Content, part: Part) -> i32 {
        self.item(part).map_or(0, |i| i.full(content))
    }

    /// Armour left on one part. Only being wrecked takes the last of it.
    pub fn left(&self, content: &Content, part: Part) -> i32 {
        let full = self.full(content, part);
        if full == 0 || self.wrecked[part as usize] { 0 } else { (full - self.damage[part as usize]).max(1) }
    }

    /// Armour left on each part, in the order of [`Part::ALL`].
    pub fn armour(&self, content: &Content) -> [i32; PARTS] {
        Part::ALL.map(|p| self.left(content, p))
    }

    /// Notes what a battle did to it.
    pub(crate) fn take_damage(&mut self, content: &Content, left: [i32; PARTS]) {
        for part in Part::ALL {
            let at = part as usize;
            if self.items[at].is_none() {
                continue;
            }
            self.wrecked[at] = left[at] <= 0;
            self.damage[at] = (self.full(content, part) - left[at]).max(0);
        }
    }

    // ---- The bins ----

    pub fn give(&mut self, content: &Content, id: &str) {
        if content.component(id).is_some_and(|c| !c.plain) {
            let at = self.bins.partition_point(|b| b.as_str() <= id);
            self.bins.insert(at, id.into());
        }
    }

    /// How many of a component aren't fitted, or `None` if there's no end of them.
    pub fn spare(&self, content: &Content, id: &str) -> Option<usize> {
        if content.component(id).is_some_and(|c| c.plain) { None } else { Some(self.bins.iter().filter(|b| *b == id).count()) }
    }

    /// The plain components that go on nothing that's here, fitted or not, even with an adapter
    /// that's here too. There's no end of those either, but they're no use yet.
    pub fn no_use<'a>(&self, content: &'a Content) -> Vec<&'a Component> {
        let fitted = |c: &Component| self.items.iter().flatten().any(|i| i.pieces.contains(&c.id));
        let here: Vec<&Component> = content.components.iter().filter(|c| c.plain || self.bins.contains(&c.id) || fitted(c)).collect();
        let held = |tag: &str| here.iter().any(|c| c.tags.iter().any(|t| t == tag));
        let (sleeve, collar) = (held("sleeve"), held("collar"));
        let goes = |piece: &Component, main: &Component| {
            piece.suits(main)
                && match piece.too_big(main.size()) {
                    0 => true,
                    -1 => sleeve,
                    1 => collar,
                    _ => false,
                }
        };
        let main = |c: &Component| c.place == Place::main(c.place.kind());
        here.iter().copied().filter(|c| c.plain && !main(c) && !here.iter().any(|m| goes(c, m))).collect()
    }

    fn take(&mut self, content: &Content, id: &str) -> Done {
        if self.spare(content, id).is_none() {
            return Ok(());
        }
        let at = self.bins.iter().position(|b| b == id).ok_or("There isn't one in the bins.")?;
        self.bins.remove(at);
        Ok(())
    }

    /// Everything on the mech and in the bins that isn't plain.
    pub fn everything(&self, content: &Content) -> Vec<String> {
        let on = self.items.iter().flatten().flat_map(|i| &i.pieces);
        let mut all: Vec<String> = on.filter(|id| content.component(id).is_some_and(|c| !c.plain)).chain(&self.bins).cloned().collect();
        all.sort();
        all
    }

    /// Builds another mech out of what's here. Whatever is missing, something plain does.
    pub fn follow(&mut self, content: &Content, plan: &Bench) {
        let all = self.everything(content);
        self.remake(content, plan, all);
    }

    /// Builds a mech out of these components and no others.
    pub(crate) fn remake(&mut self, content: &Content, plan: &Bench, mut all: Vec<String>) {
        all.sort();
        self.bins = all;
        for part in Part::ALL {
            let made = plan.item(part).map(|wanted| {
                let mut made = Item { kind: wanted.kind, pieces: Vec::new(), name: wanted.name.clone() };
                for id in &wanted.pieces {
                    if self.take(content, id).is_ok() {
                        made.pieces.push(id.clone());
                    } else if made.pieces.is_empty() {
                        // Without its main piece, the nearest there is to it.
                        let main = content.component(id);
                        let near = |c: &&Component| main.is_some_and(|m| c.place == m.place && c.plain && c.size() == m.size());
                        let any = |c: &&Component| c.plain && c.place == Place::main(wanted.kind);
                        let plain = content.components.iter().find(near).or(content.components.iter().find(any)).expect("something plain");
                        made.pieces.push(plain.id.clone());
                    }
                }
                let off = made.settle(content);
                off.iter().for_each(|id| self.give(content, id));
                made
            });
            self.items[part as usize] = made;
        }
        self.check_roof(content);
    }

    /// Whether one of the bins' pieces would go on a part, or why not.
    pub fn can_fit(&self, content: &Content, part: Part, piece: &Component) -> Done {
        if piece.place.kind() != part.kind() {
            return no("That goes somewhere else.");
        }
        if part == Part::Roof && piece.place == Place::Type {
            self.roof_takes(content, piece)?;
        }
        let Some(item) = self.item(part) else {
            return if piece.place == Place::Type { Ok(()) } else { no("Choose a type of weapon first.") };
        };
        item.can_fit(content, piece)
    }

    pub fn tinker(&mut self, content: &Content, what: &Tinker) -> Done {
        const BARE: &str = "There's nothing there.";
        match what {
            Tinker::Fit { part, piece } => {
                let new = content.component(piece).ok_or("There's no such component.")?;
                self.can_fit(content, *part, new)?;
                self.take(content, piece)?;
                let at = *part as usize;
                let Some(item) = &mut self.items[at] else {
                    self.items[at] = Some(Item::new(content, piece)?);
                    return Ok(());
                };
                let mut off: Vec<String> = item.put(content, new).into_iter().collect();
                off.extend(item.settle(content));
                off.iter().for_each(|id| self.give(content, id));
                self.check_roof(content);
            }
            Tinker::Drop { part, place } => {
                let item = self.items[*part as usize].as_mut().ok_or(BARE)?;
                if *place == Place::main(part.kind()) {
                    return no("Everything else is built around it. Put another in its place.");
                }
                let old = item.at(content, *place).ok_or(BARE)?;
                if old.plain && !place.spare() {
                    return no("That's as plain as it comes.");
                }
                let old = old.id.clone();
                item.pieces.retain(|p| *p != old);
                let mut off = item.settle(content);
                off.push(old);
                off.iter().for_each(|id| self.give(content, id));
            }
            Tinker::Strip { part } => {
                if part.kind() != Kind::Weapon {
                    return no("The mech can't stand without it.");
                }
                let old = self.items[*part as usize].take().ok_or(BARE)?;
                old.pieces.iter().for_each(|id| self.give(content, id));
            }
            Tinker::Swap => {
                let (left, right) = (Part::Left as usize, Part::Right as usize);
                self.items.swap(left, right);
                self.damage.swap(left, right);
                self.wrecked.swap(left, right);
            }
            Tinker::Name { part, name } => self.items[*part as usize].as_mut().ok_or(BARE)?.name = tidy(name),
        }
        Ok(())
    }
}

/// A name with nothing odd in it.
pub(crate) fn tidy(name: &str) -> String {
    name.trim().chars().filter(|c| !c.is_control()).take(LONGEST_NAME).collect::<String>().trim_end().into()
}

/// One from a list of its pieces, for loading. Anything that no longer exists or fits is
/// left out.
pub(crate) fn mended(content: &Content, kind: Kind, pieces: &[&str], name: &str) -> Option<Item> {
    let mut found: Vec<&Component> = pieces.iter().filter_map(|id| content.component(id)).filter(|c| c.place.kind() == kind).collect();
    found.sort_by_key(|c| c.place);
    found.dedup_by_key(|c| c.place);
    if found.first()?.place != Place::main(kind) {
        return None;
    }
    let pieces = found.iter().map(|c| c.id.clone()).collect();
    let mut item = Item { kind, pieces, name: tidy(name) };
    item.settle(content);
    Some(item)
}

/// Any mech at all, for trying out what the rules allow.
pub fn any_mech(content: &Content, luck: &mut crate::Rng) -> Bench {
    some_mech(content, luck, &|_| true)
}

/// A mech that somebody else put together from whatever they found. Nothing rare, and
/// nothing that an enemy wouldn't know how to use.
pub(crate) fn rival_mech(content: &Content, luck: &mut crate::Rng) -> Bench {
    use crate::parts::Shape;
    let odd = |c: &Component| c.rare || c.calls.is_some() || c.shape.is_some_and(|s| s == Shape::Corner) || c.adds.has(Stat::Mines);
    some_mech(content, luck, &|c| !odd(c))
}

fn some_mech(content: &Content, luck: &mut crate::Rng, may: &dyn Fn(&Component) -> bool) -> Bench {
    let any_item = |content: &Content, luck: &mut crate::Rng, kind, main| some_item(content, luck, kind, main, may);
    let parts = [Kind::Chassis, Kind::Body, Kind::Weapon, Kind::Weapon].map(|kind| any_item(content, luck, kind, None));
    let [chassis, body, left, right] = parts.each_ref().map(|w| w.iter().map(String::as_str).collect::<Vec<_>>());
    let mut made = Bench::new(content, &chassis, &body, [&left, &right, &[]]).expect("everything was tried first");
    if made.item(Part::Body).is_some_and(|b| b.has_roof(content)) && luck.below(4) > 0 {
        let light: Vec<&Component> = content.parts(Place::Type).filter(|c| c.size() == Size::Light && may(c)).collect();
        let main = light[luck.below(light.len())].id.clone();
        let gun = any_item(content, luck, Kind::Weapon, Some(&main));
        made.items[Part::Roof as usize] = Some(Item::of(content, &gun.iter().map(String::as_str).collect::<Vec<_>>()).expect("everything was tried first"));
    }
    made
}

/// The pieces of any part of one kind, or of any with this main one.
pub fn any_item(content: &Content, luck: &mut crate::Rng, kind: Kind, main: Option<&str>) -> Vec<String> {
    some_item(content, luck, kind, main, &|_| true)
}

fn some_item(content: &Content, luck: &mut crate::Rng, kind: Kind, main: Option<&str>, may: &dyn Fn(&Component) -> bool) -> Vec<String> {
    let mains: Vec<&Component> = content.parts(Place::main(kind)).filter(|c| may(c)).collect();
    let main = main.map_or_else(|| mains[luck.below(mains.len())].id.clone(), String::from);
    let mut item = Item::new(content, &main).expect("a main one");
    // The extra first, in case it's an adapter.
    for place in item.main(content).takes.clone().into_iter().rev() {
        let mut fits: Vec<&Component> = content.parts(place).filter(|c| may(c) && item.can_fit(content, c).is_ok()).collect();
        // An adapter is only worth having for what needs it.
        if place != Place::Extra && luck.below(2) == 0 && fits.iter().any(|c| c.too_big(item.size(content)) != 0) {
            fits.retain(|c| c.too_big(item.size(content)) != 0);
        }
        if !fits.is_empty() && !(place.spare() && luck.below(4) == 0) {
            let new = fits[luck.below(fits.len())];
            item.put(content, new);
        }
    }
    item.pieces
}

#[cfg(test)]
#[path = "build_tests.rs"]
mod tests;
