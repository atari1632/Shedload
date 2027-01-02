//! Everything read from `game/content`, and the reading of it.

#[cfg(feature = "luau")]
use std::path::Path;

use crate::build::Bench;
use crate::components::{Component, Place, Size, Stat, Sums};
use crate::battle::SIGHT;
use crate::map::Drive;
use crate::parts::{Arc, Area, Attack, Class, Damage, Foe, Goal, Land, Mission, Nature, Shape, Trick, Twist};
#[cfg(feature = "luau")]
use crate::script::Sandbox;
use crate::table::{MAKERS, Table, amount, amount_or_none, change, choice, choices, maybe, need, only, pick, wrong};
#[cfg(feature = "luau")]
use crate::table::bake;
use crate::table::unbake;

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Content {
    pub components: Vec<Component>,
    pub foes: Vec<Foe>,
    pub missions: Vec<Mission>,
    pub areas: Vec<Area>,
    /// The ids of what's in the bins of a new garage.
    pub starters: Vec<String>,
    /// The missions and roads of each area by name, while there's still something to load.
    plans: Vec<Plan>,
}

/// What an area says about things that are loaded after it.
#[derive(Clone, Debug, PartialEq, Eq)]
struct Plan {
    area: String,
    maps: Vec<String>,
    from: Vec<String>,
}

const ATTACK: [&str; 23] = [
    "shape", "kind", "damage", "rounds", "reach", "near", "falloff", "splash", "push", "pull", "through", "pierce", "acid", "fire", "pool", "smoke",
    "shock", "slow", "above", "mines", "web", "tether", "sees",
];
/// What a component has besides its stats.
const COMPONENT: [&str; 17] =
    ["name", "text", "sizes", "fits", "tags", "takes", "word", "look", "plain", "rare", "calls", "price", "shape", "kind", "arc", "drive", "does"];
const SIZES: [(&str, Size); 3] = [("light", Size::Light), ("medium", Size::Medium), ("heavy", Size::Heavy)];
const ARCS: [(&str, Arc); 4] = [("ahead", Arc::Ahead), ("side", Arc::Side), ("wide", Arc::Wide), ("every", Arc::Every)];
const DAMAGE: [(&str, Damage); 4] =
    [("ballistic", Damage::Ballistic), ("explosive", Damage::Explosive), ("energy", Damage::Energy), ("chemical", Damage::Chemical)];
const CLASSES: [(&str, Class); 5] =
    [("light", Class::Light), ("gun", Class::Gun), ("heavy", Class::Heavy), ("fixed", Class::Fixed), ("helper", Class::Helper)];
const DRIVES: [(&str, Drive); 5] = [("wheels", Drive::Wheels), ("tracks", Drive::Tracks), ("legs", Drive::Legs), ("hover", Drive::Hover), ("air", Drive::Air)];
const SHAPES: [(&str, Shape); 10] = [
    ("next", Shape::Next),
    ("sweep", Shape::Sweep),
    ("cone", Shape::Cone),
    ("line", Shape::Line),
    ("beam", Shape::Beam),
    ("cross", Shape::Cross),
    ("corner", Shape::Corner),
    ("lob", Shape::Lob),
    ("burst", Shape::Burst),
    ("track", Shape::Track),
];

fn by_id<'a, T>(all: &'a [T], id: &str, id_of: impl Fn(&T) -> &str) -> Option<&'a T> {
    all.iter().find(|x| id_of(x) == id)
}

impl Content {
    #[cfg(feature = "luau")]
    pub fn load(folder: &Path) -> Result<Self, String> {
        Self::from_scripts(&read_scripts(folder)?)
    }

    /// Loads scripts from their paths, such as "weapons/laser.luau", and what's in them.
    #[cfg(feature = "luau")]
    pub fn from_scripts(scripts: &[(String, String)]) -> Result<Self, String> {
        let sandbox = Sandbox::new()?;
        Self::assemble(&in_order(scripts), |path, source, makers| sandbox.run(path, source, makers))
    }

