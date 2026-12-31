#!/usr/bin/env bash
# Checks the scripts, the rules and the real screens, all at once.
set -uo pipefail
cd "$(dirname "$0")"
godot=tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
out=$(mktemp -d); trap 'rm -r "$out"' EXIT
./prepare.sh || exit 1
declare -A jobs
run() { local name=$1; shift; "$@" >"$out/$name" 2>&1 & jobs[$name]=$!; }
# Godot carries on after a script error, so look for one. It can also wait for ever.
godot_run() {
  local log; log=$(mktemp -p "$out")
  timeout 60 "$godot" --headless --path game --script "$@" 2>&1 | tee "$log"
  local status=${PIPESTATUS[0]}
  grep -qE "SCRIPT ERROR|panicked" "$log" && status=1
  return $status
}
run scripts tools/luau-0.751/luau-analyze --mode=strict $(find game/content -name "*.luau" | sort)
run rules cargo test --quiet --locked --lib -p rules
run battle-screen godot_run res://tests/play_battle_screen.gd
run garage godot_run res://tests/play_run.gd -- garage
run whole-runs godot_run res://tests/play_run.gd -- runs runs=2 first=7
run more-runs godot_run res://tests/play_run.gd -- runs runs=2 first=9
run fit-parts godot_run res://tests/fit_parts.gd
run sounds godot_run res://tests/play_sounds.gd
failed=0
for name in scripts rules battle-screen garage whole-runs more-runs fit-parts sounds; do
  if wait "${jobs[$name]}"; then echo "ok      $name"; else echo "FAILED  $name"; cat "$out/$name"; failed=1; fi
done
exit $failed
