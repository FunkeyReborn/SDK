# 1. Getting started

Write, build and run your first mod in ten minutes.

## What you need

* **FunkeyReborn** installed in your game folder (see its README): you should have `<game>\FunkeyReborn\` next to `Main.swf`.
* **Python 3** through the Windows launcher: every `.bat` calls `py` (no virtual environment, no shebang).
  Building mods needs **only the standard library**. The optional tools (`hd`, `studio`) install their own pieces
  (`py -m pip install pillow playwright …`).
* A way to run the game: `FunkeyReborn\Play_FunkeyReborn.bat` (Ruffle in an Edge/Chrome window) **or** OpenFK. Mods run the same in both: they live in `Main.swf`.
* A text editor. Rider / VS Code highlight `.as` as JavaScript well enough.

## How it fits together

```
 your mod  .as  ──►  FunkeyReborn\core\build.py  ──►  <game>\mods\my_mod.swf   (one small SWF per mod)
 core\src\*.as (ModAPI, UI) ─┘                          <game>\mods\mods.txt     (the list the game reads at start)
                                                         <game>\Main.swf          (original kept as Main.swf.orig, patched
                                                                                  so that it loads ModAPI + mods.txt)
```

* `build.py` **always patches from `Main.swf.orig`**, so running it twice is harmless, and `Main.swf.orig` is your way back to
  the untouched game (`FunkeyReborn\Disable_mods.bat` / `Enable_mods.bat`).
* Every `*.as` in `FunkeyReborn\mods` and in each folder you pass with `--mods` is compiled. New mods are appended to `mods.txt`;
  **to disable a mod, put `#` in front of its line**; the order of the file is the load order.
* After editing a mod: **build again**, then restart the game.

## Your first mod

The SDK ships a tiny command line, `cli\fk.py`:

```
py cli\fk.py where                    # which game folder and core it found
py cli\fk.py new hello --dir C:\mymods  # creates C:\mymods\hello\hello.as and mod.json
py cli\fk.py build --mods C:\mymods     # compiles it into the game
```

(The game folder is `%FK_GAME%`, or the folder this repository sits in, or `--game <folder>`.)

More commands, none of which needs the game running:

```
py cli\fk.py check C:\mymods\hello         # mod.json, compile, swf, ModAPI names, content.json, server plugins
py cli\fk.py pack C:\mymods\hello          # check, then hello-0.1.0.zip (share it!)
py cli\fk.py install hello-0.1.0.zip        # or: install <id> from the Mods repository, or a folder; builds afterwards
py cli\fk.py serve --mods C:\mymods         # FunkeyServer with the server plugins of your mods
py cli\fk.py test C:\mymods\hello          # check + start the server with your plugins and log in
```

`check` needs the FunkeyReborn core (`FK_CORE=<...>\core`, or a clone next to this repository); `serve` and `test` need
[FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer) (`--server DIR` or `FK_SERVER`). See [Server plugins](08-server-plugins.md) and
[Content without code](09-content-without-code.md).

Open `hello.as` and replace it with:

```js
// give 100 coins on F10
ModAPI.on("key", function (code) {
    if (code == 121) {                       // F10
        ModAPI.addMoney(100);
        CLogger.trace("hello: +100 coins");  // appears in F8 > Log
    }
});
ModAPI.register({ name: "hello", version: "1.0" });
```

1. Build (`py cli\fk.py build --mods C:\mymods`). You should read `mod compiled: hello`.
2. Start the game (`Play_FunkeyReborn.bat`), log in, press **F8**: the *Mods* tab lists `hello v1.0`. Press **F10**: +100 coins.

Then open `examples\zone_diary.as`: a complete mod (window, hotkey, saved setting, game hooks, ~100 lines, every line commented).

## The development loop

| Step | How |
|---|---|
| Edit | your `.as` file |
| Compile | `fk.py build`. A syntax error stops the build and names the line (mods compiled before it are already written) |
| Run | `Play_FunkeyReborn.bat` (or OpenFK). Launching takes ~10 s |
| See what happened | F8 → **Log** tab = the game's own log (`CLogger.trace`, `warning`, `error`…). In Ruffle also `FunkeyReborn\launcher\launcher.log` |
| Poke at the live game | the test bench (below) reads and writes any variable |
| Undo everything | `Disable_mods.bat` (original `Main.swf`), or delete `<game>\mods` entries |

### Settings are kept per address

A mod's `SharedObject` settings (see [cookbook](06-cookbook.md#persist-your-own-settings)) are saved by the player
(Flash) — in Ruffle by the **browser**, filed under the page address. That is why the launcher uses a fixed port (8765):
with another `--port`, saved settings look "lost" (they are just filed under another address).

## Test bench

`FunkeyReborn\testbench\` drives headless Chrome with Ruffle, loads `Main.swf` with a *harness* mod that exposes `_global.H`,
and the Python class `Bench` can click at stage coordinates, press keys, **read and write ActionScript variables** and take screenshots:

```python
import bench                                   # testbench\bench.py
b = bench.Bench(1280, 720); b.start(); b.wait(8)
b.login(25)                                    # title screen -> LOGIN -> user -> OK, then waits 25 s
b.key(119); b.wait(2); b.shot("menu.png")      # F8
print(b.get("_global.Diary.zones"))            # any path from _level0; globals need the _global. prefix
print(b.list("screenMng_mc"))                  # children / properties of a clip or object, "name:type"
b.click(454, 217)                              # stage coordinates (800×600)
```

See `testbench\README.md` in the FunkeyReborn repository for the setup (`BENCH_SITE`, `BENCH_CHROME`, `FK_GAME`).

## Where things live

```
FunkeyReborn (repository, installed in <game>\FunkeyReborn)
  core\        build.py  modc.py (compiler)  rdf.py  swfkit.py  avm.py  make_zone.py  src\ (ModAPI + UI)
  mods\        essential mods: cheatmenu (F8), widescreen, i18n   (copy them, they are the best docs)
  launcher\    Ruffle launcher, AS3 bridge     server\  local multiplayer server     testbench\
SDK (this repository)
  cli\  docs\  examples\  studio\ (level editor, cards, previews)  hd\ (HD pipeline)
Mods (repository)
  comfort  cribs  daynight  hd  seasons  weather  worlds\ (Funky Park, Ashen Hollow)
```

## Where to go next

* Learn the language limits: [02 – The language](02-language.md) (read this before your first bug).
* Look things up: [03 – API reference](03-api-reference.md).
* Understand the game you are modding: [04 – Map of the game](04-game-map.md), [05 – Data formats](05-data-formats.md).
* Copy a solution: [06 – Cookbook](06-cookbook.md).