    /// Reads the scripts and writes down what they hand over, for a game without Luau.
    #[cfg(feature = "luau")]
    pub fn bake(scripts: &[(String, String)]) -> Result<String, String> {
        // Whatever is wrong with them should come out now, and not in the game.
        Self::from_scripts(scripts)?;
        let sandbox = Sandbox::new()?;
        let every: Vec<&str> = MAKERS.iter().flat_map(|m| m.1).copied().collect();
        let tables = in_order(scripts).into_iter().map(|(path, source)| Ok((path.clone(), sandbox.run(path, source, &every)?)));
        bake(&tables.collect::<Result<Vec<_>, String>>()?)
    }

    /// The same as [`Content::from_scripts`], from what [`Content::bake`] wrote.
    pub fn from_baked(text: &str) -> Result<Self, String> {
        let tables = unbake(text).ok_or("The game's baked scripts are damaged, or from another version.")?;
        Self::assemble(&in_order(&tables), |_, table, _| Ok(table.clone()))
    }

    /// Adds what every script hands over. `read` gets it, from a script's path, whatever there
    /// is of the script, and the functions that could have made it.
    fn assemble<T>(scripts: &[&(String, T)], read: impl Fn(&str, &T, &[&str]) -> Result<Table, String>) -> Result<Self, String> {
        if let Some((path, _)) = scripts.iter().find(|s| !MAKERS.iter().any(|m| s.0.split('/').next() == Some(m.0))) {
            return Err(format!("{path}: scripts belong in one of these folders: {}", MAKERS.map(|m| m.0).join(", ")));
        }
        let mut content = Content::default();
        // Each kind of script can only name things from the kinds before it.
        for (folder, makers) in MAKERS {
            for (path, script) in scripts.iter().filter(|s| s.0.split('/').next() == Some(folder)) {
                let added = read(path, script, makers).and_then(|t| content.add(folder, path, &t));
                added.map_err(|e| if e.starts_with(path.as_str()) { e } else { format!("{path}: {e}") })?;
            }
            // By where they go, whatever the scripts are called.
            content.components.sort_by_key(|c| c.place as usize);
            // The first is where a new game starts.
            content.areas.sort_by(|a, b| (a.danger, &a.name).cmp(&(b.danger, &b.name)));
        }
        content.join_up()?;
        for f in &content.foes {
            for (field, id) in [("hatches", &f.hatches), ("splits", &f.splits), ("grows", &f.grows)] {
                if !id.is_empty() && content.foe(id).is_none() {
                    return Err(format!("enemies/{}.luau: \"{field}\" names something that doesn't exist", f.id));
                }
            }
        }
        Ok(content)
    }

    /// Finds the missions and roads that each area named before they were loaded.
    fn join_up(&mut self) -> Result<(), String> {
        for plan in std::mem::take(&mut self.plans) {
            let wrong = |field: &str, n: &str, kind: &str| Err(format!("areas/{}.luau: \"{field}\" names \"{n}\", but there's no {kind} called that", plan.area));
            let at = self.areas.iter().position(|a| a.id == plan.area).expect("it was only just added");
            for n in &plan.maps {
                let Some(found) = self.missions.iter().position(|m| m.name == *n) else { return wrong("maps", n, "mission") };
                self.areas[at].maps.push(found);
            }
            for n in &plan.from {
                let Some(found) = self.areas.iter().position(|a| a.name == *n) else { return wrong("from", n, "area") };
                self.areas[at].from.push(found);
            }
        }
        if self.areas.first().is_some_and(|a| !a.from.is_empty() || a.needs > 0) {
            return Err("areas: the one with the least \"danger\" is where the game starts, so it can't have \"from\" or \"needs\"".into());
        }
        Ok(())
    }

    pub fn component(&self, id: &str) -> Option<&Component> {
        by_id(&self.components, id, |c| &c.id)
    }

    /// The place of an enemy in [`Content::foes`], by its id.
    pub fn foe(&self, id: &str) -> Option<usize> {
        self.foes.iter().position(|f| f.id == id)
    }

    /// Every component that goes in one place.
    pub fn parts(&self, place: Place) -> impl Iterator<Item = &Component> {
        self.components.iter().filter(move |c| c.place == place)
    }

