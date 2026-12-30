//! Reads Luau. Scripts run once, when the game loads, and hand over a table of plain
//! values. See docs/adr/0002. `game/content/rules.luau` describes the same tables for
//! Luau's checker.

use std::cell::Cell;
use std::rc::Rc;

use mlua::{FromLua, Lua, LuaOptions, StdLib, Table, Value, VmState};

/// How many loops and calls one script may make. A count and not a time, so that it's
/// the same on every computer.
const PATIENCE: u32 = 10_000;
/// How many bytes the scripts may use between them.
const MEMORY: usize = 32 << 20;

/// Each folder of scripts, and the functions a script in it can call to make something.
pub(crate) const MAKERS: [(&str, &[&str]); 7] = [
    ("chassis", &["chassis"]),
    ("bodies", &["body"]),
    ("weapons", &["weapon"]),
    ("mods", &["mod"]),
    ("enemies", &["enemy", "rival"]),
    ("missions", &["mission"]),
    ("chapters", &["chapter"]),
];

pub(crate) struct Sandbox {
    lua: Lua,
    effort: Rc<Cell<u32>>,
}

impl Sandbox {
    /// Luau with no clock, files or chance in it.
    pub(crate) fn new() -> mlua::Result<Self> {
        let lua = Lua::new_with(StdLib::MATH | StdLib::STRING | StdLib::TABLE, LuaOptions::default())?;
        let globals = lua.globals();
        for unwanted in ["collectgarbage", "gcinfo", "getfenv", "setfenv", "newproxy", "loadstring"] {
            globals.raw_set(unwanted, Value::Nil)?;
        }
        let math: Table = globals.get("math")?;
        math.raw_set("random", Value::Nil)?;
        math.raw_set("randomseed", Value::Nil)?;
        let rules = lua.create_table()?;
        for maker in MAKERS.iter().flat_map(|m| m.1) {
            rules.raw_set(*maker, lua.create_function(move |_, t: Table| {
                t.raw_set("makes", *maker)?;
                Ok(t)
            })?)?;
        }
        let complain = lua.create_function(|_, (_, key): (Table, String)| wrong::<()>(format!("there's no action called \"{key}\"")))?;
        rules.set_metatable(Some(lua.create_table_from([("__index", complain)])?))?;
        rules.set_readonly(true);
        let require = lua.create_function(move |_, path: String| {
            if path == "../rules" { Ok(rules.clone()) } else { wrong(format!("scripts can only load \"../rules\", not \"{path}\"")) }
        })?;
        globals.raw_set("require", require)?;
        lua.sandbox(true)?;
        let effort = Rc::new(Cell::new(0));
        let used = effort.clone();
        lua.set_interrupt(move |_| {
            used.set(used.get() + 1);
            if used.get() > PATIENCE { wrong("the script ran for too long") } else { Ok(VmState::Continue) }
        });
        lua.set_memory_limit(MEMORY)?;
        Ok(Sandbox { lua, effort })
    }

    /// Runs a script and gives back its table, which must have been made by one of `makers`.
    pub(crate) fn run(&self, path: &str, source: &str, makers: &[&str]) -> mlua::Result<Table> {
        self.effort.set(0);
        let table = self.lua.load(source).set_name(format!("={path}")).eval::<Option<Table>>()?;
        let Some(table) = table else { return wrong("the script doesn't return anything") };
        let made: String = maybe(&table, "makes")?.unwrap_or_default();
        if !makers.contains(&made.as_str()) {
            let could: Vec<String> = makers.iter().map(|m| format!("rules.{m}({{ ... }})")).collect();
            return wrong(format!("a script in this folder must return {}", could.join(" or ")));
        }
        Ok(table)
    }
}

/// The message without the list of calls that led to it.
pub(crate) fn first_line(e: &mlua::Error) -> String {
    let words = match e {
        mlua::Error::CallbackError { cause, .. } | mlua::Error::BadArgument { cause, .. } => return first_line(cause),
        mlua::Error::RuntimeError(m) => m.clone(),
        mlua::Error::SyntaxError { message, .. } => message.clone(),
        other => other.to_string(),
    };
    words.lines().next().unwrap_or("something went wrong").to_string()
}

pub(crate) fn wrong<T>(words: impl Into<String>) -> mlua::Result<T> {
    Err(mlua::Error::RuntimeError(words.into()))
}

pub(crate) fn maybe<T: FromLua>(t: &Table, key: &str) -> mlua::Result<Option<T>> {
    t.raw_get(key).or_else(|_| wrong(format!("\"{key}\" is the wrong kind of thing")))
}

pub(crate) fn need<T: FromLua>(t: &Table, key: &str) -> mlua::Result<T> {
    maybe(t, key)?.map_or_else(|| wrong(format!("\"{key}\" is missing")), Ok)
}

/// A whole number, no smaller than `least`.
pub(crate) fn amount(t: &Table, key: &str, least: i32) -> mlua::Result<i32> {
    let n: f64 = need(t, key)?;
    if n.fract() != 0.0 || !(0.0..=1e6).contains(&n) {
        return wrong(format!("\"{key}\" should be a whole number, and not negative"));
    }
    if (n as i32) < least { wrong(format!("\"{key}\" can't be less than {least}")) } else { Ok(n as i32) }
}

/// The same, or 0 if it's left out.
pub(crate) fn amount_or_none(t: &Table, key: &str) -> mlua::Result<i32> {
    if t.contains_key(key)? { amount(t, key, 0) } else { Ok(0) }
}

/// A whole number that can be below 0, or 0 if it's left out.
pub(crate) fn change(t: &Table, key: &str) -> mlua::Result<i32> {
    let n: f64 = maybe(t, key)?.unwrap_or(0.0);
    if n.fract() != 0.0 || n.abs() > 1e6 { wrong(format!("\"{key}\" should be a whole number")) } else { Ok(n as i32) }
}

/// Complains about anything that isn't one of the `known` names.
pub(crate) fn only(t: &Table, what: &str, known: &[&str]) -> mlua::Result<()> {
    for pair in t.pairs::<String, Value>() {
        let (key, _) = pair.or_else(|_| wrong(format!("a {what} has something without a name in it")))?;
        if key != "makes" && !known.contains(&key.as_str()) {
            return wrong(format!("a {what} can't have \"{key}\""));
        }
    }
    Ok(())
}

/// One of a few words.
pub(crate) fn choice<T: Copy>(t: &Table, key: &str, choices: &[(&str, T)]) -> mlua::Result<T> {
    let word: String = need(t, key)?;
    pick(key, &word, choices)
}

/// A list of words, each one of a few. Empty if it's left out.
pub(crate) fn choices<T: Copy>(t: &Table, key: &str, choices: &[(&str, T)]) -> mlua::Result<Vec<T>> {
    maybe::<Vec<String>>(t, key)?.unwrap_or_default().iter().map(|word| pick(key, word, choices)).collect()
}

pub(crate) fn pick<T: Copy>(key: &str, word: &str, choices: &[(&str, T)]) -> mlua::Result<T> {
    choices.iter().find(|c| c.0 == word).map(|c| c.1).map_or_else(
        || wrong(format!("\"{key}\" can't be \"{word}\". It can be {}", choices.iter().map(|c| c.0).collect::<Vec<_>>().join(", "))),
        Ok,
    )
}
