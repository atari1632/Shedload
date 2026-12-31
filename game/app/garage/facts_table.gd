class_name FactsTable
extends Control
## The mech's numbers, and beside them what they'd become after the change being looked
## at: green where that's better, and red where it's worse. A wide one has the whole mech on the
## left, and the picked part on the right.

const ROW := 19.0
## The numbers that the two gauges show instead.
const GAUGED: Array[String] = ["weight", "capacity", "draw", "supply"]

var facts := {}
var after := {}
## The parts to show in full. Other weapons get a line or two.
var parts: Array[String] = []

## Where the column being drawn is.
var _left := 0.0
var _wide := 0.0


func show_facts(now: Dictionary, then := {}) -> void:
	facts = now
	after = then
	queue_redraw()


func _draw() -> void:
	draw_style_box(get_theme_stylebox("panel", "InsetPanel"), Rect2(Vector2.ZERO, size))
	if facts.is_empty():
		return
	var last: Dictionary = facts if after.is_empty() else after
	var two := size.x > 500
	_left = 0.0
	_wide = size.x / 2 if two else size.x
	var y := _title(12, "Mech", "")
	y = _gauge(y, "Weight", "weight", "capacity", "%s lost" % Words.count(last.slowed, "move") if last.slowed > 0 else "")
	y = _gauge(y, "Power", "draw", "supply", "+%d heat a turn" % last.strain if last.strain > 0 else "")
	y = _rows(y, facts.mech, after.get("mech", []))
	if two:
		_left = _wide
		draw_line(Vector2(_left, 14), Vector2(_left, size.y - 14), Color(Look.STEEL, 0.5), 1)
		y = 6.0
	for part: String in ["chassis", "body"]:
		if parts.has(part):
			var now: Array = facts[part].filter(func(fact: Dictionary) -> bool: return fact.value != 0 or _find(last[part], fact.id).value != 0)
			var then: Array = last[part].filter(func(fact: Dictionary) -> bool: return _find(now, fact.id) != {})
			y = _title(y + 6, Words.PARTS[part], "") if not now.is_empty() else y
			y = _rows(y, now, then if not after.is_empty() else [])
	# The picked one first. The others have a line or two, if there's room for them.
	var arms: Array[String] = ["left", "right", "roof"]
	for part: String in arms.filter(parts.has) + arms.filter(func(p: String) -> bool: return not parts.has(p)):
		var now: Dictionary = facts[part]
		var then: Dictionary = after.get(part, now)
		if now.facts.is_empty() and then.facts.is_empty() or not parts.has(part) and size.y - y < 66:
			continue
		y = _title(y + 6, Words.PARTS[part], then.name if not then.facts.is_empty() else now.name)
		if parts.has(part):
			y = _rows(y, now.facts, then.facts if not after.is_empty() else [])
		var words := Words.attack(now.weapon.attack) if not now.weapon.is_empty() else ""
		var next := Words.attack(then.weapon.attack) if not then.weapon.is_empty() else ""
		var laid := Look.flow_in(next.left(1).to_upper() + next.substr(1), Vector2(_wide - 32, maxf(size.y - y - 8, 30)), 14, 10)
		Look.draw_flow(self, Vector2(_left + 16, y + 2), laid, Look.LAMP if next != words else Look.BONE)
		y += laid.height + 4


func _title(y: float, title: String, about: String) -> float:
	Look.stencil(self, Vector2(_left + 16, y + 14), title.to_upper(), 15, Look.HAZARD)
	var room := _wide - 44 - Look.width(title.to_upper(), 15, Look.BLOCK)
	if Look.width(about, 11) <= room:
		Look.text(self, Vector2(_left + _wide - 16, y + 14), about, Look.fit(about, room, 14, 11), Look.FAINT, 2)
		return y + ROW + 3
	Look.text(self, Vector2(_left + 16, y + 31), about, Look.fit(about, _wide - 32, 14, 10), Look.FAINT)
	return y + ROW + 20


