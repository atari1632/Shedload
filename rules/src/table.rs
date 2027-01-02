//! What a script hands over: a table of plain values. Luau makes these when it reads the
//! scripts. They can also be baked into text, for a game that has no Luau in it. See
//! docs/adr/0002 and docs/adr/0004.

// Only a game with Luau in it can bake.
#![cfg_attr(not(feature = "luau"), allow(dead_code))]

use std::collections::BTreeMap;
use std::fmt::Write;

/// Each folder of scripts, and the functions a script in it can call to make something.
pub(crate) const MAKERS: [(&str, &[&str]); 6] =
    [("allies", &["ally", "bait"]), ("components", &["components"]), ("garage", &["start"]), ("enemies", &["enemy", "helper", "rival", "target"]), ("areas", &["area"]), ("missions", &["mission"])];

#[derive(Clone, Debug, PartialEq)]
pub(crate) enum Thing {
    Flag(bool),
    Number(f64),
    Words(String),
    Table(Table),
    /// Something that isn't plain, such as a function. Nothing can be read from it.
    Odd,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Table {
    /// What has no name, in order.
    pub(crate) list: Vec<Thing>,
    pub(crate) named: BTreeMap<String, Thing>,
}

impl Table {
    pub(crate) fn has(&self, key: &str) -> bool {
        self.named.contains_key(key)
    }
}

/// What can be read from a table.
pub(crate) trait Plain: Sized {
    fn read(thing: &Thing) -> Option<Self>;
}

impl Plain for bool {
    fn read(thing: &Thing) -> Option<Self> {
        if let Thing::Flag(b) = thing { Some(*b) } else { None }
    }
}

impl Plain for f64 {
    fn read(thing: &Thing) -> Option<Self> {
        if let Thing::Number(n) = thing { Some(*n) } else { None }
    }
}

impl Plain for i32 {
    fn read(thing: &Thing) -> Option<Self> {
        f64::read(thing).filter(|n| n.fract() == 0.0 && n.abs() <= 1e6).map(|n| n as i32)
    }
}

impl Plain for String {
    fn read(thing: &Thing) -> Option<Self> {
        if let Thing::Words(s) = thing { Some(s.clone()) } else { None }
    }
}

impl Plain for Table {
    fn read(thing: &Thing) -> Option<Self> {
        if let Thing::Table(t) = thing { Some(t.clone()) } else { None }
    }
}

impl<T: Plain> Plain for Vec<T> {
    fn read(thing: &Thing) -> Option<Self> {
        if let Thing::Table(t) = thing { t.list.iter().map(T::read).collect() } else { None }
    }
}

pub(crate) fn wrong<T>(words: impl Into<String>) -> Result<T, String> {
    Err(words.into())
}

pub(crate) fn maybe<T: Plain>(t: &Table, key: &str) -> Result<Option<T>, String> {
    let Some(thing) = t.named.get(key) else { return Ok(None) };
    T::read(thing).map_or_else(|| wrong(format!("\"{key}\" is the wrong kind of thing")), |v| Ok(Some(v)))
}

pub(crate) fn need<T: Plain>(t: &Table, key: &str) -> Result<T, String> {
    maybe(t, key)?.map_or_else(|| wrong(format!("\"{key}\" is missing")), Ok)
}

/// A whole number, no smaller than `least`.
pub(crate) fn amount(t: &Table, key: &str, least: i32) -> Result<i32, String> {
    let n: f64 = need(t, key)?;
    if n.fract() != 0.0 || !(0.0..=1e6).contains(&n) {
        return wrong(format!("\"{key}\" should be a whole number, and not negative"));
    }
    if (n as i32) < least { wrong(format!("\"{key}\" can't be less than {least}")) } else { Ok(n as i32) }
}

/// The same, or 0 if it's left out.
pub(crate) fn amount_or_none(t: &Table, key: &str) -> Result<i32, String> {
    if t.has(key) { amount(t, key, 0) } else { Ok(0) }
}

/// A whole number that can be below 0, or 0 if it's left out.
pub(crate) fn change(t: &Table, key: &str) -> Result<i32, String> {
    let n: f64 = maybe(t, key)?.unwrap_or(0.0);
    if n.fract() != 0.0 || n.abs() > 1e6 { wrong(format!("\"{key}\" should be a whole number")) } else { Ok(n as i32) }
}

/// Complains about anything that isn't one of the `known` names.
pub(crate) fn only(t: &Table, what: &str, known: &[&str]) -> Result<(), String> {
    if !t.list.is_empty() {
        return wrong(format!("a {what} has something without a name in it"));
    }
    match t.named.keys().find(|key| *key != "makes" && !known.contains(&key.as_str())) {
        Some(key) => wrong(format!("a {what} can't have \"{key}\"")),
        None => Ok(()),
    }
}

/// One of a few words.
pub(crate) fn choice<T: Copy>(t: &Table, key: &str, choices: &[(&str, T)]) -> Result<T, String> {
    let word: String = need(t, key)?;
    pick(key, &word, choices)
}

/// A list of words, each one of a few. Empty if it's left out.
pub(crate) fn choices<T: Copy>(t: &Table, key: &str, choices: &[(&str, T)]) -> Result<Vec<T>, String> {
    maybe::<Vec<String>>(t, key)?.unwrap_or_default().iter().map(|word| pick(key, word, choices)).collect()
}

pub(crate) fn pick<T: Copy>(key: &str, word: &str, choices: &[(&str, T)]) -> Result<T, String> {
    choices.iter().find(|c| c.0 == word).map(|c| c.1).map_or_else(
        || wrong(format!("\"{key}\" can't be \"{word}\". It can be {}", choices.iter().map(|c| c.0).collect::<Vec<_>>().join(", "))),
        Ok,
    )
}

// ---- Baking ----

/// The first line of anything baked. Change the number along with the form of it.
const TITLE: &str = "shedload baked 1\n";

/// Every script's path and table, as text. Words start with how long they are, so nothing in
/// them has to be marked.
pub(crate) fn bake(tables: &[(String, Table)]) -> Result<String, String> {
    let mut text = TITLE.to_string();
    for (path, table) in tables {
        put_words(&mut text, path);
        put_table(&mut text, table).map_err(|e| format!("{path}: {e}"))?;
        text.push('\n');
    }
    Ok(text)
}

fn put_words(text: &mut String, words: &str) {
    let _ = write!(text, "{}:{words}", words.len());
}

fn put_table(text: &mut String, table: &Table) -> Result<(), String> {
    text.push('{');
    for thing in &table.list {
        put(text, thing)?;
    }
    for (key, thing) in &table.named {
        text.push('.');
        put_words(text, key);
        put(text, thing)?;
    }
    text.push('}');
    Ok(())
}

fn put(text: &mut String, thing: &Thing) -> Result<(), String> {
    match thing {
        Thing::Flag(b) => text.push(if *b { 'y' } else { 'n' }),
        // Rust writes a number so that it reads back as exactly the same one.
        Thing::Number(n) => drop(write!(text, "#{n};")),
        Thing::Words(s) => {
            text.push('"');
            put_words(text, s);
        }
        Thing::Table(t) => put_table(text, t)?,
        Thing::Odd => return wrong("there's something in it that isn't plain"),
    }
    Ok(())
}

/// The opposite of [`bake`].
pub(crate) fn unbake(text: &str) -> Option<Vec<(String, Table)>> {
    let mut left = text.strip_prefix(TITLE)?;
    let mut tables = Vec::new();
    while !left.is_empty() {
        let path = take_words(&mut left)?;
        left = left.strip_prefix('{')?;
        tables.push((path, take_table(&mut left)?));
        left = left.strip_prefix('\n')?;
    }
    Some(tables)
}

/// Everything up to a mark, which is left out.
fn take_to<'a>(left: &mut &'a str, mark: char) -> Option<&'a str> {
    let (taken, rest) = left.split_once(mark)?;
    *left = rest;
    Some(taken)
}

fn take_words(left: &mut &str) -> Option<String> {
    let long: usize = take_to(left, ':')?.parse().ok()?;
    let (words, rest) = left.split_at_checked(long)?;
    *left = rest;
    Some(words.to_string())
}

/// The rest of a table that has been begun.
fn take_table(left: &mut &str) -> Option<Table> {
    let mut table = Table::default();
    loop {
        if let Some(rest) = left.strip_prefix('}') {
            *left = rest;
            return Some(table);
        }
        if let Some(rest) = left.strip_prefix('.') {
            *left = rest;
            let key = take_words(left)?;
            table.named.insert(key, take(left)?);
        } else {
            table.list.push(take(left)?);
        }
    }
}

fn take(left: &mut &str) -> Option<Thing> {
    let mark = left.chars().next()?;
    *left = &left[mark.len_utf8()..];
    Some(match mark {
        'y' => Thing::Flag(true),
        'n' => Thing::Flag(false),
        '#' => Thing::Number(take_to(left, ';')?.parse().ok()?),
        '"' => Thing::Words(take_words(left)?),
        '{' => Thing::Table(take_table(left)?),
        _ => return None,
    })
}
