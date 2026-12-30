//! Everything read from `game/content`, and the reading of it.

use std::path::Path;

use mlua::Table;

use crate::map::Drive;
use crate::parts::{Attack, Body, Chapter, Chassis, Foe, Goal, Kind, Make, Mission, Mod, Nature, Rig, Shape, Weapon};
use crate::tuning::{Dial, DialSpec, MOST};
use crate::script::{MAKERS, Sandbox, amount, amount_or_none, change, choice, choices, first_line, maybe, need, only, wrong};

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Content {
    pub chassis: Vec<Chassis>,
    pub bodies: Vec<Body>,
    pub weapons: Vec<Weapon>,
    pub foes: Vec<Foe>,
    pub missions: Vec<Mission>,
    pub mods: Vec<Mod>,
    pub chapters: Vec<Chapter>,
}

const ATTACK: [&str; 9] = ["shape", "damage", "reach", "near", "falloff", "splash", "push", "pull", "through"];
const MAKE: [&str; 4] = ["dials", "slots", "price", "unlock"];
const KINDS: [(&str, Kind); 3] = [("chassis", Kind::Chassis), ("body", Kind::Body), ("weapon", Kind::Weapon)];
const DRIVES: [(&str, Drive); 3] = [("wheels", Drive::Wheels), ("tracks", Drive::Tracks), ("legs", Drive::Legs)];
const SHAPES: [(&str, Shape); 9] = [
    ("next", Shape::Next),
    ("sweep", Shape::Sweep),
    ("cone", Shape::Cone),
    ("line", Shape::Line),
    ("beam", Shape::Beam),
    ("cross", Shape::Cross),
    ("lob", Shape::Lob),
    ("burst", Shape::Burst),
    ("track", Shape::Track),
];

fn by_id<'a, T>(all: &'a [T], id: &str, id_of: impl Fn(&T) -> &str) -> Option<&'a T> {
    all.iter().find(|x| id_of(x) == id)
}

impl Content {
    pub fn load(folder: &Path) -> Result<Self, String> {
        Self::from_scripts(&read_scripts(folder)?)
    }

    /// Loads scripts from their paths, such as "weapons/laser.luau", and what's in them.
    pub fn from_scripts(scripts: &[(String, String)]) -> Result<Self, String> {
        let mut scripts: Vec<&(String, String)> = scripts.iter().filter(|s| s.0 != "rules.luau").collect();
        // The same order everywhere, so the same seed gives the same battle.
        scripts.sort();
        if let Some((path, _)) = scripts.iter().find(|s| !MAKERS.iter().any(|m| s.0.split('/').next() == Some(m.0))) {
            return Err(format!("{path}: scripts belong in one of these folders: {}", MAKERS.map(|m| m.0).join(", ")));
        }
        let sandbox = Sandbox::new().map_err(|e| first_line(&e))?;
        let mut content = Content::default();
        // Each kind of script can only name things from the kinds before it.
        for (folder, makers) in MAKERS {
            for (path, source) in scripts.iter().filter(|s| s.0.split('/').next() == Some(folder)) {
                let added = sandbox.run(path, source, makers).and_then(|t| content.add(folder, path, &t));
                added.map_err(|e| {
                    let e = first_line(&e);
                    if e.starts_with(path.as_str()) { e } else { format!("{path}: {e}") }
                })?;
            }
        }
        Ok(content)
    }

    pub fn find_chassis(&self, id: &str) -> Option<&Chassis> {
        by_id(&self.chassis, id, |c| &c.id)
    }

    pub fn find_body(&self, id: &str) -> Option<&Body> {
        by_id(&self.bodies, id, |b| &b.id)
    }

    pub fn find_weapon(&self, id: &str) -> Option<&Weapon> {
        by_id(&self.weapons, id, |w| &w.id)
    }

    pub fn find_mod(&self, id: &str) -> Option<&Mod> {
        by_id(&self.mods, id, |m| &m.id)
    }

    pub fn find_chapter(&self, id: &str) -> Option<&Chapter> {
        by_id(&self.chapters, id, |c| &c.id)
    }

