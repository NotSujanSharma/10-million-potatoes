# One More Peel

You bet Baron von Frittenberg that you could peel ten million potatoes. Peel them, fry them, sell the fries, win the bet.

## Play

- Standalone (Linux): run `dist/one-more-peel.x86_64` (keep the `.pck` file next to it).
- From source: open this folder in Godot 4.8 and press F5, or run `godot --path .`

Hold the left mouse button and drag across the potato to peel it. Right-drag spins it. Peeled potatoes jump into the fryer by themselves.
Click the customer in front (or press Space) to sell the fries, hold to keep selling. What you sell yourself pays double, also after you have hired a crew.
Cartons you leave on the counter for more than five seconds are taken along by the Tray Kid and sold at the usual price. Clicking the fryer shakes the basket, which speeds it up a little.
The shop is the clipboard that leans on the fryer. A click on a line buys, holding it goes on buying, the tabs change the page. "Hang" hangs it on a thread at the top of the screen, facing you, and "Put back" returns it to the counter. A click anywhere else on it, or B or Tab, picks it up: that one has everything, with franchise, Spud-dex and awards. Esc puts it down, and otherwise opens the menu.
At first you do everything by hand. Cousin Timmy takes over the peeling, the Frying Pan the frying and the Tray Kid the selling, each from the moment you hire them.
For testing, Settings has "Money (cheat): Unlimited": everything in the shop is free, and your real money comes back when you switch it off.
The main menu is a carton of fries. On the first start it has New game, Settings and Quit; once there is a save, Continue and Load game as well. Mouse, arrow keys and Enter, or a controller; Esc goes back.
There are three save slots. The game saves every 15 seconds and when you leave, to `user://save_1.json` to `save_3.json`; the settings are in `user://settings.json` (on Linux, `~/.local/share/godot/app_userdata/One More Peel/`).
The game used to be called Ten Million Potatoes and had a single save. The first start under the new name copies that one into slot 1 and leaves the old folder alone (`_adopt` in `src/game.gd`).

## Layout

