# Ten Million Potatoes

You bet Baron von Frittenberg that you could peel ten million potatoes. Peel them, fry them, sell the fries, win the bet.

## Play

- Standalone (Linux): run `dist/ten-million-potatoes.x86_64` (keep the `.pck` file next to it).
- From source: open this folder in Godot 4.8 and press F5, or run `godot --path .`

Hold the left mouse button and drag across the potato to peel it. Right-drag spins it. Peeled potatoes jump into the fryer by themselves.
Click the customer in front (or press Space) to sell the fries, hold to keep selling. What you sell yourself pays double, also after you have hired a crew.
Cartons you leave on the counter for more than five seconds are taken along by the Tray Kid and sold at the usual price. Clicking the fryer shakes the basket, which speeds it up a little.
The shop opens from its sign at the top right, or with B or Tab. Esc closes it, and otherwise opens the menu.
At first you do everything by hand. Cousin Timmy takes over the peeling, the Frying Pan the frying and the Tray Kid the selling, each from the moment you hire them.
The game saves every 15 seconds and when you quit, to `user://save.json` (on Linux, `~/.local/share/godot/app_userdata/Ten Million Potatoes/`).

## Layout

| Path | What it is |
|---|---|
| `src/data.gd` | All content and balance numbers: machines, upgrades, potatoes, perks, awards, locations, letters |
| `src/game.gd` | Economy, progression, saving. No rendering, so tests can run it headless |
| `src/world/` | 3D stage, machine animation |
| `src/world/hero.gd` | The potato in your hand: blade, cuts, turning, peeler. `spud_shape.gd` is its shape as a formula, `peel.gd` is one length of peel |
| `src/world/fryer.gd` | The fryer on the counter: the leap, the cut in the air, frying, cartons on the ledge |
| `src/world/crowd.gd` | The customers: walking, queueing, being served by you or by the crew |
| `src/world/waiter.gd` | The Tray Kid: fills the tray at the belt, serves the queue, clears the counter |
| `src/world/tv.gd`, `src/ui/broadcast.gd` | The television at the back and the news it shows. The headlines are in `src/data.gd` |
| `src/ui/look.gd` | The style guide in code: palette, typefaces, buttons, boards. Start here to restyle anything |
| `src/ui/parts.gd` | The shop fittings: odometer, price tags, receipts, enamel pins, roller shutter |
| `src/ui/` (rest) | Title screen, HUD, shop panel, dialogs |
| `shaders/` | Potato skin and flesh, the cut map, peel, peeler, everything on the counter (`table/`), sky, painted props, terraces, menu board, shutter slats, television picture |
| `ui/`, `icons/` | Logo, one-colour glyphs, rendered shop icons |
| `tools/` | Blender scripts for every model, Python scripts for sound, music, logo, glyphs and app icon |
| `tests/` | Logic test, play test, balance bot, screenshots, peeling close-ups and timings, counter close-ups, fryer and queue films, icon renderer |

## The look

The interface is built from a chip shop's own fittings: bottle-green menu boards, greaseproof paper, price tags, till receipts, a roller shutter.
Two colours carry meaning and are used for nothing else: chip yellow says "you can have this", vermilion says "this is holding you up".

## Rebuild the assets

```bash
blender -b --factory-startup -P tools/models_props.py
blender -b --factory-startup -P tools/models_envs.py
blender -b --factory-startup -P tools/models_icons.py
python3 tools/audio.py
python3 tools/skin.py   # potato skin maps, about a minute
python3 tools/table_tex.py   # surfaces of everything on the counter, about a minute
blender -b --factory-startup -P tools/table.py   # its shapes and bounced light, about a minute (add -- quick for a rough one)
blender -b --factory-startup -P tools/fryer.py   # baskets, sticks and cartons that move (the fryer itself is part of table.py)
blender -b --factory-startup -P tools/people.py   # the customers
python3 tools/glyphs.py && python3 tools/logo.py
godot --headless --path . --import
godot --path . res://tests/icons.tscn -- --nosave && python3 tools/appicon.py
```

Add `-- name` to a Blender command to rebuild a single model.

## Test

```bash
godot --headless --path . res://tests/logic.tscn
godot --headless --path . res://tests/balance.tscn -- skill=0.6 first=6
XDG_DATA_HOME=$(mktemp -d) godot --path . res://tests/play.tscn -- part=1
XDG_DATA_HOME=$(mktemp -d) godot --path . res://tests/play.tscn -- part=2
```

For work on the peeling itself, `tests/peel.tscn` films strokes up close (`film:russet:wiggle`), measures frame time (`cost:1`) and how long a potato takes (`pace:0:40`), and checks that slow strokes always finish one (`lazy:red:30`). The options are at the top of `tests/peel.gd`.
`tests/counter.tscn` does the same for the fryer and the queue (`view=fryer film=0.1,0.4,0.9`, `view=line sale=0.2,0.8`, `own=timmy:3,pan:1 wait=8 game`). With `soak=90` you peel and never sell, and it reports whether anything piles up.
For work on the counter (board, bowl, crate, fries, salt, towel), `tests/table.tscn` photographs each thing up close (`all`, or `bowl`, `fries`, … with `era=0` to `6` and `q=0` to `2`). `src/world/table.gd` puts it together.
`src/world/spud_shape.gd` and `shaders/spud.gdshaderinc` hold the same formula, as do `_strip` in `hero.gd` and `shaders/cut.gdshader`. Change them together.

`part=save` opens an existing save instead: put a copy of `save.json` in the temporary data folder first.

The balance bot plays the real game code and prints when it reaches each location. Run it after changing numbers in `src/data.gd`.

## Exporting for Windows or web

Presets are in `export_presets.cfg`. They need Godot's export templates (Editor > Manage Export Templates).

## Credits

Models, sound, music, logo and glyphs are generated by the scripts in `tools/`.
Typefaces: Fira Sans, Fira Sans Condensed and Fira Mono (SIL Open Font License), TeX Gyre Bonum and TeX Gyre Chorus (GUST Font License). The licences are in `fonts/`.