    /// What a part has besides its numbers, and its name.
    pub fn make(&self, kind: Kind, id: &str) -> Option<(&Make, &str)> {
        match kind {
            Kind::Chassis => self.find_chassis(id).map(|c| (&c.make, c.name.as_str())),
            Kind::Body => self.find_body(id).map(|b| (&b.make, b.name.as_str())),
            Kind::Weapon => self.find_weapon(id).map(|w| (&w.make, w.name.as_str())),
        }
    }

    /// The ids of every part of one kind.
    pub fn ids(&self, kind: Kind) -> Vec<&str> {
        match kind {
            Kind::Chassis => self.chassis.iter().map(|c| c.id.as_str()).collect(),
            Kind::Body => self.bodies.iter().map(|b| b.id.as_str()).collect(),
            Kind::Weapon => self.weapons.iter().map(|w| w.id.as_str()).collect(),
        }
    }

    pub fn find_mission(&self, id: &str) -> Option<&Mission> {
        by_id(&self.missions, id, |m| &m.id)
    }

    /// A mech from the ids of its parts. An empty weapon id leaves that side bare.
    pub fn rig(&self, chassis: &str, body: &str, left: &str, right: &str) -> Result<Rig, String> {
        let weapon = |id: &str| match id {
            "" => Ok(None),
            _ => self.find_weapon(id).cloned().map(Some).ok_or_else(|| format!("There's no weapon called \"{id}\".")),
        };
        Ok(Rig {
            chassis: self.find_chassis(chassis).cloned().ok_or_else(|| format!("There's no chassis called \"{chassis}\"."))?,
            body: self.find_body(body).cloned().ok_or_else(|| format!("There's no body called \"{body}\"."))?,
            left: weapon(left)?,
            right: weapon(right)?,
        })
    }

    fn add(&mut self, folder: &str, path: &str, t: &Table) -> mlua::Result<()> {
        let id = path.rsplit('/').next().unwrap_or(path).trim_end_matches(".luau").to_string();
        let name: String = need(t, "name")?;
        let text: String = need(t, "text")?;
        if id_for(&name) != id {
            return wrong(format!("\"{name}\" belongs in {}.luau", id_for(&name)));
        }
        match folder {
            "chassis" => {
                only(t, "chassis", &[&["name", "text", "drive", "speed", "capacity", "armour"][..], &MAKE].concat())?;
                self.chassis.push(Chassis {
                    id,
                    name,
                    text,
                    drive: choice(t, "drive", &DRIVES)?,
                    speed: amount(t, "speed", 1)?,
                    capacity: amount(t, "capacity", 0)?,
                    armour: amount(t, "armour", 1)?,
                    grip: 0,
                    free_turns: false,
                    spikes: 0,
                    make: make(t, Kind::Chassis)?,
                });
            }
            "bodies" => {
                only(t, "body", &[&["name", "text", "armour", "cooling", "heat_limit", "weight"][..], &MAKE].concat())?;
                self.bodies.push(Body {
                    id,
                    name,
                    text,
                    armour: amount(t, "armour", 1)?,
                    cooling: amount(t, "cooling", 0)?,
                    heat_limit: amount(t, "heat_limit", 1)?,
                    weight: amount(t, "weight", 0)?,
                    cool_first: false,
                    plate: 0,
                    make: make(t, Kind::Body)?,
                });
            }
            "weapons" => {
                only(t, "weapon", &[&["name", "text", "reload", "heat", "weight", "armour"][..], &ATTACK, &MAKE].concat())?;
                if matches!(choice(t, "shape", &SHAPES)?, Shape::Burst | Shape::Track) {
                    return wrong("only an enemy can have this shape");
                }
                self.weapons.push(Weapon {
                    id,
                    name,
                    text,
                    attack: attack(t)?,
                    reload: amount(t, "reload", 0)?,
                    heat: amount(t, "heat", 0)?,
                    weight: amount(t, "weight", 0)?,
                    armour: amount(t, "armour", 1)?,
                    double: false,
                    swivel: false,
                    make: make(t, Kind::Weapon)?,
                });
            }
            "mods" => self.add_mod(t, id, name, text)?,
            "chapters" => self.add_chapter(t, id, name, text)?,
            "enemies" => self.add_foe(t, id, name, text)?,
            _ => self.add_mission(t, id, name, text)?,
        }
        Ok(())
    }