    pub fn find_area(&self, id: &str) -> Option<&Area> {
        by_id(&self.areas, id, |c| &c.id)
    }

    pub fn find_mission(&self, id: &str) -> Option<&Mission> {
        by_id(&self.missions, id, |m| &m.id)
    }

    fn add(&mut self, folder: &str, path: &str, t: &Table) -> Result<(), String> {
        if folder == "components" {
            return self.add_components(t);
        }
        if folder == "garage" {
            only(t, "start", &["pieces"])?;
            for name in need::<Vec<String>>(t, "pieces")? {
                let found = self.components.iter().find(|c| c.name == name && !c.plain && !c.rare);
                let found = found.map_or_else(|| wrong(format!("\"pieces\" names \"{name}\", but there's no component called that to start with")), |c| Ok(c.id.clone()))?;
                self.starters.push(found);
            }
            return Ok(());
        }
        let id = path.rsplit('/').next().unwrap_or(path).trim_end_matches(".luau").to_string();
        let name: String = need(t, "name")?;
        let text: String = need(t, "text")?;
        if id_for(&name) != id {
            return wrong(format!("\"{name}\" belongs in {}.luau", id_for(&name)));
        }
        match folder {
            "areas" => self.add_area(t, id, name, text),
            "allies" | "enemies" => self.add_foe(t, id, name, text),
            _ => self.add_mission(t, id, name, text),
        }
    }

    /// A list of components that all go in the same place.
    fn add_components(&mut self, t: &Table) -> Result<(), String> {
        only(t, "list of components", &["place", "list"])?;
        let places = Place::ALL.map(|p| (p.id(), p));
        let place = choice(t, "place", &places)?;
        for c in need::<Vec<Table>>(t, "list")? {
            let name: String = need(&c, "name")?;
            let added = component(&c, place, &name, &places, &self.foes).and_then(|new| {
                if self.component(&new.id).is_some() {
                    return wrong("there's already something with this name");
                }
                self.components.push(new);
                Ok(())
            });
            added.or_else(|e| wrong(format!("{name}: {e}")))?;
        }
        Ok(())
    }

