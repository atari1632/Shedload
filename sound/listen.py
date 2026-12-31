#!/usr/bin/env python3
"""Makes a page that plays every take, as loud as the game does, and opens it.

    python3 sound/listen.py [names]

Tick whatever should be made again, and the page keeps a list of them to copy. The sounds
are inside the page, so it works from anywhere.
"""
import base64
import re
import sys
import webbrowser
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
PAGE = HERE / "listen.html"
FILES = HERE.parent / "game" / "audio" / "effects"

STYLE = """
body { font: 16px/1.5 system-ui, sans-serif; background: #14181a; color: #e8e4d8; max-width: 860px; margin: 0 auto; padding: 24px 16px 120px }
h1 { font-size: 24px } button { font: inherit; background: #3c4638; color: inherit; border: 1px solid #6d7a63; border-radius: 6px; padding: 6px 12px; cursor: pointer }
button:hover, .on { background: #d99a20; color: #14181a } .row { display: flex; flex-wrap: wrap; gap: 8px 20px; align-items: center; padding: 8px 0; border-top: 1px solid #2c3432 }
.row b { width: 130px; font-weight: 600 } footer { position: fixed; inset: auto 0 0; background: #1e2426; border-top: 2px solid #d99a20; padding: 12px 16px; display: flex; gap: 12px; align-items: center }
#list { flex: 1; user-select: all }
"""
SCRIPT = """
let now, on
const stop = () => { now?.pause(); on?.classList.remove('on') }
const play = button => new Promise(done => {
  stop(); on = button; on.classList.add('on')
  now = new Audio(button.dataset.file); now.volume = button.dataset.loud
  now.onpause = now.onended = () => { button.classList.remove('on'); done() }
  now.play()
})
const takes = [...document.querySelectorAll('[data-file]')]
takes.forEach(b => b.onclick = () => play(b))
const ticks = [...document.querySelectorAll('input')], list = document.querySelector('#list')
const show = () => { list.textContent = ticks.filter(t => t.checked).map(t => t.name).join(', ') || 'Nothing ticked yet' }
ticks.forEach(t => { t.checked = localStorage[t.name] === '1'; t.onchange = () => { localStorage[t.name] = +t.checked; show() } })
document.querySelector('#copy').onclick = () => navigator.clipboard.writeText(list.textContent)
let run = 0
document.querySelector('#all').onclick = async () => {
  const mine = ++run
  for (const b of takes) { if (mine !== run) return; b.scrollIntoView({ block: 'center' }); await play(b); await new Promise(r => setTimeout(r, 250)) }
}
document.querySelector('#stop').onclick = () => { run++; stop() }
show()
"""


def levels():
    """How loud the game plays each, in decibels, and everything else."""
    code = (HERE.parent / "game" / "ui" / "sound.gd").read_text()
    table = re.search(r"const LEVELS := \{(.*?)\n\}", code, re.S).group(1)
    usual = float(re.search(r"const LEVEL := (\S+)", code).group(1))
    return {name: float(db) for name, db in re.findall(r'"(\w+)": (-?[\d.]+)', table)}, usual


def main(wanted):
    level, usual = levels()
    takes = {}
    for file in FILES.glob("*.ogg"):
        name, _, number = file.stem.rpartition("_")
        name, number = (name, int(number)) if number.isdigit() else (file.stem, 1)
        if not wanted or name in wanted:
            takes.setdefault(name, []).append((number, file))
    rows = []
    for name in sorted(takes):
        # The loudest in the game is at full volume here, and the rest are as far under it as they are there.
        loud = 10 ** ((level.get(name, usual) - max(level.values())) / 20)
        cells = "".join(
            f'<span><button data-file="data:audio/ogg;base64,{base64.b64encode(file.read_bytes()).decode()}" data-loud="{loud:.3f}">Take {number}</button>'
            f' <label><input type="checkbox" name="{file.stem}"> Again</label></span>'
            for number, file in sorted(takes[name]))
        rows.append(f'<div class="row"><b>{escape(name)}</b>{cells}</div>')
    PAGE.write_text(
        f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>MechGame sounds</title><style>{STYLE}</style>'
        f"<h1>{sum(map(len, takes.values()))} takes of {len(takes)} sounds</h1><p>Each is as loud here as in the game, beside the others. "
        'Tick any that should be made again. <button id="all">Play them all</button> <button id="stop">Stop</button></p>'
        f'{"".join(rows)}<footer><b>Again:</b><span id="list"></span><button id="copy">Copy</button></footer><script>{SCRIPT}</script></html>')
    print(PAGE)
    webbrowser.open(PAGE.as_uri())


if __name__ == "__main__":
    main(sys.argv[1:])