    fn add_foe(&mut self, t: &Table, id: String, name: String, text: String) -> mlua::Result<()> {
        let rival = need::<String>(t, "makes")? == "rival";
        if rival {
            only(t, "rival", &["name", "text", "armour", "keeps", "scrap", "mech"])?;
        } else {
            let own = ["name", "text", "armour", "speed", "drive", "keeps", "fixed", "shield", "bursts", "scrap"];
            only(t, "enemy", &[&own[..], &ATTACK].concat())?;
        }
        let flag = |key| Ok::<bool, mlua::Error>(maybe(t, key)?.unwrap_or(false));
        let nature = Nature { fixed: flag("fixed")?, shield: flag("shield")?, bursts: flag("bursts")? };
        let armour = amount(t, "armour", 1)?;
        let rig = match rival {
            false => None,
            true => {
                let m: Table = need(t, "mech")?;
                only(&m, "mech", &["chassis", "body", "left", "right"])?;
                let part = |key| Ok::<String, mlua::Error>(id_for(&maybe::<String>(&m, key)?.unwrap_or_default()));
                let mut rig = self.rig(&part("chassis")?, &part("body")?, &part("left")?, &part("right")?).or_else(wrong)?;
                rig.body.armour = armour;
                Some(rig)
            }
        };
        self.foes.push(Foe {
            id,
            name,
            text,
            armour,
            speed: amount_or_none(t, "speed")?,
            drive: rig.as_ref().map_or_else(|| choice(t, "drive", &DRIVES), |r| Ok(r.chassis.drive))?,
            keeps: amount(t, "keeps", 1)?,
            nature,
            scrap: amount_or_none(t, "scrap")?,
            attack: if rig.is_some() { None } else { Some(attack(t)?) },
            rig,
        });
        Ok(())
    }

    fn add_mod(&mut self, t: &Table, id: String, name: String, text: String) -> mlua::Result<()> {
        let fits = choice(t, "fits", &KINDS)?;
        let (numbers, flags): (&[&str], &[&str]) = match fits {
            Kind::Chassis => (&["grip", "spikes"], &["free_turns", "drives"]),
            Kind::Body => (&["plate"], &["cool_first"]),
            Kind::Weapon => (&["damage", "reach", "push", "through", "reload", "heat", "weight"], &["double", "swivel", "shapes"]),
        };
        only(t, "mod for this kind of part", &[&["name", "text", "fits"][..], numbers, flags].concat())?;
        let flag = |key| Ok::<bool, mlua::Error>(maybe(t, key)?.unwrap_or(false));
        self.mods.push(Mod {
            id,
            name,
            text,
            fits,
            shapes: choices(t, "shapes", &SHAPES)?,
            drives: choices(t, "drives", &DRIVES)?,
            damage: change(t, "damage")?,
            reach: change(t, "reach")?,
            push: change(t, "push")?,
            through: change(t, "through")?,
            reload: change(t, "reload")?,
            heat: change(t, "heat")?,
            weight: change(t, "weight")?,
            grip: change(t, "grip")?,
            spikes: change(t, "spikes")?,
            plate: change(t, "plate")?,
            double: flag("double")?,
            swivel: flag("swivel")?,
            cool_first: flag("cool_first")?,
            free_turns: flag("free_turns")?,
        });
        Ok(())
    }

    fn add_chapter(&mut self, t: &Table, id: String, name: String, text: String) -> mlua::Result<()> {
        only(t, "chapter", &["name", "text", "maps", "cores"])?;
        let one = |n: &String| self.missions.iter().position(|m| m.name == *n).map_or_else(|| wrong(format!("\"maps\" names \"{n}\", but there's no mission called that")), Ok);
        let maps = need::<Vec<String>>(t, "maps")?.iter().map(one).collect::<mlua::Result<Vec<usize>>>()?;
        let cores: Vec<i32> = need(t, "cores")?;
        if maps.is_empty() || cores.len() != maps.len() || cores.iter().any(|c| *c < 0) {
            return wrong("\"maps\" needs at least one mission, and \"cores\" a number for each");
        }
        self.chapters.push(Chapter { id, name, text, maps, cores });
        Ok(())
    }