    fn add_foe(&mut self, t: &Table, id: String, name: String, text: String) -> Result<(), String> {
        let makes = need::<String>(t, "makes")?;
        let (rival, target, tame) = (makes == "rival", makes == "target", matches!(makes.as_str(), "ally" | "bait"));
        let helper = makes == "helper";
        if target {
            only(t, "target", &["name", "text", "armour", "plating"])?;
        } else if rival {
            only(t, "rival", &["name", "text", "armour", "keeps", "scrap", "mech", "class", "tier"])?;
        } else if tame {
            let own = ["name", "text", "armour", "speed", "drive", "bait"];
            only(t, "ally", &[&own[..], &ATTACK].concat())?;
        } else {
            let own = [
                "name", "text", "armour", "plating", "resist", "speed", "drive", "keeps", "fixed", "shield", "bursts", "digs", "scrap", "class", "tier", "drops",
                "hatches", "jams", "bubble", "dodges", "mirror", "covers", "padded", "splits", "into", "grows", "grown",
            ];
            only(t, &makes, &[&own[..], if helper { &["steals", "mends"] } else { &["second"] }, if helper { &[] } else { &ATTACK }].concat())?;
        }
        let flag = |key| Ok::<bool, String>(maybe(t, key)?.unwrap_or(false));
        let nature = Nature {
            fixed: flag("fixed")? || target || flag("bait")?,
            target,
            shield: flag("shield")?,
            bursts: flag("bursts")?,
            tame,
            bait: flag("bait")?,
            digs: flag("digs")?,
            steals: flag("steals")?,
            jams: amount_or_none(t, "jams")?,
            mends: amount_or_none(t, "mends")?,
            bubble: amount_or_none(t, "bubble")?,
            dodges: flag("dodges")?,
            mirror: flag("mirror")?,
            covers: amount_or_none(t, "covers")?,
            padded: amount_or_none(t, "padded")?,
        };
        let named = |key| Ok::<String, String>(maybe::<String>(t, key)?.map(|n| id_for(&n)).unwrap_or_default());
        let (hatches, splits, grows) = (named("hatches")?, named("splits")?, named("grows")?);
        let (into, grown) = (amount_or_none(t, "into")?, amount_or_none(t, "grown")?);
        if splits.is_empty() != (into == 0) {
            return wrong("\"splits\" says what it comes apart into, and \"into\" how many. It needs both or neither");
        }
        if grows.is_empty() != (grown == 0) {
            return wrong("\"grows\" says what it turns into, and \"grown\" after how many turns. It needs both or neither");
        }
        let scavenged = rival && !t.has("mech");
        let harmless = target || rival || helper || nature.bait;
        let armour = amount(t, "armour", 1)?;
        let rig = match rival && !scavenged {
            false => None,
            true => {
                let m: Table = need(t, "mech")?;
                only(&m, "mech", &["chassis", "body", "left", "right", "roof"])?;
                let part = |key| Ok::<Vec<String>, String>(maybe::<Vec<String>>(&m, key)?.unwrap_or_default().iter().map(|n| id_for(n)).collect());
                let parts = [part("chassis")?, part("body")?, part("left")?, part("right")?, part("roof")?];
                let [chassis, body, left, right, roof] = parts.each_ref().map(|p| p.iter().map(String::as_str).collect::<Vec<_>>());
                let mut rig = Bench::new(self, &chassis, &body, [&left, &right, &roof]).or_else(wrong)?.rig(self);
                rig.body.armour = armour;
                Some(rig)
            }
        };
        let mut resist = [0; 4];
        if let Some(given) = maybe::<Table>(t, "resist")? {
            only(&given, "resist", &DAMAGE.map(|d| d.0))?;
            for (word, kind) in DAMAGE {
                resist[kind as usize] = change(&given, word)?;
            }
        }
        self.foes.push(Foe {
            id,
            name,
            text,
            armour,
            plating: amount_or_none(t, "plating")?,
            resist,
            speed: amount_or_none(t, "speed")?,
            drive: match &rig {
                Some(r) => r.chassis.drive,
                None if target || nature.bait || scavenged => Drive::Legs,
                None => choice(t, "drive", &DRIVES)?,
            },
            keeps: if target || tame { 1 } else { amount(t, "keeps", 1)? },
            nature,
            scrap: amount_or_none(t, "scrap")?,
            attack: if harmless { None } else { Some(attack(t)?) },
            second: maybe::<Table>(t, "second")?.map(|s| second(&s)).transpose()?,
            rig,
            scavenged,
            class: if t.has("class") { Some(choice(t, "class", &CLASSES)?) } else { None },
            tier: if t.has("tier") { amount(t, "tier", 1)? } else { 1 },
            drops: choices(t, "drops", &Place::ALL.map(|p| (p.id(), p)))?,
            hatches,
            splits,
            into,
            grows,
            grown,
        });
        Ok(())
    }

