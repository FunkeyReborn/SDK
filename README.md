<p align="center"><img src="docs/banner.png" alt="FunkeyReborn" width="720"></p>

# FunkeyReborn SDK

**Everything you need to make mods and content for U.B. Funkeys.** Requires [FunkeyReborn](https://github.com/FunkeyReborn/FunkeyReborn) (the core) installed in your game folder.

> Fan project. Not affiliated with, endorsed by, or sponsored by Mattel / Radica. **No game files are included**: you need your own copy of U.B. Funkeys.

## Make your first mod

```
py cli\fk.py new hello --dir C:\mymods     # creates hello.as + mod.json
py cli\fk.py build --mods C:\mymods        # compiles it into your game
```
Then start the game, press **F8**: your mod is listed. Full walkthrough: [docs/01-getting-started.md](docs/01-getting-started.md) (or open `docs/index.html`).

The SDK finds your game through `FK_GAME`, `--game <folder>`, or because it sits inside the game folder.

## Make a Funkey, an item or a world

No code: open [`studio/studio.html`](studio/README.md) with Chrome or Edge and choose your game folder.

## What's inside

| Folder | |
|---|---|
| `cli/` | `fk.py`: `where`, `new`, `build`, `check`, `pack`, `install`, `serve`, `test` |
| `docs/` | The documentation: language subset, API reference, game map, data formats, cookbook, AS3 bridge, server plugins, content without code. `docs/how-it-works.html` explains how the whole project works (English and French; open it in a browser). `docs/index.html` is a single-page site built from the `.md` files (`py docs\tools\build_docs.py`, needs `markdown` and `pygments`) |
| `examples/` | Small commented mods, and `examples/shout_mod/`: a complete mod with a server plugin (`py cli/fk.py test examples/shout_mod`) |
| `studio/` | **`studio.html`** (nothing to install): level editor, Funkey creator, item creator, packs to share. Also previews, card generator and zone tools |
| `hd/` | HD pipeline: Real-ESRGAN / FSRCNN upscaling of backgrounds, Funkeys and SWF images, baking |

See `studio/README.md` and `hd/README.md`.

## Where the other pieces are

```
U.B. Funkeys  ──►  FunkeyReborn (core, launcher)  ──►  Mods
                           ▲
                      SDK (you are here)
```
- [FunkeyReborn](https://github.com/FunkeyReborn/FunkeyReborn): core, compiler, launcher, essential mods.
- [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer): the standalone server, which loads the server plugins of your mods.
- [Mods](https://github.com/FunkeyReborn/Mods): extra mods and worlds, good examples to copy.

## Tests
No game needed, only a clone of [FunkeyReborn](https://github.com/FunkeyReborn/FunkeyReborn) next to this repository (or `FK_CORE=<path>\core`):
```
py tests/test_sdk.py
```
The command line (`new`, `where`, `build` errors), the examples, every complete code snippet of the cookbook (compiled), links and API names in the docs, `docs/index.html` up to date, tools and the editor's JavaScript. Run `py -m pip install markdown pygments` first. They also run on every push (GitHub Actions).

## License
[MIT](LICENSE). Icons: [Lucide](https://lucide.dev) (ISC, see `docs/tools/icons/LICENSE.txt`).
