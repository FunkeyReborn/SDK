# FunkeyReborn ModSDK for U.B. Funkeys

A mod layer that runs **inside the game's own Flash movie** (original `UBFunkeys.exe`, OpenFK, or the Ruffle launcher in `../Ruffle`).
`tools/build.py` patches `Main.swf` once so that it loads `ModAPI`, which loads every mod listed in `Game/mods/mods.txt`.

## Quick start
```
Build_mods.bat                 (= py tools\build.py "..\Game")
```
* `Main.swf` is backed up to `Main.swf.orig` and always patched from that backup, so re-running is safe.
* Every `mods/*.as` is compiled to `Game/mods/*.swf`; `mods.txt` is created if missing.
* Vanilla game: `Test_vanilla.bat` (and `Test_remettre.bat` to go back to the modded one).
* Mod menu: **F8** in the game.

## Documentation  → open [`docs/index.html`](docs/index.html) in a browser (or read the [`docs/`](docs/README.md) Markdown)
| | |
|---|---|
| [01 Getting started](docs/01-getting-started.md) | install, first mod, dev loop, test bench |
| [02 The language](docs/02-language.md) | what the mod compiler accepts (and what it silently gets wrong) |
| [03 API reference](docs/03-api-reference.md) | events, ModAPI, hooks, UI toolkit, shared services |
| [04 Map of the game](docs/04-game-map.md) | how the game is built: classes, screens, host protocol |
| [05 Data formats](docs/05-data-formats.md) | RDF files, zones, items, Funkeys, the profile |
| [06 Cookbook](docs/06-cookbook.md) | short recipes |
| [07 AS3 bridge](docs/07-as3-bridge.md) | AS3 mini-games in Ruffle |

Examples: [`examples/hello_events.as`](examples/hello_events.as), [`examples/zone_diary.as`](examples/zone_diary.as) (window + hooks + saved setting).

## Included mods (`mods/`)
`cheatmenu` (F8: cheats, Funkeys, zones, shops, graphics, ambience, mods, log) · `i18n` (FR/EN/ES/DE) · `widescreen` · `hd` (HD textures) ·
`daynight` · `weather` · `seasons` · `comfort` · `cribs` (custom cribs) · Ashen Hollow world (`tools/make_ashen.py`).

## Tools (`tools/`, `*.bat` launchers)
Level editor (`LevelEditor/editor.html`), zone makers (`make_zone/make_park/make_ashen.py`), RDF codec (`rdf.py`), HD upscale pipeline (`hd_*`),
Funkey cards (`fk_cards.py`), editor thumbnails (`editor_thumbs.py`), test bench (`harness/`).
Python is run with the `py` launcher; the mod build needs only the standard library.

## Notes
* Mods are compiled from a **small JavaScript/AS2 subset**: read [02-language](docs/02-language.md) first (`break`, `switch`, `try`, `do…while` are not supported).
* The overlay is part of the AS2 movie, so it is hidden while an AS3 mini-game is on top.