    fn add_area(&mut self, t: &Table, id: String, name: String, text: String) -> Result<(), String> {
        only(t, "area", &["name", "text", "biome", "danger", "at", "from", "needs", "enemies", "land", "sight", "cooling", "twist", "maps", "cores"])?;
        let maps = need::<Vec<String>>(t, "maps")?;
        let one = |n: &String| {
            let found = self.foes.iter().position(|f| f.name == *n && f.class.is_some());
            found.map_or_else(|| wrong(format!("\"enemies\" names \"{n}\", but there's no enemy with a \"class\" called that")), Ok)
        };
        let roster = need::<Vec<String>>(t, "enemies")?.iter().map(one).collect::<Result<Vec<usize>, String>>()?;
        let at: Table = need(t, "at")?;
        only(&at, "place on the map", &["x", "y"])?;
        let cores: Vec<i32> = need(t, "cores")?;
        if maps.is_empty() || cores.len() != maps.len() || cores.iter().any(|c| *c < 0) {
            return wrong("\"maps\" needs at least one mission, and \"cores\" a number for each");
        }
        let danger = amount(t, "danger", 1)?;
        if danger > 5 {
            return wrong("\"danger\" goes from 1 to 5");
        }
        let from = maybe::<Vec<String>>(t, "from")?.unwrap_or_default();
        self.plans.push(Plan { area: id.clone(), maps, from });
        self.areas.push(Area {
            id,
            name,
            text,
            maps: Vec::new(),
            cores,
            biome: need(t, "biome")?,
            danger,
            at: (amount(&at, "x", 0)?, amount(&at, "y", 0)?),
            from: Vec::new(),
            needs: amount_or_none(t, "needs")? as usize,
            roster,
            land: maybe::<Table>(t, "land")?.map_or(Ok(Land::default()), |l| land(&l))?,
            sight: if t.has("sight") { amount(t, "sight", 2)? } else { SIGHT },
            cooling: change(t, "cooling")?,
            twist: maybe::<Table>(t, "twist")?.map_or(Ok(Twist::None), |w| twist(&w))?,
        });
        Ok(())
    }

    fn add_mission(&mut self, t: &Table, id: String, name: String, text: String) -> Result<(), String> {
        only(t, "mission", &["name", "text", "goal", "length", "groups", "alarm", "hunters", "caches", "pay", "picks", "tough", "tier"])?;
        let tier = if t.has("tier") { amount(t, "tier", 1)? } else { 1 };
        let Some(area) = self.plans.iter().find(|p| p.maps.contains(&name)).and_then(|p| self.areas.iter().position(|a| a.id == p.area)) else {
            return wrong("no area has this among its \"maps\"");
        };
        // Either a name, or "any light" for any of that class who live there.
        let find = |names: Vec<String>, field: &str| {
            let one = |n: &String| {
                let class = n.strip_prefix("any ").map(|word| pick(field, word, &CLASSES)).transpose()?;
                let lives = &self.areas[area].roster;
                let fits = |i: &usize, f: &Foe| if class.is_some() { f.class == class && f.tier <= tier && lives.contains(i) } else { f.name == *n && !f.nature.tame };
                let found: Vec<usize> = (0..self.foes.len()).filter(|i| fits(i, &self.foes[*i])).collect();
                if found.is_empty() { wrong(format!("\"{field}\" names \"{n}\", but there's no enemy like that")) } else { Ok(found) }
            };
            names.iter().map(one).collect::<Result<Vec<Vec<usize>>, String>>()
        };
        let groups: Vec<Vec<String>> = need(t, "groups")?;
        let mission = Mission {
            id,
            area,
            name,
            text,
            goal: choice(t, "goal", &[("cross", Goal::Cross), ("find", Goal::Find), ("clear", Goal::Clear)])?,
            length: amount(t, "length", 16)?,
            groups: groups.into_iter().map(|g| find(g, "groups")).collect::<Result<_, String>>()?,
            alarm: amount(t, "alarm", 1)?,
            hunters: find(need(t, "hunters")?, "hunters")?,
            tough: amount_or_none(t, "tough")?,
            caches: amount_or_none(t, "caches")?,
            pay: amount(t, "pay", 0)?,
            picks: if t.has("picks") { amount(t, "picks", 1)? } else { 1 },
        };
        if (mission.goal == Goal::Find) != (mission.caches > 0) {
            return wrong("a \"find\" mission needs \"caches\", and no other can have them");
        }
        if mission.hunters.is_empty() || mission.groups.iter().any(Vec::is_empty) {
            return wrong("every group needs somebody in it, and so does \"hunters\"");
        }
        self.missions.push(mission);
        Ok(())
    }
}

fn flag(t: &Table, key: &str) -> Result<bool, String> {
    Ok(maybe(t, key)?.unwrap_or(false))
}

