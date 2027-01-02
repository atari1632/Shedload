//! Reads Luau. Scripts run once, when the game loads, and hand over a table of plain
//! values. See docs/adr/0002. `game/content/rules.luau` describes the same tables for
//! Luau's checker.

use std::cell::Cell;
use std::collections::BTreeMap;
use std::rc::Rc;

use mlua::{Lua, LuaOptions, StdLib, Value, VmState};

use crate::table::{MAKERS, Table, Thing, maybe, wrong};

/// How many loops and calls one script may make. A count and not a time, so that it's
/// the same on every computer.
const PATIENCE: u32 = 10_000;
/// How many bytes the scripts may use between them.
const MEMORY: usize = 32 << 20;

/// How many tables can be inside each other. A table can hold itself, and would have no end.
const DEEPEST: u32 = 8;

pub(crate) struct Sandbox {
    lua: Lua,
    effort: Rc<Cell<u32>>,
}

impl Sandbox {
    /// Luau with no clock, files or chance in it.
    pub(crate) fn new() -> Result<Self, String> {
        Self::made().map_err(|e| first_line(&e))
    }

    fn made() -> mlua::Result<Self> {
        let lua = Lua::new_with(StdLib::MATH | StdLib::STRING | StdLib::TABLE, LuaOptions::default())?;
        let globals = lua.globals();
        for unwanted in ["collectgarbage", "gcinfo", "getfenv", "setfenv", "newproxy", "loadstring"] {
            globals.raw_set(unwanted, Value::Nil)?;
        }
        let math: mlua::Table = globals.get("math")?;
        math.raw_set("random", Value::Nil)?;
        math.raw_set("randomseed", Value::Nil)?;
        let rules = lua.create_table()?;
        for maker in MAKERS.iter().flat_map(|m| m.1) {
            rules.raw_set(*maker, lua.create_function(move |_, t: mlua::Table| {
                t.raw_set("makes", *maker)?;
                Ok(t)
            })?)?;
        }
        let complain = lua.create_function(|_, (_, key): (mlua::Table, String)| refuse::<()>(format!("there's no action called \"{key}\"")))?;
        rules.set_metatable(Some(lua.create_table_from([("__index", complain)])?))?;
        rules.set_readonly(true);
        let require = lua.create_function(move |_, path: String| {
            if path == "../rules" { Ok(rules.clone()) } else { refuse(format!("scripts can only load \"../rules\", not \"{path}\"")) }
        })?;
        globals.raw_set("require", require)?;
        lua.sandbox(true)?;
        let effort = Rc::new(Cell::new(0));
        let used = effort.clone();
        lua.set_interrupt(move |_| {
            used.set(used.get() + 1);
            if used.get() > PATIENCE { refuse("the script ran for too long") } else { Ok(VmState::Continue) }
        });
        lua.set_memory_limit(MEMORY)?;
        Ok(Sandbox { lua, effort })
    }

    /// Runs a script and gives back its table, which must have been made by one of `makers`.
    pub(crate) fn run(&self, path: &str, source: &str, makers: &[&str]) -> Result<Table, String> {
        self.effort.set(0);
        let table = self.lua.load(source).set_name(format!("={path}")).eval::<Option<mlua::Table>>().map_err(|e| first_line(&e))?;
        let Some(table) = table else { return wrong("the script doesn't return anything") };
        let table = plain(&table, DEEPEST)?;
        let made: String = maybe(&table, "makes")?.unwrap_or_default();
        if !makers.contains(&made.as_str()) {
            let could: Vec<String> = makers.iter().map(|m| format!("rules.{m}({{ ... }})")).collect();
            return wrong(format!("a script in this folder must return {}", could.join(" or ")));
        }
        Ok(table)
    }
}

/// Luau's table as one of ours.
fn plain(t: &mlua::Table, deep: u32) -> Result<Table, String> {
    if deep == 0 {
        return wrong("there are too many tables inside each other");
    }
    let thing = |value: Value| {
        Ok::<Thing, String>(match value {
            Value::Boolean(b) => Thing::Flag(b),
            Value::Integer(n) => Thing::Number(n as f64),
            Value::Number(n) => Thing::Number(n),
            Value::String(s) => s.to_str().map_or(Thing::Odd, |s| Thing::Words(s.to_string())),
            Value::Table(t) => Thing::Table(plain(&t, deep - 1)?),
            _ => Thing::Odd,
        })
    };
    let mut made = Table { list: Vec::new(), named: BTreeMap::new() };
    for value in t.sequence_values::<Value>() {
        made.list.push(thing(value.map_err(|e| first_line(&e))?)?);
    }
    let listed = 1.0..=made.list.len() as f64;
    for pair in t.pairs::<Value, Value>() {
        let (key, value) = pair.map_err(|e| first_line(&e))?;
        match key {
            Value::String(key) => match key.to_str() {
                Ok(key) => drop(made.named.insert(key.to_string(), thing(value)?)),
                Err(_) => made.list.push(Thing::Odd),
            },
            Value::Integer(n) if listed.contains(&(n as f64)) => {}
            Value::Number(n) if listed.contains(&n) => {}
            _ => made.list.push(Thing::Odd),
        }
    }
    Ok(made)
}

/// The message without the list of calls that led to it.
fn first_line(e: &mlua::Error) -> String {
    let words = match e {
        mlua::Error::CallbackError { cause, .. } | mlua::Error::BadArgument { cause, .. } => return first_line(cause),
        mlua::Error::RuntimeError(m) => m.clone(),
        mlua::Error::SyntaxError { message, .. } => message.clone(),
        other => other.to_string(),
    };
    words.lines().next().unwrap_or("something went wrong").to_string()
}

/// Stops a script.
fn refuse<T>(words: impl Into<String>) -> mlua::Result<T> {
    Err(mlua::Error::RuntimeError(words.into()))
}
