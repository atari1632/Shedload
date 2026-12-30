//! What everything is put together from. Each component goes in one place, fits some
//! sizes and types, and adds to a list of numbers. All of it is read from the scripts in
//! `game/content/components`.

use crate::map::Drive;
use crate::parts::{Arc, Damage, Kind, Shape, Trick};

/// The three sizes a weapon comes in. A weapon's type sets it, and the rest must match.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Size {
    Light,
    Medium,
    Heavy,
}

impl Size {
    pub const ALL: [Size; 3] = [Size::Light, Size::Medium, Size::Heavy];

    pub fn id(self) -> &'static str {
        ["light", "medium", "heavy"][self as usize]
    }
}

/// Where a component goes. The first of each kind is the main one, and decides what else
/// there's room for.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Place {
    Type,
    Load,
    Barrel,
    Lens,
    Nozzle,
    Head,
    Calibre,
    Feed,
    Mount,
    Extra,
    Chassis,
    Tread,
    Engine,
    Springs,
    Body,
    Plating,
    Layer,
    Cooling,
    Power,
    System,
    Nose,
    Back,
    Belly,
}

impl Place {
    /// In the order they're put together, so a barrel has the last word over a load on
    /// how a weapon reaches.
    pub const ALL: [Place; 23] = [
        Place::Type,
        Place::Load,
        Place::Barrel,
        Place::Lens,
        Place::Nozzle,
        Place::Head,
        Place::Calibre,
        Place::Feed,
        Place::Mount,
        Place::Extra,
        Place::Chassis,
        Place::Tread,
        Place::Engine,
        Place::Springs,
        Place::Body,
        Place::Plating,
        Place::Layer,
        Place::Cooling,
        Place::Power,
        Place::System,
        Place::Nose,
        Place::Back,
        Place::Belly,
    ];
    /// Where gadgets go.
    pub const GADGETS: [Place; crate::parts::GADGETS] = [Place::Nose, Place::Back, Place::Belly];

    pub fn id(self) -> &'static str {
        [
            "type", "load", "barrel", "lens", "nozzle", "head", "calibre", "feed", "mount", "extra", "chassis", "tread", "engine", "springs", "body",
            "plating", "layer", "cooling", "power", "system", "nose", "back", "belly",
        ][self as usize]
    }

    pub fn find(id: &str) -> Option<Place> {
        Place::ALL.into_iter().find(|p| p.id() == id)
    }

    pub fn name(self) -> &'static str {
        [
            "Type", "Load", "Barrel", "Lens", "Nozzle", "Head", "Calibre", "Feed", "Mount", "Extra", "Frame", "Tread", "Engine", "Springs", "Frame",
            "Plating", "Layer", "Cooling", "Power", "System", "Nose", "Back", "Belly",
        ][self as usize]
    }

    /// The kind of part it belongs to.
    pub fn kind(self) -> Kind {
        match self {
            Place::Chassis | Place::Tread | Place::Engine | Place::Springs => Kind::Chassis,
            _ if self >= Place::Body => Kind::Body,
            _ => Kind::Weapon,
        }
    }

    /// The place that everything else on a kind of part is fitted around.
    pub fn main(kind: Kind) -> Place {
        match kind {
            Kind::Chassis => Place::Chassis,
            Kind::Body => Place::Body,
            Kind::Weapon => Place::Type,
        }
    }

    pub fn gadget(self) -> bool {
        Place::GADGETS.contains(&self)
    }

    /// Whether it can be left empty.
    pub fn spare(self) -> bool {
        self.gadget() || matches!(self, Place::Extra | Place::Layer | Place::System)
    }
}

/// Whether more of something helps.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Good {
    More,
    Less,
    /// Depends on what you want it for.
    Either,
}