/// What an area's maps are made of. Whatever is left out is as it is in ordinary country.
fn land(t: &Table) -> Result<Land, String> {
    only(t, "land", &["ponds", "mud", "hills", "growth", "walls", "rivers", "trees", "scrub", "rocks", "road"])?;
    let usual = Land::default();
    let or = |key: &str, usual: i32| if t.has(key) { amount(t, key, 0) } else { Ok(usual) };
    let land = Land {
        ponds: or("ponds", usual.ponds)?,
        mud: or("mud", usual.mud)?,
        hills: or("hills", usual.hills)?,
        growth: or("growth", usual.growth)?,
        walls: or("walls", usual.walls)?,
        rivers: or("rivers", usual.rivers)?,
        trees: or("trees", usual.trees)?,
        scrub: or("scrub", usual.scrub)?,
        rocks: or("rocks", usual.rocks)?,
        road: or("road", usual.road)?,
    };
    match () {
        () if land.trees + land.scrub + land.rocks == 0 => wrong("something has to grow: \"trees\", \"scrub\" and \"rocks\" can't all be 0"),
        () if land.rivers > 3 => wrong("\"rivers\" is how many maps in three have one, so it can't be more than 3"),
        () if land.road > 10 => wrong("\"road\" is how much of ten, so it can't be more than 10"),
        () => Ok(land),
    }
}

/// What makes an area unlike any other. Each kind needs all of its own numbers.
fn twist(t: &Table) -> Result<Twist, String> {
    let kind: String = need(t, "kind")?;
    let n = |key| amount(t, key, 1);
    let made = match kind.as_str() {
        "tide" => Twist::Tide { every: amount(t, "every", 2)?, damage: n("damage")? },
        "storm" => Twist::Storm { every: amount(t, "every", 2)?, reach: n("reach")?, blows: n("blows")? },
        "rain" => Twist::Rain { every: amount(t, "every", 2)?, acid: n("acid")? },
        "gap" => Twist::Gap { run: n("run")? },
        "ice" => Twist::Ice,
        "eruption" => Twist::Eruption { every: amount(t, "every", 2)?, rocks: n("rocks")?, damage: n("damage")?, fire: amount_or_none(t, "fire")? },
        "wires" => Twist::Wires { every: amount(t, "every", 2)?, lines: n("lines")?, damage: n("damage")? },
        "dark" => Twist::Dark { reach: amount(t, "reach", 2)? },
        "learns" => Twist::Learns { less: n("less")? },
        _ => return wrong(format!("there's no twist called \"{kind}\"")),
    };
    let known: Vec<&str> = ["kind"].into_iter().chain(made.numbers().into_iter().map(|n| n.0)).collect();
    only(t, "twist", &known)?;
    Ok(made)
}

/// An enemy's other attack.
fn second(t: &Table) -> Result<Attack, String> {
    only(t, "second attack", &ATTACK)?;
    let a = attack(t)?;
    if matches!(a.shape, Shape::Burst | Shape::Track) { wrong("a second attack can't have this shape") } else { Ok(a) }
}

/// An enemy's attack.
fn attack(t: &Table) -> Result<Attack, String> {
    let shape = choice(t, "shape", &SHAPES)?;
    let a = Attack {
        shape,
        kind: if t.has("kind") { choice(t, "kind", &DAMAGE)? } else { Damage::Ballistic },
        damage: amount(t, "damage", 0)?,
        rounds: amount_or_none(t, "rounds")?.max(1),
        reach: if matches!(shape, Shape::Next | Shape::Sweep | Shape::Burst) { 1 } else { amount(t, "reach", 1)? },
        near: amount_or_none(t, "near")?,
        falloff: amount_or_none(t, "falloff")?,
        splash: amount_or_none(t, "splash")?,
        push: amount_or_none(t, "push")?,
        pull: amount_or_none(t, "pull")?,
        through: amount_or_none(t, "through")?,
        pierce: amount_or_none(t, "pierce")?,
        acid: amount_or_none(t, "acid")?,
        fire: amount_or_none(t, "fire")?,
        pool: amount_or_none(t, "pool")?,
        smoke: amount_or_none(t, "smoke")?,
        shock: flag(t, "shock")?,
        slow: flag(t, "slow")?,
        above: flag(t, "above")?,
        mines: flag(t, "mines")?,
        web: amount_or_none(t, "web")?,
        tether: amount_or_none(t, "tether")?,
        sees: flag(t, "sees")?,
        ..Attack::default()
    };
    let unused = [
        ("near", a.near > 0 && shape != Shape::Lob),
        ("splash", a.splash > 0 && !matches!(shape, Shape::Lob | Shape::Line)),
        ("falloff", a.falloff > 0 && shape != Shape::Cone),
        ("pull", a.pull > 0 && shape != Shape::Line),
        ("through", a.through > 0 && shape != Shape::Line),
        ("tether", a.tether > 0 && !matches!(shape, Shape::Line | Shape::Next)),
    ];
    if let Some((key, _)) = unused.iter().find(|u| u.1) {
        return wrong(format!("this shape has no use for \"{key}\""));
    }
    Ok(a)
}

