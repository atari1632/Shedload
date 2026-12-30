class_name FactsTable
extends Control
## The mech's numbers, and beside them what they'd become after the change being looked
## at: green where that's better, and red where it's worse.

const ROW := 18.0

var facts := {}
var after := {}


func show_facts(now: Dictionary, then := {}) -> void:
	facts = now
	after = then
	queue_redraw()


func _draw() -> void:
	draw_style_box(get_theme_stylebox("panel", "InsetPanel"), Rect2(Vector2.ZERO, size))
	if facts.is_empty():
		return
	var y := 14.0
	var last: Dictionary = facts if after.is_empty() else after
	var heavy := "%d too heavy: %s lost" % [last.over, Words.count(last.slowed, "move")] if last.over > 0 else ""
	y = _group(y, "Mech", heavy, facts.mech, after.get("mech", []), Look.HARM)
	for part: String in ["left", "right"]:
		var now: Dictionary = facts[part]
		var then: Dictionary = after.get(part, now)
		var title: String = now.name if then.name == now.name else "%s to %s" % [now.name, then.name]
		y = _group(y + 5, Words.PARTS[part], title, now.facts, then.facts if not after.is_empty() else [])
	if after.has("short"):
		Look.text(self, Vector2(16, size.y - 12), after.short, Look.fit(after.short, size.x - 32, 14), Look.HARM)


func _group(y: float, title: String, about: String, now: Array, then: Array, colour_about := Look.FAINT) -> float:
	Look.stencil(self, Vector2(16, y + 14), title.to_upper(), 15, Look.HAZARD)
	Look.text(self, Vector2(size.x - 16, y + 14), about, 14, colour_about, 2)
	y += ROW + 2
	var before := {}
	for fact: Dictionary in now:
		before[fact.id] = fact
	# Something that's taken off still has rows, or there'd be nothing to compare.
	var rows := now if now.size() >= then.size() else then
	var later := {}
	for fact: Dictionary in then:
		later[fact.id] = fact
	for fact: Dictionary in rows:
		Look.text(self, Vector2(16, y + 14), fact.name, 14, Look.FAINT)
		var old: Dictionary = before.get(fact.id, {})
		var new: Dictionary = later.get(fact.id, {})
		var same: bool = then.is_empty() and later.is_empty() and after.is_empty() or old.get("value") == new.get("value")
		Look.text(self, Vector2(size.x - (16 if same else 104), y + 14), old.get("words", "-"), 14, Look.BONE if same else Look.FAINT, 2, Look.BOLD)
		if not same:
			var colour := Look.LAMP
			if not old.is_empty() and not new.is_empty():
				colour = Look.MEND if (new.value > old.value) == fact.more else Look.HARM
			Look.text(self, Vector2(size.x - 84, y + 14), "to", 13, Look.FAINT, 1)
			Look.text(self, Vector2(size.x - 16, y + 14), new.get("words", "-"), 14, colour, 2, Look.BOLD)
		y += ROW
	return y