macro_rules! stats {
    ($($stat:ident $id:literal $name:literal $good:ident $unit:literal,)*) => {
        /// One of the numbers that a component adds to. A yes or no is 1 or 0.
        #[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
        pub enum Stat { $($stat,)* }

        impl Stat {
            pub const ALL: [Stat; [$(Stat::$stat),*].len()] = [$(Stat::$stat),*];

            pub fn id(self) -> &'static str {
                [$($id),*][self as usize]
            }

            /// What the player calls it.
            pub fn name(self) -> &'static str {
                [$($name),*][self as usize]
            }

            pub fn good(self) -> Good {
                [$(Good::$good),*][self as usize]
            }

            /// `%` for a percentage, `!` for a yes or no, or nothing for a plain number.
            pub fn unit(self) -> &'static str {
                [$($unit),*][self as usize]
            }
        }
    };
}

stats! {
    // Weapons.
    Damage "damage" "Damage a round" More "",
    Power "power" "Damage" More "%",
    Rounds "rounds" "Rounds a shot" More "",
    Barrels "barrels" "Extra barrels" Either "",
    Pulls "pulls" "Extra shots a turn" More "",
    Holds "holds" "Holds" More "",
    Ammo "ammo" "Room for ammo" More "%",
    Endless "endless" "Never reloads" More "!",
    Reload "reload" "Turns to reload" Less "",
    Heat "heat" "Heat a round" Less "",
    Warmth "warmth" "Heat" Less "%",
    CoolFirst "cool_first" "First shot each turn adds no heat" More "!",
    Reach "reach" "Reach" More "",
    Near "near" "Closest it can land" Less "",
    Splash "splash" "Blast beside it" More "%",
    Falloff "falloff" "Lost for each tile out" Less "%",
    Push "push" "Shoves" Either "",
    Pull "pull" "Drags" More "",
    Through "through" "Goes through" More "",
    Chain "chain" "Jumps to" More "",
    Split "split" "Fires to both sides too" More "!",
    Pierce "pierce" "Ignores plating" More "",
    Above "above" "Comes down from above" More "!",
    Acid "acid" "Acid" More "",
    Fire "fire" "Leaves flames, turns" More "",
    Pool "pool" "Leaves acid, turns" More "",
    Smoke "smoke" "Leaves smoke, turns" More "",
    Mines "mines" "Lays a mine" Either "!",
    Shock "shock" "Stops it moving" More "!",
    Slow "slow" "Halves its moves" More "!",
    Mark "mark" "Next hits this turn do more" More "%",
    Bayonet "bayonet" "Extra damage next to you" More "",
    Sees "sees" "Fires through smoke" More "!",
    Quiet "quiet" "Doesn't wake what it hits" More "!",
    Recoil "recoil" "Kicks you back" Either "",
    Settles "settles" "Can't fire after moving" Less "!",
    Steady "steady" "Fires after moving" More "!",
    Draw "draw" "Power it draws" Less "",
    Scrap "scrap" "Scrap for each kill" More "",
    // Everything.
    Weight "weight" "Weight" Less "",
    Armour "armour" "Armour" More "",
    // Chassis.
    Speed "speed" "Moves" More "",
    Carries "carries" "Carries" More "",
    Grip "grip" "Grip" More "",
    Floats "floats" "Floats" More "",
    Climbs "climbs" "Climbs ledges" More "!",
    Scrub "scrub" "Goes through scrub" More "!",
    Road "road" "Moves from a road" More "",
    Braced "braced" "Shoved less far, tiles" More "",
    Spikes "spikes" "Damage to what it passes" More "",
    FreeTurns "free_turns" "Turns for nothing" More "!",
    // Bodies.
    Cooling "cooling" "Cools a turn" More "",
    HeatLimit "heat_limit" "Heat limit" More "",
    Idle "idle" "Heat it makes a turn" Less "",
    Supply "supply" "Power it gives" More "",
    Plate "plate" "Taken off the first hit each turn" More "",
    Plating "plating" "Taken off every round" More "",
    Ballistic "ballistic" "Against ballistic" More "%",
    Explosive "explosive" "Against explosive" More "%",
    Energy "energy" "Against energy" More "%",
    Chemical "chemical" "Against chemical" More "%",
    Front "front" "Against hits from ahead" More "%",
    Rear "rear" "Against hits from behind" More "%",
    Guards "guards" "Against hits on weapons" More "%",
    Mends "mends" "Mends the body a turn" More "",
    Zaps "zaps" "Shocks who hits it up close" More "",
    Caged "caged" "Bumps and falls don't hurt" More "!",
    Insulated "insulated" "Can't be stopped or slowed" More "!",
    Unseen "unseen" "Closer before they wake, tiles" More "",
    Magnet "magnet" "Picks things up further off" More "",
    LastStand "last_stand" "Survives once" More "!",
    Thrift "thrift" "Off the cost of repairs" More "%",
}