fn component(t: &Table, place: Place, name: &str, places: &[(&str, Place)], allies: &[Foe]) -> Result<Component, String> {
    let main = place == Place::main(place.kind());
    let known: Vec<&str> = COMPONENT.into_iter().chain(Stat::ALL.map(Stat::id)).collect();
    only(t, "component", &known)?;
    let words = |key: &str| Ok::<Vec<String>, String>(maybe::<Vec<String>>(t, key)?.unwrap_or_default());
    let word = |key: &str| Ok::<String, String>(maybe::<String>(t, key)?.unwrap_or_default());
    let mut adds = Sums::default();
    for stat in Stat::ALL {
        adds.set(stat, if stat.unit() == "!" { i32::from(flag(t, stat.id())?) } else { change(t, stat.id())? });
    }
    let id = id_for(name);
    let look = word("look")?;
    let sizes = choices(t, "sizes", &SIZES)?;
    let given = |key| t.has(key);
    let new = Component {
        look: if look.is_empty() { id.clone() } else { look },
        id,
        name: name.into(),
        text: need(t, "text")?,
        place,
        fits: words("fits")?,
        tags: words("tags")?,
        takes: words("takes")?.iter().map(|w| pick("takes", w, places)).collect::<Result<_, String>>()?,
        word: word("word")?,
        plain: flag(t, "plain")?,
        rare: flag(t, "rare")?,
        calls: match maybe::<String>(t, "calls")? {
            None => None,
            Some(n) => match allies.iter().position(|a| a.name == n) {
                None => return wrong(format!("\"calls\" names \"{n}\", but there's no ally called that")),
                Some(at) => Some(at as u8),
            },
        },
        price: amount(t, "price", 1)?,
        adds,
        shape: if given("shape") { Some(choice(t, "shape", &SHAPES)?) } else { None },
        kind: if given("kind") { Some(choice(t, "kind", &DAMAGE)?) } else { None },
        arc: if given("arc") { Some(choice(t, "arc", &ARCS)?) } else { None },
        drive: if given("drive") { Some(choice(t, "drive", &DRIVES)?) } else { None },
        does: if given("does") { Some(choice(t, "does", &Trick::ALL.map(|d| (d.id(), d)))?) } else { None },
        sizes: if sizes.is_empty() { Size::ALL.to_vec() } else { sizes },
    };
    if new.plain && new.rare {
        return wrong("something plain can't be rare");
    }
    if new.calls.is_some() && new.shape != Some(Shape::Lob) {
        return wrong("\"calls\" needs the \"lob\" shape, so that there's a tile to land on");
    }
    if matches!(new.shape, Some(Shape::Burst | Shape::Track)) {
        return wrong("only an enemy can have this shape");
    }
    if main && !new.fits.is_empty() || !main && !new.takes.is_empty() {
        return wrong("a main component has \"takes\", and any other has \"fits\"");
    }
    if place == Place::Type && (new.sizes.len() != 1 || new.shape.is_none() || new.kind.is_none()) {
        return wrong("a type needs one size, a \"shape\" and a \"kind\"");
    }
    if (place == Place::Chassis) != new.drive.is_some() {
        return wrong("a chassis needs a \"drive\", and nothing else can have one");
    }
    if new.drive == Some(Drive::Air) {
        return wrong("only an enemy can fly");
    }
    if place.gadget() != new.does.is_some() {
        return wrong("a gadget \"does\" something, and nothing else can");
    }
    Ok(new)
}

