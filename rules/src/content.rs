//! Everything read from `game/content`, and the reading of it.

use std::path::Path;

use mlua::Table;

use crate::map::Drive;
use crate::parts::{Attack, Body, Chassis, Foe, Goal, Mission, Nature, Rig, Shape, Weapon};
use crate::script::{MAKERS, Sandbox, amount, amount_or_none, choice, first_line, maybe, need, only, wrong};

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Content {
    pub chassis: Vec<Chassis>,
    pub bodies: Vec<Body>,
    pub weapons: Vec<Weapon>,
    pub foes: Vec<Foe>,
    pub missions: Vec<Mission>,
}

const ATTACK: [&str; 8] = ["shape", "damage", "reach", "near", "falloff", "splash", "push", "pull"];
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
                only(t, "chassis", &["name", "text", "drive", "speed", "capacity", "armour"])?;
                self.chassis.push(Chassis {
                    id,
                    name,
                    text,
                    drive: choice(t, "drive", &DRIVES)?,
                    speed: amount(t, "speed", 1)?,
                    capacity: amount(t, "capacity", 0)?,
                    armour: amount(t, "armour", 1)?,
                    grip: 0,
                });
            }
            "bodies" => {
                only(t, "body", &["name", "text", "armour", "cooling", "heat_limit", "weight"])?;
                self.bodies.push(Body {
                    id,
                    name,
                    text,
                    armour: amount(t, "armour", 1)?,
                    cooling: amount(t, "cooling", 0)?,
                    heat_limit: amount(t, "heat_limit", 1)?,
                    weight: amount(t, "weight", 0)?,
                });
            }
            "weapons" => {
                only(t, "weapon", &[&["name", "text", "reload", "heat", "weight", "armour"][..], &ATTACK].concat())?;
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
                });
            }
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

    fn add_mission(&mut self, t: &Table, id: String, name: String, text: String) -> mlua::Result<()> {
        only(t, "mission", &["name", "text", "goal", "length", "groups", "alarm", "hunters"])?;
        let find = |names: Vec<String>, field: &str| {
            let one = |n: &String| self.foes.iter().position(|f| f.name == *n).map_or_else(|| wrong(format!("\"{field}\" names \"{n}\", but there's no enemy called that")), Ok);
            names.iter().map(one).collect::<mlua::Result<Vec<usize>>>()
        };
        let groups: Vec<Vec<String>> = need(t, "groups")?;
        let mission = Mission {
            id,
            name,
            text,
            goal: choice(t, "goal", &[("cross", Goal::Cross), ("clear", Goal::Clear)])?,
            length: amount(t, "length", 16)?,
            groups: groups.into_iter().map(|g| find(g, "groups")).collect::<mlua::Result<_>>()?,
            alarm: amount(t, "alarm", 1)?,
            hunters: find(need(t, "hunters")?, "hunters")?,
        };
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
    };
    let unused = [
        ("near", a.near > 0 && shape != Shape::Lob),
        ("splash", a.splash > 0 && shape != Shape::Lob),
        ("falloff", a.falloff > 0 && shape != Shape::Cone),
        ("pull", a.pull > 0 && shape != Shape::Line),
    ];
    if let Some((key, _)) = unused.iter().find(|u| u.1) {
        return wrong(format!("this shape has no use for \"{key}\""));
    }
    Ok(a)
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
