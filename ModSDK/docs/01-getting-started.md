# 1. Getting started

Write, build and run your first mod in ten minutes.

## What you need

* The game folder with the whole U.B. Funkeys install (here `Game\`, next to `ModSDK\`). It must contain `Main.swf`.
* **Python 3** through the Windows launcher: every `.bat` of the project calls `py` (no virtual environment, no shebang).
  Building mods needs **only the standard library**. The optional tools (`hd_*`, `editor_thumbs`, `fk_cards`…) install
  their own pieces (`py -m pip install pillow playwright …`).
* A way to run the game: `Ruffle\Jouer_Ruffle.bat` (Ruffle in an Edge/Chrome window, nothing to install) **or** OpenFK
  (`Game\OpenFK.exe`). Mods run the same in both: they live in `Main.swf`.
* A text editor. Rider / VS Code highlight `.as` as JavaScript well enough.

## How it fits together

```
 ModSDK\mods\my_mod.as  ──►  tools\build.py  ──►  Game\mods\my_mod.swf   (one small SWF per mod)
 ModSDK\src\core.as, ui_*.as ─┘                    Game\mods\mods.txt      (the list the game reads at start)
                                                    Game\Main.swf           (original copied to Main.swf.orig, patched
                                                                             so that it loads ModAPI + mods.txt)
```

* `build.py` **always patches from `Main.swf.orig`**, so running it twice is harmless, and `Main.swf.orig` is your way back to
  the untouched game (`ModSDK\Test_vanilla.bat` swaps it in, `Test_remettre.bat` swaps your modded one back).
* Every `ModSDK\mods\*.as` is compiled. New mods are appended to `mods.txt`; **to disable a mod, put `#` in front of its line**
  (or delete the line); the order of the file is the load order.
* After editing a mod: **run `ModSDK\Build_mods.bat` again**, then restart the game.

## Your first mod

Create `ModSDK\mods\hello.as`:

```js
// show the coins in the log and give 100 coins on F10
ModAPI.on("key", function (code) {
    if (code == 121) {                       // F10
        ModAPI.addMoney(100);
        CLogger.trace("hello: +100 coins");  // appears in F8 > Log
    }
});
ModAPI.register({ name: "hello", version: "1.0" });
```

1. Double-click `ModSDK\Build_mods.bat` (it runs `py tools\build.py "Game"`). You should read `mod compiled: hello`.
2. Start the game (`Ruffle\Jouer_Ruffle.bat`), log in, press **F8**: the *Mods* tab lists `hello v1.0`. Press **F10**: +100 coins.

Then open `examples\zone_diary.as`: a complete mod (window, hotkey, saved setting, game hooks, ~100 lines, every line commented).
Copy it to `mods\`, build, press **F9**.

## The development loop

| Step | How |
|---|---|
| Edit | `ModSDK\mods\x.as` |
| Compile | `Build_mods.bat`. A syntax error stops the build and names the line (mods compiled before it are already written; fix and rebuild) |
| Run | `Ruffle\Jouer_Ruffle.bat` (or OpenFK). Launching takes ~10 s |
| See what happened | F8 → **Log** tab = the game's own log (`CLogger.trace`, `warning`, `error`…). Use `CLogger.trace("text")` for your debugging. In Ruffle also `Ruffle\launcher.log` (host commands and Ruffle warnings) |
| Poke at the live game | the bench (below) lets you read and write any variable; in the game, a mod that stores objects in `_global.X` can be inspected the same way |
| Undo everything | `Test_vanilla.bat` (original `Main.swf`), or delete `Game\mods\` entries |

### Settings are kept per address

A mod's `SharedObject` settings (see [cookbook](06-cookbook.md#persist-your-own-settings)) are saved by the player
(Flash) — in Ruffle by the **browser**, filed under the page address. That is why the launcher uses a fixed port (8765):
if you launch it with another `--port`, or if the port is taken and it falls back to a random one, saved settings
look "lost" (they are just filed under another address).

## Test bench

`ModSDK\harness\` is how most of this project was tested without playing: Playwright drives headless Chrome with Ruffle,
loads `Main.swf` with a *harness* mod that exposes `_global.H` and some `ExternalInterface` callbacks, and the Python class
`Bench` can click at stage coordinates, press keys, **read and write ActionScript variables** and take screenshots:

```python
import bench                                   # harness\bench.py
b = bench.Bench(1280, 720); b.start(); b.wait(8)
b.login(25)                                    # title screen -> LOGIN -> user -> OK, then waits 25 s
b.key(119); b.wait(2); b.shot("menu.png")      # F8
print(b.get("_global.Diary.zones"))            # any path from _level0; globals need the _global. prefix
print(b.list("screenMng_mc"))                  # children / properties of a clip or object, "name:type"
b.click(454, 217)                              # stage coordinates (800×600)
```

It is written for the Linux sandbox it was developed in (paths `/tmp/rt/...`, `/usr/bin/google-chrome` are hard-coded in
`bench.py` and `server.py`): on Windows change those paths, or just use the real game. The launcher can serve the bench
too: `py Ruffle\launcher.py <Game> --no-window --port 8797` and `BENCH_URL=http://127.0.0.1:8797/`.

## Project layout

```
ModSDK\
  src\            core.as (ModAPI)  ui_base.as + ui_widgets.as (UI)  *.txt (data embedded by build.py)
  mods\           the mods: cheatmenu, i18n, widescreen, hd, daynight, weather, seasons, comfort, cribs   (copy them, they are the best docs)
  examples\       hello_events.as, zone_diary.as
  tools\          build.py  modc.py (compiler)  avm.py (test interpreter)  rdf.py  make_zone/make_park/make_ashen.py  render_zone.py
                  editor_thumbs.py  fk_cards.py  hd_*.py  funkey_upscale.py  swfkit.py  swfcheck.py
  LevelEditor\    editor.html: edit zones (objects, walkable grid) in the browser
  harness\        the test bench
  docs\           this documentation
  Build_mods.bat  Editeur_Apercus.bat  Funkey_Cartes.bat  Monde_Ashen.bat  HD_*.bat  Test_*.bat
Ruffle\           launcher.py + Jouer_Ruffle.bat  (the game in Ruffle, host protocol in Python)
```

## Where to go next

* Learn the language limits: [02 – The language](02-language.md) (read this before your first bug).
* Look things up: [03 – API reference](03-api-reference.md).
* Understand the game you are modding: [04 – Map of the game](04-game-map.md), [05 – Data formats](05-data-formats.md).
* Copy a solution: [06 – Cookbook](06-cookbook.md).