impl Stat {
    pub fn find(id: &str) -> Option<Stat> {
        Stat::ALL.into_iter().find(|s| s.id() == id)
    }
}

/// What a body does for every weapon on it, just as if it were on each of them.
pub const SHARED: [Stat; 10] =
    [Stat::Power, Stat::Ammo, Stat::Reach, Stat::Sees, Stat::Reload, Stat::Mark, Stat::Warmth, Stat::Recoil, Stat::Steady, Stat::Quiet];

/// Something for every [`Stat`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Sums([i32; Stat::ALL.len()]);

impl Default for Sums {
    fn default() -> Self {
        Sums([0; Stat::ALL.len()])
    }
}

impl Sums {
    pub fn get(&self, stat: Stat) -> i32 {
        self.0[stat as usize]
    }

    pub fn has(&self, stat: Stat) -> bool {
        self.get(stat) > 0
    }

    /// Only what one part does for the rest of the mech.
    pub(crate) fn shared(&self) -> Sums {
        let mut some = Sums::default();
        for stat in SHARED {
            some.set(stat, self.get(stat));
        }
        some
    }

    pub(crate) fn set(&mut self, stat: Stat, n: i32) {
        self.0[stat as usize] = n;
    }

    pub(crate) fn add(&mut self, more: &Sums) {
        self.0.iter_mut().zip(more.0).for_each(|(a, b)| *a += b);
    }

    /// Every stat that isn't 0.
    pub fn each(&self) -> impl Iterator<Item = (Stat, i32)> + '_ {
        Stat::ALL.into_iter().map(|s| (s, self.get(s))).filter(|(_, n)| *n != 0)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Component {
    pub id: String,
    pub name: String,
    pub text: String,
    pub place: Place,
    /// The sizes it fits. For a main one, the size it is.
    pub sizes: Vec<Size>,
    /// It fits any main one with one of these tags. Empty for all of them.
    pub fits: Vec<String>,
    /// For a main one: what it counts as, and the other places it has.
    pub tags: Vec<String>,
    pub takes: Vec<Place>,
    /// What it adds to the name of whatever it's on.
    pub word: String,
    /// The picture it uses on a mech.
    pub look: String,
    /// There's always another one of these.
    pub plain: bool,
    /// Never for sale. Now and then, an enemy has one on it.
    pub rare: bool,
    /// What it costs in a workshop, in scrap.
    pub price: i32,
    pub adds: Sums,
    /// Who a weapon fires, by their place in [`crate::Content::foes`].
    pub calls: Option<u8>,
    pub shape: Option<Shape>,
    pub kind: Option<Damage>,
    pub arc: Option<Arc>,
    /// For a chassis.
    pub drive: Option<Drive>,
    /// For a gadget.
    pub does: Option<Trick>,
}

impl Component {
    pub fn size(&self) -> Size {
        self.sizes.first().copied().unwrap_or(Size::Medium)
    }

    /// How many sizes too big it is for something, or too small if it's below 0.
    pub fn too_big(&self, size: Size) -> i32 {
        let gaps = self.sizes.iter().map(|s| *s as i32 - size as i32);
        gaps.min_by_key(|g| g.abs()).unwrap_or(0)
    }

    /// Whether it goes on this main one, whatever its size.
    pub fn suits(&self, main: &Component) -> bool {
        main.takes.contains(&self.place) && (self.fits.is_empty() || self.fits.iter().any(|f| main.tags.contains(f)))
    }
}