| Path | What it is |
|---|---|
| `src/data.gd` | All content and balance numbers: machines, upgrades, potatoes, perks, awards, milestones, places, letters. There are seven milestones, each with a letter and a better price, but only four places: `place` in `ERAS` says where the shop stands from then on, and the shutter comes down only when it changes (`Data.moves`) |
| `src/game.gd` | Economy, progression, saving. No rendering, so tests can run it headless |
| `src/world/` | 3D stage, machine animation |
| `src/world/hero.gd` | The potato in your hand: blade, cuts, turning, peeler. `spud_shape.gd` is its shape as a formula, `peel.gd` is one length of peel |
| `src/world/fryer.gd` | The fryer on the counter: the leap, the cut in the air, frying, cartons on the ledge |
| `src/world/crowd.gd` | The customers: walking, queueing, being served by you or by the crew |
| `src/world/waiter.gd` | The Tray Kid: fills the tray at the belt, serves the queue, clears the counter |
| `src/world/backyard.gd` | The first location: path-traced photographs of a backyard on a relief of the place, taking live shadows, with wind, passing clouds and butterflies. `light()` hands the yard's sun, sky and film to everything that stands in front of it |
| `src/world/tent.gd` | The tent over the counter in that backyard: simulated canvas with path-traced light (`tools/tent*.py`). Its edge shows along the top, its corner only in a squarer window. It keeps the sun off everything the player works on (`shaders/yard/tent.gdshaderinc`) |
| `src/world/sitter.gd` | Somebody who sits and peels in that backyard: a picture of their station and a path-traced film of them at work, laid over the photographs. `timmy.gd` is Cousin Timmy by the flower pots, `grandma.gd` Grandma in her rocking chair where the garden path meets the patio. Like the frying pan and the deep fryer they come along to the roadside, the Moon and heaven, filmed again in the light of each |
| `src/world/frying_pan.gd` | The Frying Pan in that backyard, filmed the same way: a skillet over a wood fire on the grass between the two, with the flicker of the fire, sparks and hot air on top |
| `src/world/deep_fryer.gd` | The Deep Fryer in that backyard, on the paving by the house, filmed the same way: a double floor fryer in brushed steel whose lifts lower and shake the baskets by themselves |
| `src/world/fry_cart.gd` | The Fry Cart behind them, filmed the same way in all four places: enamel, steel and striped canvas, with a push now and then that makes it roll, rattle and ring. `fry_cart_rock.gd` is a table that moves the number along with it |
| `src/world/tray_kid.gd` | The Tray Kid in that backyard, as one long film cut into clips that can follow each other in any order, with the distance of every dot, so that real cartons stand on his tray and people pass in front of him. `waiter.gd` tells it what to play; `kid_take.gd` is the numbers that go with the film |
| `src/world/roadside.gd` | The second location: a path-traced photograph of a road at night on a relief of the place, taken apart by lamp (`shaders/road/road.gdshader`), so that the neon stumbles, the arrow runs, the moon throws shadows and cars go by. `road_film.gd` is written by `tools/roadside_film.py` |
| `src/world/moon_base.gd` | The Moon: path-traced photographs of a base near Mons Hadley on a relief of the ground, one with the sun and one without what it reaches directly, so that live shadows are as black as they are up there (`shaders/moon/moon.gdshader`). The Earth and the stars are drawn in the shader. The rover that drives by is a real model with real dust (`tools/moon_rover.py`); `moon_way.gd`, its route, is written by `tools/moon_ground.py` |
| `src/world/heaven.gd` | The last location: a path-traced terrace of marble and gold above a sea of clouds, on a relief of the place (`shaders/heaven/heaven.gdshader`). The clouds drift, mist creeps over the floor, light slants through the air; doves, petals and gold dust are real |
| `src/ui/look.gd` | The style guide in code: palette, typefaces, buttons, boards. Start here to restyle anything |
| `src/ui/parts.gd` | The shop fittings: bulbs, stages, receipts, enamel pins, roller shutter, the clipboard's thread |
| `src/world/clipboard.gd` | The clipboard on the counter and on its thread, and the small sheet printed on it. Shape, surfaces and its path-traced light, once leaning and once hanging, come from `tools/clipboard.py`; the shaders are `shaders/table/clip_*.gdshader`. The counter's light is measured with and without it |
| `src/ui/shop.gd` | The clipboard picked up: a path-traced photograph (`ui/clipboard.webp`), and everything on it printed into its paper by `shaders/ink.gdshader`. `paper.gd` is what both share: buying from a spot on a sheet, holding it down, what an upgrade does in two words |
| `src/ui/title.gd` | The main menu and its screens. `FULL` and `FIRST` say which fry lies where, with saves and without. `menu_parts.gd` is what they are made of: fries on springs that can be bitten, salt, the sticker that always has one more under it, and the peeler that takes the menu off the game |
| `src/ui/` (rest) | HUD, dialogs |
| `shaders/` | Potato skin and flesh, the cut map, peel, peeler, everything on the counter (`table/`), sky, painted props, terraces, menu board, shutter slats |
| `ui/`, `icons/` | The main menu's pictures (`ui/menu`), logo, one-colour glyphs, rendered shop icons |
| `tools/` | Blender scripts for every model, Python scripts for sound, music, logo, glyphs and app icon |
| `tests/` | Logic test, play test, balance bot, screenshots, peeling close-ups and timings, counter close-ups, fryer and queue films, icon renderer |

## The look

