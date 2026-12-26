# How FunkeyReborn works

U.B. Funkeys is a Flash 8 game (ActionScript 2) that needed three things which no longer exist: the Flash Player, a Windows host program and Mattel's servers. FunkeyReborn replaces all three and adds a mod loader inside the game's own movie.

    Browser (--app window)
      Ruffle 1 (AVM1): Main.swf + ModAPI, mods/*.swf, rufflehost.swf
      Ruffle 2 (AVM2, hidden): as3shell.swf = MainAS3.swf + lcrelay.swf
            |  POST /__host      |  GET files    |  WebSocket /ws    |  GET /__hub
    launcher.py (127.0.0.1:8765, Python standard library only)
      host(): rdf.py, lang.py  |  game files   |  mpserver.py      |  hub.py
            |                         |                  |                 |
      data/*/*.rdf               game folder     FunkeyServer (7777)    USB hub
                                                 only after "Join a server"

| Original part   | Replaced by                                               | Written in                        |
|-----------------|-----------------------------------------------------------|-----------------------------------|
| Flash Player    | [Ruffle](https://ruffle.rs) 0.8.0, unmodified             | Rust / WebAssembly                |
| Windows host    | `launcher/launcher.py`, started by a small native program | Python 3.10+, Go                  |
| Arkone servers  | `server/mpserver.py` and its modules                      | Python                            |
| (did not exist) | ModAPI, UI toolkit and mods                               | AS2 subset, compiled by `modc.py` |

## Start-up sequence

1.  The native starter (`launcher/native/main.go`) resolves the game folder, finds the bundled Python in `FunkeyReborn/runtime` and runs `launcher.py`.
2.  `ensure_built()`: runs `core/build.py` if `mods/mods.txt` or `Main.swf.orig` is missing. The packages are already built.
3.  `ensure_ruffle()`: downloads Ruffle from the npm registry if it is not in the package.
4.  An HTTP server binds `127.0.0.1:8765`. The port stays the same between launches because Ruffle keeps SharedObjects (the mods' settings) in browser storage, which is tied to the address.
5.  Edge, Chrome, Brave or Chromium opens with `--app=` and its own profile. The page creates the Ruffle player with `Main.swf` as root movie.
6.  In frame 1, ModAPI starts and loads each SWF of `mods.txt`. The launcher adds `rufflehost.swf` to that list on the fly, so the file on disk never mentions it.
7.  The page pings the launcher. After 12 s without a ping, the window is considered closed and everything stops.

## Patching Main.swf

A SWF is a header followed by a list of tags. The first frame ends at the first `ShowFrame` tag, and code of the main timeline is in `DoAction` tags (type 12). `patch_main()` decompresses the file, inserts three `DoAction` tags after the last one of frame 1, and compresses it again. The bootstrap therefore runs once the game's own classes exist.

    Main.swf.orig                      Main.swf
      …                                  …
      DoAction   game classes            DoAction   game classes
                                         DoAction   core.as        ModAPI
                                         DoAction   ui_base.as     drawing
                                         DoAction   ui_widgets.as  windows, lists, sliders
      …                                  …
      ShowFrame                          ShowFrame

- The original is copied once to `Main.swf.orig`, and every build starts from that copy. Two builds in a row give the same result.
- Each inserted tag starts by pushing the marker `ModSDK-bootstrap` and popping it. It does nothing at run time, but lets the patcher recognise and remove its own tags.
- Two shapes of the toolbar also get an instance name, so the widescreen mod can reach them.

## ModAPI: how a mod changes the game

AVM1 has no private members and its prototypes can be changed at run time. ModAPI relies on that: it replaces a method by a function that calls the original.

    ModAPI.hook = function (obj, name, before, after) {
        var orig = obj[name];
        if (!orig) { return false; }
        obj[name] = function (a, b, c, d, e) {
            if (before) { before(this, a, b, c, d, e); }
            var r = orig.call(this, a, b, c, d, e);
            if (after) { after(this, r, a, b, c, d, e); }
            return r;
        };
        return true;
    };

    // the "balance" event is one hook on the class of the player
    ModAPI.hook(_global.CUser.prototype, "setBalance", null,
        function (self, r, n, cur) { ModAPI.emit("balance", n, cur); });

Each mod is a separate SWF 8 loaded in its own clip (`mod_1`, `mod_2`…). Its variables belong to that clip; anything shared goes on `_global`. It subscribes with `ModAPI.on("frame" | "key" | "balance" | …)` and announces itself with `ModAPI.register()`, which puts it in the F8 menu.

## modc: the compiler

`core/modc.py` needs no Adobe tool. It is one short Python file: a regex lexer, a recursive descent parser that builds a tree of tuples, and a generator that writes AVM1 bytecode. AVM1 is a stack machine: arguments are pushed in reverse order, then their count, the object and the method name.

    ModAPI.on("balance", function (n) { label.text = n + " coins"; });

    9B  DefineFunction  "" (n)
    96    Push "label"      1C  GetVariable
    96    Push "text"
    96    Push "n"          1C  GetVariable
    96    Push " coins"
    47    Add2
    4F    SetMember
    96  Push "balance"
    96  Push 2              ; number of arguments
    96  Push "ModAPI"       1C  GetVariable
    96  Push "on"
    52  CallMethod
    17  Pop

Only a subset of the language is accepted: no `break`, `continue`, `switch`, bit operators or classes. Most of these are refused with a line number. A few (`do…while`, `try`, `delete`) are not detected and compile to something else; the SDK documentation lists them.

Worlds, Funkeys and items made in the Studio are JSON (`content.json`). At build time `core/content.py` checks them and turns them into mod code.

## Host commands and save files

The game cannot touch the disk. It sends XML through `fscommand`, and the host used to answer by setting the variable `_level0.msg`. Ruffle has no `SetVariable`, so `rufflehost.swf` exposes an `ExternalInterface` callback, `h_msg`, that does the same from the page. Requests are chained: an answer is delivered before the next command is sent.

    game      → fscommand  load  (section, name)
    page     → POST /__host
    launcher → data/<name>/<section>.rdf → rdf.decode → lang.apply
    page     ← <commands><load section="…" name="…" result="0" reason="">…</load></commands>
    game      ← h_msg → _level0.msg

| Command                  | What the launcher does                                          |
|--------------------------|-----------------------------------------------------------------|
| `load` / `save`          | Reads or writes a section of a profile or of the game database. |
| `createuser`             | Adds a row to `data/system/users.rdf`.                          |
| `loaded`                 | Answers with the id of the default Funkey (`bitybyte`).         |
| `checkupdate`            | Always "up to date".                                            |
| `as3_load` / `as3_close` | Shows or hides the second player.                               |

**RDF.** The data files are Latin-1 XML hidden by a substitution cipher: 8 tables of 256 bytes, chosen by the position of the byte modulo 8, plus a fixed header and an end block. It is obfuscation, not encryption. Saves are written to a temporary file, then moved in place, and the first save of a session keeps the previous file as `.bak`.

## Languages without touching the files

Translation happens in `load`, on the decoded XML. `lang.py` knows which attributes and tags hold text for the player. Each English text gives a key, and the key finds the translation, so the repository contains no text of the game.

    key = sha1(lowercase(collapse_spaces(english)))[:10]
    lang/fr.txt:   <key> TAB <text>

French and Spanish cover the 6,464 texts of the data files. Text drawn inside the SWFs, the mini-games and the voices are out of reach of this method.

## AS3 bridge: two players for one game

The Paradox Green games and the game makers use ActionScript 3. An AS2 movie cannot load an AS3 movie in Ruffle, and the original also used two Flash controls that talked through `LocalConnection`. Two Ruffle players do not share `LocalConnection`, so the page relays the messages.

    AS2 → AS3   Comm.lc_send.send()  (replaced by rufflehost.swf)
                → fk_lc_to_as3(method, arg)          page
                → lcrelay.swf → LocalConnection → MainAS3.swf

    AS3 → AS2   MainAS3.swf → LocalConnection → lcrelay.swf
                → fk_as3_to_as2(method, arg)         page
                → h_lc() → _level0.lc_recieve

    message     getReady() · transferData(39,000-character pieces) · callMethodAS3()

`as3shell.swf`, which holds both movies, is assembled directly in AVM2 bytecode by `as3shell.py`. The game makers of 2009 also need small fixes: `abcpatch.py` edits their AS3 methods while the launcher serves them, and the files on disk stay as they are.

## Network: the Arkone protocol

The game opens an `XMLSocket` to its original address on port 80. Ruffle's `socketProxy` option turns it into a WebSocket to `/ws` on the launcher, and the bytes arrive unchanged. Messages are XML ended by a NUL byte; what goes to a plugin carries a routing suffix.

    client → server   <tag …/>SID|BID|PID|#\0      PID plugin, BID board or game
    server → client   <h{PID}_{BID}><tag …/></h{PID}_{BID}>\0

| PID               | Service                                                                 |
|-------------------|-------------------------------------------------------------------------|
| 0, 1              | Core and users: login, accounts, friends, private messages, invitations |
| 2                 | Chat, crib visits, presence, world sync                                 |
| 7                 | Galaxy: profile save, leaderboards                                      |
| 10                | Trunk: Angus' Lab                                                       |
| 3 4 5 6 8 9 11 12 | The eight games for two                                                 |
| 13                | Ours: gifts from the admin panel                                        |
| 30–99             | Free for mods (server plugins in Python)                                |

**Local or remote.** `mpserver.py` knows nothing about HTTP: a transport gives it bytes and a function to answer. By default that transport is the WebSocket, inside the launcher. When you join a server, the launcher becomes a pipe between the WebSocket and a TCP connection to a [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer) (port 7777). Servers of the local network are found by UDP broadcast on port 7778.

## The USB hub

A toy is four resistors, one per digit. The hub (`0E4C:7288`) sends 7-byte reports when a measure changes: four 10-bit measures and a reference.

    ohms   = (measure − reference) × 100000 / (1023 − measure)
    number = a + 10·b + 100·c        d = last digit of (a + b + c)

    71 → 0x47 → id "00000047" in funkeys.rdf → Scratch

The check digit does more than detect errors: if one contact is dirty, the missing digit can be worked out from the other three. The page keeps a request open on `/__hub` and passes each change to the game.

## Security and limits

- The game's HTTP server only listens on `127.0.0.1`, and file paths cannot leave the game folder.
- Sensitive routes, such as the admin panel, need the header `X-Fk`, which another website cannot send.
- Server passwords are stored as salted PBKDF2-SHA256 (60,000 rounds). A client that sends 1 MB without ending its message is disconnected.
- Traffic to a FunkeyServer is plain TCP, without TLS. Use a VPN if you do not trust the network, and a password you use nowhere else.
- A mod runs with all the rights of the game, and a server plugin with those of the server. Install only what you trust.
- The F8 overlay is hidden while an AS3 game covers the main player. The AS3 bridge still has glitches.

## Repositories and tests

The core never depends on the SDK or on the extra mods; they find it through `FK_CORE` or `FK_GAME`.

| Repository                                                       | Contents                                                                                                     |
|------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| [FunkeyReborn](https://github.com/FunkeyReborn/FunkeyReborn)     | Patcher, compiler, ModAPI, essential mods, launcher, local server, test bench (headless Ruffle + Playwright) |
| [SDK](https://github.com/FunkeyReborn/SDK)                       | Command line `fk.py`, Studio, API reference, HD pipeline                                                     |
| [Mods](https://github.com/FunkeyReborn/Mods)                     | Extra mods and world generators                                                                              |
| [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer)     | The same server modules, standalone, with an admin panel, Docker and protocol notes                          |
| [FunkeyLauncher](https://github.com/FunkeyReborn/FunkeyLauncher) | Mirror of the launcher code with checksums, for review                                                       |

Tests run without the game on every push (GitHub Actions): compiler, codec, protocol, multiplayer games, hub readings, translations.

Fan project under the MIT license, not affiliated with Mattel or Radica. It started from [OpenFK](https://github.com/GittyMac/OpenFK) (Lako, GittyMac); the RDF format comes from [UBFunkeysRDF](https://github.com/WeNeedCoffee/UBFunkeysRDF) (Daleth). Code written almost entirely by an AI (Claude), directed and tested by a human.

The same explanation in English and French, with a drawn diagram: [how-it-works.html](how-it-works.html) (download it and open it in a browser).