static func _find(rows: Array, id: String) -> Dictionary:
	for fact: Dictionary in rows:
		if fact.id == id:
			return fact
	return {}


## How much is used of how much there is, with the change marked on it.
func _gauge(y: float, title: String, used: String, room: String, trouble: String) -> float:
	var now := float(_find(facts.mech, used).value)
	var most := float(_find(facts.mech, room).value)
	var rows: Array = after.get("mech", facts.mech)
	var then := float(_find(rows, used).value)
	var then_most := float(_find(rows, room).value)
	Look.text(self, Vector2(_left + 16, y + 13), title, 14, Look.FAINT)
	var words := "%d of %d" % [then, then_most]
	var changed := now != then or most != then_most
	var worse := then - then_most > now - most
	Look.text(self, Vector2(_left + _wide - 16, y + 13), words, 14, Look.BONE if not changed else (Look.HARM if worse else Look.MEND), 2, Look.BOLD)
	if trouble != "":
		Look.text(self, Vector2(_left + 76, y + 13), trouble, 14, Look.HARM, 0, Look.BOLD)
	var bar := Rect2(_left + 16, y + 18, _wide - 32, 9)
	var whole := maxf(maxf(maxf(then, then_most), maxf(now, most)), 1.0)
	draw_rect(bar, Color("12150e"))
	var limit := then_most / whole
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * minf(then, then_most) / whole, bar.size.y)), Look.HAZARD.darkened(0.15))
	if then > then_most:
		draw_rect(Rect2(bar.position + Vector2(bar.size.x * limit, 0), Vector2(bar.size.x * (then - then_most) / whole, bar.size.y)), Look.HARM)
	if changed and now != then:
		var from := minf(now, then) / whole
		draw_rect(Rect2(bar.position + Vector2(bar.size.x * from, 0), Vector2(bar.size.x * absf(now - then) / whole, bar.size.y)), Color(Look.HARM if then > now else Look.MEND, 0.75))
	draw_rect(bar, Look.STEEL, false, 1)
	draw_line(bar.position + Vector2(bar.size.x * limit, -3), bar.position + Vector2(bar.size.x * limit, bar.size.y + 3), Look.BONE, 2)
	return y + 34


func _rows(y: float, now: Array, then: Array) -> float:
	var before := {}
	var later := {}
	for fact: Dictionary in now:
		before[fact.id] = fact
	for fact: Dictionary in then:
		later[fact.id] = fact
	# Something that's taken off still has rows, or there'd be nothing to compare.
	for fact: Dictionary in now if now.size() >= then.size() else then:
		if GAUGED.has(fact.id) and now == facts.mech:
			continue
		var old: Dictionary = before.get(fact.id, {})
		var new: Dictionary = later.get(fact.id, {})
		var same: bool = after.is_empty() or old.get("words") == new.get("words")
		var room: float = _wide - 36 - Look.width(old.get("words", "-"), 14, Look.BOLD) - (0.0 if same else 92.0)
		Look.text(self, Vector2(_left + 16, y + 14), fact.name, Look.fit(fact.name, room, 14, 10), Look.FAINT)
		Look.text(self, Vector2(_left + _wide - (16 if same else 104), y + 14), old.get("words", "-"), 14, Look.BONE if same else Look.FAINT, 2, Look.BOLD)
		if not same:
			var colour := Look.LAMP
			if not old.is_empty() and not new.is_empty() and new.value != old.value:
				colour = Look.MEND if (new.value > old.value) == fact.more else Look.HARM
			Look.text(self, Vector2(_left + _wide - 86, y + 14), "to", 13, Look.FAINT, 1)
			Look.text(self, Vector2(_left + _wide - 16, y + 14), new.get("words", "-"), 14, colour, 2, Look.BOLD)
		y += ROW
	return y