The interface is built from a chip shop's own fittings: dark walnut menu boards, greaseproof paper, a hardboard clipboard, till receipts, a roller shutter.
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
python3 tools/clipboard.py && blender -b --factory-startup -P tools/clipboard.py   # the clipboard: its surfaces, then its shape, light and photograph. After table.py, about two minutes on a graphics card (add -- quick for a rough one, model or photo for one of the two)
blender -b --factory-startup -P tools/fryer.py   # baskets, sticks and cartons that move (the fryer itself is part of table.py)
blender -b --factory-startup -P tools/people.py   # the customers
tools/backyard.sh   # the backyard behind the first location: builds it, photographs it with Cycles, develops it, and measures its light for the counter and the customers. About an hour on a laptop (PX=600 SPP=16 for a rough one)
tools/timmy.sh yard.blend   # Cousin Timmy and his station: the boy, his movements, his clothes, the photographs. About an hour; the files it needs are named at the top of the script
tools/grandma.sh yard.blend   # Grandma, her rocking chair, her knitting and her table, the same way. About an hour and a half
tools/pan.sh yard.blend   # the Frying Pan and its fire: physics of the fries, flames and steam, the photographs. About an hour and a half
tools/deepfryer.sh yard.blend   # the Deep Fryer: the fries, the steam, the photographs. Needs a graphics card, about an hour. The one by the road: NIGHT=1 tools/deepfryer.sh road.blend
tools/cart.sh yard.blend        # the Fry Cart, with the fries and the steam of the deep fryer. Needs a graphics card, half an hour to an hour. Elsewhere: NIGHT=1, MOON=1 or HEAVEN=1 and the scene of that place
tools/kid.sh yard.blend   # the Tray Kid, on foot, and with SKATES=1 on roller skates: the boy, his clothes, twelve clips. One to two hours each
# the tent: hang the canvas (the three parts can run side by side), light it, make the pictures. About two minutes; paths must be absolute if Blender is a Flatpak
for p in wall roof valance; do blender -b --factory-startup -P tools/tent_sim.py -- part=$p out=/tmp/tent & done; wait
blender -b --factory-startup -P tools/tent.py -- in=/tmp/tent root=. && python3 tools/tent_grade.py in=/tmp/tent root=.
tools/roadside.sh   # the road at night behind the second location: the place, and a film of each car that passes. About an hour and a half (PX=620 SPP=40 for a rough one)
tools/roadside_crew.sh road.blend   # Timmy, Grandma, the frying pan and the Tray Kid once more, by the lamps of that road (DEVICE=OPTIX films on a graphics card)
tools/far_crew.sh moon moon.blend   # Timmy, Grandma, the frying pan and the deep fryer on the Moon, and with heaven heaven.blend in heaven. The scenes are left in the folders of tools/moon.sh and tools/heaven.sh. Needs a graphics card (DEVICE=OPTIX), about an hour and a half for each
tools/moon.sh   # the Moon: fetches the scans and NASA's models (1 GB), builds the ground and the base, photographs it, measures its light, makes the rover. About five minutes on a graphics card with DEVICE=OPTIX, hours without one (COARSE=3 PX=620 SPP=32 KEEP=1 TO=/tmp/look for a rough one)
tools/heaven.sh   # heaven behind the last location: grows the clouds, builds the terrace, photographs both and develops them. Needs numba and a graphics card (DEVICE=OPTIX); about an hour (PX=460 SPP=48 SKYSPP=24 for a rough one)
blender -b --factory-startup -P tools/bulbs.py -- /tmp/bulbs && python3 tools/bulbs_grade.py /tmp/bulbs ui   # the glass bulbs of the counter
blender -b --factory-startup -P tools/stages.py -- /tmp/stages OPTIX && python3 tools/stages_grade.py /tmp/stages ui   # potato, raw sticks and carton beside the money
blender -b --factory-startup -P tools/scroll.py -- /tmp/scroll && python3 tools/scroll_grade.py /tmp/scroll ui   # the potato peel that news is written on
blender -b --factory-startup -P tools/menu.py -- /tmp/menu OPTIX && python3 tools/menu_grade.py /tmp/menu ui/menu   # the fries, the carton and the peeler of the main menu, and the words burnt into them. A minute on a graphics card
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
XDG_DATA_HOME=$(mktemp -d) godot --path . res://tests/menu.tscn -- part=1   # the main menu, the slots, the settings; part=2 the save of the old name. out=/dir takes pictures
```

For work on the peeling itself, `tests/peel.tscn` films strokes up close (`film:russet:wiggle`), measures frame time (`cost:1`) and how long a potato takes (`pace:0:40`), and checks that slow strokes always finish one (`lazy:red:30`) and that no peel lies about for more than three seconds (`gone`). The options are at the top of `tests/peel.gd`.
`tests/counter.tscn` does the same for the fryer and the queue (`view=fryer film=0.1,0.4,0.9`, `view=line sale=0.2,0.8`, `own=timmy:3,pan:1 wait=8 game`). With `soak=90` you peel and never sell, and it reports whether anything piles up.
For work on the counter (board, bowl, crate, fries, salt, towel), `tests/table.tscn` photographs each thing up close (`all`, or `bowl`, `fries`, … with the milestone `era=0` to `6` and `q=0` to `2`). `src/world/table.gd` puts it together.
The backyard is photographed from where the camera in `src/world/world.gd` stands and with the sun where `LOOK[0].dir` puts it. If you move either, change `tools/backyard.py` as well and run `tools/backyard.sh` again.
For now the stage with the machines stands at the far end of that yard: `YARD_STAGE` in `src/world/world.gd`, up to three ramps with two machines of each kind on each. The Fry Cart stands on the ground with the crew in every place, and the camera never zooms as the business grows (`SEE`). As long as it does, the Tray Kid stands on the paving behind the belt and takes the fries straight off it (`src/world/waiter.gd`).

Timmy and Grandma are photographed from the same place. Where they sit and how big they are stands in `tools/timmy_light.py` (`PLACES`, `BIG`); `src/world/timmy.gd`, `grandma.gd` and `sitter.gd` repeat it, and a change means running `tools/timmy.sh` or `tools/grandma.sh` again. `tools/timmy_act.py` is what he does (numbers only), `tools/timmy.py` builds and moves him, `tools/timmy_cloth.py` hangs his clothes, `tools/timmy_set.py` is his station and every surface, `tools/timmy_render.py` the camera. `window` and `box` in `src/world/timmy.gd` must match what `timmy_render.py` prints. The `grandma_*.py` files do the same for her and borrow the rest from his: `grandma_cut.py` says where her clothes are cut, `grandma_fit.py` smooths them so that the film loops.
The frying pan is made the same way: `tools/pan_act.py` is what it does (numbers only), `tools/pan_sim.py` the physics (Bullet for the fries, Mantaflow for fire and steam), `tools/pan_fit.py` makes loops of it, `tools/pan_set.py` is every shape and surface, `tools/pan_render.py` the camera, `tools/pan_grade.py` what the game loads. Where it stands is `PLACES` in `tools/timmy_light.py` and `seat` in `src/world/frying_pan.gd`; `window` and `box` there must match `CORNER` in `tools/pan_render.py` and the box it prints.
The deep fryer too: `tools/deepfryer_act.py` is its measures and what it does (numbers only), `tools/deepfryer_sim.py` the physics (Bullet for the fries, Mantaflow for the steam), `tools/deepfryer_set.py` every shape and surface, `tools/deepfryer_render.py` the camera, `tools/deepfryer_grade.py` what the game loads. Steel is a mirror, so every frame of it is filmed in the whole yard, not in a copy of its light. Where it stands is `PLACES` in `tools/timmy_light.py` and `seat` in `src/world/deep_fryer.gd`; `window` and `box` there are what `deepfryer_render.py` prints (`AT box`).

The Fry Cart as well: `tools/cart_act.py` is its measures and its motion (numbers only: the wind in the canvas, the push, the chock it bumps into), `tools/cart_sign.py` paints the signs, `tools/cart_set.py` is every shape and surface, `tools/cart_render.py` the camera, `tools/cart_grade.py` what the game loads. `cart_render.py` looks for the ground under all four wheels and stands the cart on it; where that is, is `PLACES` in `tools/timmy_light.py`. It films the whole cart in the whole place, with the place itself cut out, so grass and stones in front of the wheels stay in front. Because it rolls, the ground with its shadow is photographed for five spots along the way (`SLIDES`). `cart_grade.py` prints the lines for `STANDS` and `_sit` in `src/world/fry_cart.gd`. For a look: `mode=all view=close frames=0,280`.
The Tray Kid walks about, so his film has a window that goes with him and a second one of how far away he is. `tools/kid_act.py` is all he does: clips that begin and end in one of two poses (`HOME` behind the belt, `POST` at the queue), and the pictures on which a carton comes into his hand and leaves it (`MARKS`). `tools/kid.py` builds and moves him, `tools/kid_cut.py` cuts his clothes, `tools/timmy_cloth.py` hangs them, `tools/kid_fit.py` makes every clip meet every other, `tools/kid_set.py` is every surface, `tools/kid_render.py` the camera, `tools/kid_grade.py` and `tools/kid_pack.gd` what the game loads. Where he stands is `PLACES` in `tools/timmy_light.py`, `POST` in `kid_act.py` and `AT` and `POST` in `src/world/tray_kid.gd`. The game shows him 1.15 times as big as he was filmed (`GROWN` there) and lets him stand a little further back for it (`HOME_NOW`, `POST_NOW`).
There the counter, the potato and the people get the yard's own light: `shaders/outdoors.gdshaderinc` applies it, `tools/yard_light.py` measures it (the light under the tent, `TENT`, whose measures `tools/tent_size.py` and `shaders/yard/tent.gdshaderinc` repeat, and beyond it the leaf shade of two birches behind the player, `BEHIND`), and `tools/film.py` is the film both are developed on. In the other locations `outdoors` is 0 and none of it applies.
The road at night is photographed the same way, but it is not developed on the backyard's film. `tools/roadside.py` repeats the camera and the moon, sky and haze of `LOOK[1]`, so change them together and run `tools/roadside.sh` again with an empty folder.
Each kind of lamp is a picture of its own until `tools/roadside_grade.py` puts them together. To make the neon stronger or the street lamps weaker, change `MIX` there; that takes a minute and no new photographs, as long as the folder of `tools/roadside.sh` still exists.
Timmy, Grandma, the frying pan and the Tray Kid work at the roadside as well, at the same places in front of the camera as in the yard (the pan a metre nearer, off the grass). They are filmed again there: `NIGHT=road.blend` makes the same tools take their light from the road (`hang_night` in `tools/timmy_light.py`), and `tools/roadside_crew.sh` is the recipe. The stage with the machines stands across the road (`ROAD_STAGE` in `src/world/world.gd`, `standin` in `tools/roadside.py`); what passes or stands in front of it is drawn once more on a card (`shaders/road/road_front.gdshader`).
Heaven is photographed the same way. `tools/heaven_light.py` repeats the camera and the sun of `LOOK[3]`, so change them together and run `tools/heaven.sh` again with the folder `raw` emptied. Only the balance of sun, sky and haze: `LIGHT` and `AIR` in `tools/heaven_grade.py`, a few minutes and no new photographs. The stage with the machines stands behind the terrace on a round landing of its own (`HEAVEN_STAGE` in `src/world/world.gd`, `STAGE` and `landing` in `tools/heaven.py`, `STAGE` and `LAND` in `shaders/heaven/heaven.gdshader`).
On the Moon and in heaven Timmy, Grandma, the frying pan and the deep fryer stand at the same places as in the yard. `MOON=moon.blend` or `HEAVEN=heaven.blend` makes the tools that film them take their light from there; the low sun makes long shadows, so their pictures are wider (`CORNERS` in `tools/timmy_light.py`). The glass helmets on the Moon are `helmet` in the same file. The rows for `_sit` in `timmy.gd`, `grandma.gd`, `frying_pan.gd` and `deep_fryer.gd` repeat `CORNERS` and what the camera scripts print (`AT box`). The Tray Kid wears the film of the yard in both places.
`src/world/spud_shape.gd` and `shaders/spud.gdshaderinc` hold the same formula, as do `_strip` in `hero.gd` and `shaders/cut.gdshader`. Change them together.

`part=save` opens an existing save instead: put a copy of `save.json` in the temporary data folder first.

The balance bot plays the real game code and prints when it reaches each milestone, and which of them are a move. Run it after changing numbers in `src/data.gd`.

## Exporting for Windows or web

Presets are in `export_presets.cfg`. They need Godot's export templates (Editor > Manage Export Templates).

## Credits

Models, sound, music, logo and glyphs are generated by the scripts in `tools/`.
The bodies, skin, eyes, brows and shoes of Cousin Timmy, Grandma and the Tray Kid start from MakeHuman's CC0 figure and assets (makehumancommunity.org), through MPFB for Blender.
The stones, burned ground, bark and rust round the frying pan are scans from Poly Haven (polyhaven.com, CC0). So is the propane bottle beside the deep fryer.
Typefaces: Bowlby One and Schibsted Grotesk (in the main menu), Baloo 2 (on the clipboard; Latin letters only), Fira Sans, Fira Sans Condensed and Fira Mono (SIL Open Font License), TeX Gyre Bonum and TeX Gyre Chorus (GUST Font License). The licences are in `fonts/`.
The soil, bootprints, wheel tracks and rocks of the Moon are scans from Poly Haven (CC0). The lunar module, the Z-2 space suit and the ground at Mons Hadley come from NASA 3D Resources.
The Earth above the Moon: maps by Solar System Scope (solarsystemscope.com), CC BY 4.0, scaled down and lit by the game.