/// The same order everywhere, so the same seed gives the same battle.
fn in_order<T>(scripts: &[(String, T)]) -> Vec<&(String, T)> {
    let mut scripts: Vec<_> = scripts.iter().filter(|s| s.0 != "rules.luau").collect();
    scripts.sort_by(|a, b| a.0.cmp(&b.0));
    scripts
}

/// The id for a name: "Mine Crab" is mine_crab.
fn id_for(name: &str) -> String {
    name.to_lowercase().chars().filter_map(|c| if c == ' ' || c == '-' { Some('_') } else { c.is_alphanumeric().then_some(c) }).collect()
}

/// Every script in a folder, ready for [`Content::from_scripts`].
#[cfg(feature = "luau")]
pub fn read_scripts(folder: &Path) -> Result<Vec<(String, String)>, String> {
    let mut scripts = Vec::new();
    let mut waiting = vec![String::new()];
    while let Some(inside) = waiting.pop() {
        let here = folder.join(&inside);
        let fail = |e: std::io::Error| format!("Can't read {}: {e}", here.display());
        for entry in std::fs::read_dir(&here).map_err(fail)? {
            let path = entry.map_err(fail)?.path();
            let name = format!("{inside}{}", path.file_name().unwrap_or_default().to_string_lossy());
            if path.is_dir() {
                waiting.push(format!("{name}/"));
            } else if name.ends_with(".luau") {
                scripts.push((name.clone(), std::fs::read_to_string(&path).map_err(|e| format!("{name}: {e}"))?));
            }
        }
    }
    if scripts.is_empty() { Err(format!("There are no scripts in {}", folder.display())) } else { Ok(scripts) }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scripts() -> Vec<(String, String)> {
        read_scripts(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../game/content")).expect("scripts")
    }

    /// A run is only loaded if the content says the same thing as when it was saved.
    #[test]
    fn baked_scripts_give_the_same_content() {
        let scripts = scripts();
        let (read, baked) = (Content::from_scripts(&scripts).unwrap(), Content::from_baked(&Content::bake(&scripts).unwrap()).unwrap());
        assert!(read == baked);
        assert_eq!(format!("{read:?}"), format!("{baked:?}"));
    }

    #[test]
    fn damaged_baking_is_refused() {
        let whole = Content::bake(&scripts()).unwrap();
        for text in ["", "shedload baked 0\n", &whole[..whole.len() / 2], &whole[..whole.len() - 1], &whole.replacen("{", "", 1)] {
            assert!(Content::from_baked(text).is_err());
        }
    }

    /// What's wrong with a script is said in words its author can use.
    #[test]
    fn mistakes_are_explained() {
        let cases = [
            ("return 1 +", "garage/start.luau:"),
            ("return nil", "the script doesn't return anything"),
            ("return {}", "a script in this folder must return rules.start({ ... })"),
            ("while true do end", "the script ran for too long"),
            ("return require('../rules').nothing({})", "there's no action called \"nothing\""),
            ("return require('../rules').start({ 1, pieces = {} })", "a start has something without a name in it"),
            ("return require('../rules').start({ [7] = 1, pieces = {} })", "a start has something without a name in it"),
            ("return require('../rules').start({ bits = {} })", "a start can't have \"bits\""),
            ("return require('../rules').start({})", "\"pieces\" is missing"),
            ("return require('../rules').start({ pieces = 3 })", "\"pieces\" is the wrong kind of thing"),
            ("return require('../rules').start({ pieces = { print } })", "\"pieces\" is the wrong kind of thing"),
            ("local t = {} t.t = t return require('../rules').start(t)", "there are too many tables inside each other"),
        ];
        for (source, words) in cases {
            let said = Content::from_scripts(&[("garage/start.luau".into(), source.into())]).unwrap_err();
            assert!(said.starts_with("garage/start.luau:") && said.contains(words), "{source}: {said}");
        }
    }
}