    fn add_mission(&mut self, t: &Table, id: String, name: String, text: String) -> mlua::Result<()> {
        only(t, "mission", &["name", "text", "goal", "length", "groups", "alarm", "hunters", "caches", "pay", "picks", "tough"])?;
        let find = |names: Vec<String>, field: &str| {
            let one = |n: &String| self.foes.iter().position(|f| f.name == *n).map_or_else(|| wrong(format!("\"{field}\" names \"{n}\", but there's no enemy called that")), Ok);
            names.iter().map(one).collect::<mlua::Result<Vec<usize>>>()
        };
        let groups: Vec<Vec<String>> = need(t, "groups")?;
        let mission = Mission {
            id,
            name,
            text,
            goal: choice(t, "goal", &[("cross", Goal::Cross), ("find", Goal::Find), ("clear", Goal::Clear)])?,
            length: amount(t, "length", 16)?,
            groups: groups.into_iter().map(|g| find(g, "groups")).collect::<mlua::Result<_>>()?,
            alarm: amount(t, "alarm", 1)?,
            hunters: find(need(t, "hunters")?, "hunters")?,
            tough: amount_or_none(t, "tough")?,
            caches: amount_or_none(t, "caches")?,
            pay: amount(t, "pay", 0)?,
            picks: if t.contains_key("picks")? { amount(t, "picks", 1)? } else { 1 },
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

fn attack(t: &Table) -> mlua::Result<Attack> {
    let shape = choice(t, "shape", &SHAPES)?;
    let a = Attack {
        shape,
        damage: amount(t, "damage", 0)?,
        reach: if matches!(shape, Shape::Next | Shape::Sweep | Shape::Burst) { 1 } else { amount(t, "reach", 1)? },
        near: amount_or_none(t, "near")?,
        falloff: amount_or_none(t, "falloff")?,
        splash: amount_or_none(t, "splash")?,
        push: amount_or_none(t, "push")?,
        pull: amount_or_none(t, "pull")?,
        through: amount_or_none(t, "through")?,
    };
    let unused = [
        ("near", a.near > 0 && shape != Shape::Lob),
        ("splash", a.splash > 0 && shape != Shape::Lob),
        ("falloff", a.falloff > 0 && shape != Shape::Cone),
        ("pull", a.pull > 0 && shape != Shape::Line),
        ("through", a.through > 0 && shape != Shape::Line),
    ];
    if let Some((key, _)) = unused.iter().find(|u| u.1) {
        return wrong(format!("this shape has no use for \"{key}\""));
    }
    Ok(a)
}

/// Dials, slots and prices. Each dial says what one step changes and what it costs.
fn make(t: &Table, kind: Kind) -> mlua::Result<Make> {
    let given: Table = need(t, "dials")?;
    let known: Vec<&str> = Dial::ALL.iter().filter(|d| d.fits(kind)).map(|d| d.id()).collect();
    only(&given, "part of this kind", &known)?;
    let mut dials = Vec::new();
    for dial in Dial::ALL {
        let Some(d) = maybe::<Table>(&given, dial.id())? else { continue };
        only(&d, "dial", &["step", "price", "up", "down"])?;
        let limit = |key| if d.contains_key(key)? { Ok(amount(&d, key, 0)?.min(MOST)) } else { Ok::<i32, mlua::Error>(MOST) };
        dials.push(DialSpec { dial, step: amount(&d, "step", 1)?, price: amount(&d, "price", 1)?, up: limit("up")?, down: limit("down")? });
    }
    Ok(Make { dials, slots: amount(t, "slots", 0)?, price: amount(t, "price", 1)?, unlock: amount_or_none(t, "unlock")? })
}

/// The id for a name: "Mine Crab" is mine_crab.
fn id_for(name: &str) -> String {
    name.to_lowercase().chars().filter_map(|c| if c == ' ' || c == '-' { Some('_') } else { c.is_alphanumeric().then_some(c) }).collect()
}

/// Every script in a folder, ready for [`Content::from_scripts`].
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
