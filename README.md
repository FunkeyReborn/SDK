<p align="center"><img src="docs/banner.png" alt="FunkeyReborn" width="720"></p>

# FunkeyReborn

**A mod SDK and a Ruffle launcher for U.B. Funkeys.**
Mods run *inside* the game's own Flash movie, and the game can run on [Ruffle](https://ruffle.rs) instead of Flash Player.

> Fan project. Not affiliated with, endorsed by, or sponsored by Mattel / Radica.
> This repository contains **no game files**. You need your own copy of U.B. Funkeys.

**Status:** working and tested on a real PC (mods, Ruffle launcher, AS3 mini-games). AS3 and multiplayer support is still a bit rough, and feedback is welcome. See [Known limits](#known-limits).

---

## What's in it

| | |
|---|---|
| **ModSDK** | A tiny ActionScript compiler (`modc.py`), a build tool that patches your `Main.swf` once so it loads `ModAPI`, and the API + UI toolkit mods are written against. |
| **Mods** | Mod menu (F8), widescreen, HD graphics, day/night cycle, weather, comfort tools, multiple houses (cribs). |
| **Ruffle launcher** | A small Python script that serves the game to Ruffle in a browser window and plays the role of the executable: it loads and saves your profiles, creates users, runs the AS3 mini-games through a bridge, and hosts an experimental local multiplayer server. |
| **Tools** | RDF encoder/decoder, SWF upscaler (Real-ESRGAN or Lanczos), zone/level generator, test bench. |
| **Level editor** | A standalone HTML/JS editor for zones (blocked tiles, objects, Funkeys, start point). |

## The mods

- **Mod menu** (F8): money and coconuts, unlock items, swap your Funkey, teleport to any world, open any shop.
- **Widescreen**: the HUD follows the edges of a wider window.
- **HD graphics**: upscaled images, baked so the game does not rescale them at runtime.
- **Day / night**: real clock, accelerated, or a fixed hour.
- **Weather**: rain, snow, storm, fog, or automatic.
- **Comfort**: session timer, world shortcuts (PageUp / PageDown).
- **Multiple houses**: up to 6 cribs per profile. A deleted house is kept inside the profile, nothing is lost.

## Quick start

Requirements: Python 3 (on Windows the `py` launcher is enough) and your own installation of U.B. Funkeys.
The build tool and the launcher only use the Python standard library.

```bat
:: 1. patch the game and build the mods (the folder that contains Main.swf)
py ModSDK\tools\build.py "C:\path\to\UBFunkeys\Game"

:: 2. play (OpenFK or the original executable), mods load automatically. F8 opens the menu.
```

`Main.swf` is backed up to `Main.swf.orig` the first time, and is always patched from that backup, so rebuilding is safe.
To uninstall, copy `Main.swf.orig` back over `Main.swf`.

### Play with Ruffle (no Flash Player, no OpenFK)

```bat
py Ruffle\launcher.py "C:\path\to\UBFunkeys\Game"
```

The first run downloads Ruffle. The game opens in its own browser window (Edge or Chrome, separate profile).
Profiles are stored exactly like OpenFK does: `Game\data\<name>\profile.rdf`, with a `.bak` copy before the first save of each session.
Options: `--size 1600x900`, `--maximized`, `--browser "C:\...\chrome.exe"`, `--renderer webgl`, `--port 8780`. Press **F9** in game for an FPS overlay.
Linux and macOS should work in principle (it is just a Python web server and a browser), but this has **not been tested** yet.

## Write your first mod

`ModSDK/mods/hello.as`:

```js
var label = ModAPI.text(ModAPI.top, "hello_txt", 8, 570, 400, 20, "hello!", 12, 0x00FF88);

ModAPI.on("key", function (code) {
    if (code == 121) {                 // F10
        ModAPI.addMoney(500);
        label.text = "+500 coins";
    }
});

ModAPI.register({ name: "hello", version: "1.0" });
```

Run `build.py` again. It compiles every `mods/*.as` to `<game>/mods/*.swf` and lists them in `mods/mods.txt`.

**Full documentation: [`docs/index.html`](docs/index.html)** (open it in a browser, or publish `/docs` with GitHub Pages). Rebuild it with `py ModSDK\tools\build_docs.py` (needs `markdown` and `pygments`). It covers the language subset, events, the whole `ModAPI` and `UI` reference, profile data, persistence, widescreen, testing and the launcher.

## Repository layout

```
ModSDK/
  src/        ModAPI core + UI toolkit (injected into Main.swf)
  mods/       the mods above (.as sources)
  tools/      modc.py (compiler), build.py, rdf.py, HD / zone tools
  examples/   small example mods
  harness/    headless test bench (Ruffle + Playwright)
  LevelEditor/
Ruffle/       launcher.py, web page, host protocol, mpserver.py (local multiplayer server, experimental)
docs/         HTML documentation (GitHub Pages: Settings > Pages > /docs)
```

## Known limits

- **AS3 support is rough.** The AS3 part of the game (`MainAS3.swf`: Paradox Green minigames, user-made levels) runs on Ruffle through a hidden second player and a LocalConnection bridge (see `docs`). It works (Lillytadd Tiles and Rasteroids were played), but expect glitches; some games need the right Funkey (e.g. Tadd for Lillytadd, Rastro for Rasteroids). Use `--no-as3` to turn it off.
- **Local multiplayer server** (`Ruffle/mpserver.py`) is experimental: unique Funkey names, accounts, online profile copy and an always-online `FunkeyBot` friend work; real player-to-player games and online Rasteroids are not finished. Use `--no-mp` to turn it off.
- Mods are AS2 and live in the main movie, so the overlay is hidden while an AS3 minigame is on top.
- The compiler supports a **subset** of ActionScript 2 (no `break`, `continue`, `try`, `switch`, classes). See the docs.
- Ruffle: performance across GPUs is not measured yet.
- The multi-house mod was tested on the data side; the crib screen itself was not checked visually.

## Credits

- **OpenFK**, created by **Lako** and maintained by **GittyMac**: <https://github.com/GittyMac/OpenFK>. This project started from it. (MIT)
- **UBFunkeysRDF** by **Daleth**, with help from Vincentetcarine: <https://github.com/WeNeedCoffee/UBFunkeysRDF> (RDF format).
- **Ruffle**: <https://ruffle.rs> (the Flash emulator the launcher uses).
- **Real-ESRGAN** (ncnn-vulkan build) and OpenCV for the HD pipeline.
- U.B. Funkeys is a property of Mattel / Radica.

### Transparency

This project was built almost entirely by an AI (Claude, by Anthropic), directed, tested and decided by a human developer. That includes the reverse-engineering of how the game's Flash code, data files and host protocol work. The code is open so anyone can review and improve it.

## License

[MIT](LICENSE). Everything in this repository that is not derived from the projects above is free to use, modify and redistribute.
Parts derived from OpenFK keep its copyright notice (see `LICENSE`).
