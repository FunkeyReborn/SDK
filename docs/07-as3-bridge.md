# 7. The AS3 bridge

How the four AS3 mini-games (Lillytadd Tiles, Rasteroids, and the user-level players Bomber and Recycle) are hosted,
and what the Ruffle launcher does to run them. **Status: working, but rough. Lillytadd Tiles and Rasteroids were played on a real PC; Bomber and Recycle are less tested. Expect glitches.**

## How the original game hosts AS3

* `Main.swf` (AS2) cannot run AS3, so OpenFK puts a **second Flash control** next to the first (`AS3Container`, `GameForm.cs`).
  It plays `MainAS3.swf` (in the game folder, 41 KB), which loads `games/gameAS3.swf` (or `gameUG.swf`, `chatAS3.swf`), and that one loads the
  real game (`url` in `games.rdf`, rows with `as3="1"`).
* The two sides talk through **`LocalConnection`**: AS2 → AS3 on channel `channelAS2send`, AS3 → AS2 on `channelAS2recieve`.
  A message is sent in pieces: `getReady()`, then `transferData(chunk)` (chunks of 39000 chars of `escape(xml)`), then `callMethodAS3()` / `callMethodAS2()`.
  On the AS2 side the receiver is `_level0.lc_recieve`; the sender is `Comm.lc_send` (`CCommunicator.sendViaLC`).
* The host (`flashPlayer_FSCommand`) only does the plumbing around it:

| Game says (fscommand) | Host does |
|---|---|
| `as3_load` (`Comm.openAS3Screen()`) | bring the AS3 control to the front, answer the AS2 game with `<getstaticdata />`, `<getgamedata />`, `<getugsettings />` |
| `as3_close` | answer `<leavegame />`, send the AS3 control to the back and stop it |
| `as3_setcurrentid` | call `WrapperCall("setid", …)` on the AS3 side, send it to the back |
| `as3_transit` | not an fscommand any more: `CCommunicator.sendMsg` turns it into a LocalConnection send |
| AS3 `ExternalInterface.call("as3_loaded")` | answer `<as3_loaded id="1" path="MainAS3.swf" result="0" err="" />` |

The game screen that drives all this is `games/game.swf` (screen name `game_mc`), opened by `CScreenMng.openNewScreen("game", …)`;
`CParser.parseAS3` forwards `<getstaticdata/>` etc. to it.

## What Ruffle can and cannot do (version 0.8.0 in `FunkeyReborn\launcher\ruffle`)

* An AS2 movie **cannot load an AS3 movie** (`loadMovie` of `MainAS3.swf` logs "DoABC2 tag in AVM1 movie").
* An AS3 movie **can** load an AS2 movie (`flash.display.Loader`), but the game then stalls: it sends its first `load` commands and stops,
  and `_level0` is empty of game objects. So the game stays the root movie.
* Two Ruffle players on one page do **not** share `LocalConnection`. The page relays.

## The design (`FunkeyReborn\launcher\launcher.py`, on by default, `--no-as3` turns it off)

```
 player 1 (root: Main.swf, AS2) ──fscommand──► page ──► launcher.py (host)      as3_load → js "as3_show" + 3 messages
       │  Comm.lc_send.send  (patched by rufflehost.swf)                          as3_close / as3_setcurrentid → "as3_hide"
       ▼                                                                    
   window.fk_lc_to_as3(method, arg) ───────► player 2 (root: as3shell.swf, AS3)
                                                 ├─ lcrelay.swf  (AS2)  LocalConnection ⇄ ExternalInterface "lc_in"
                                                 └─ MainAS3.swf  (AS3)  the real wrapper, unchanged
   window.fk_as3_to_as2(method, arg) ◄─────── lcrelay.swf receives channelAS2recieve
       │
       ▼  player1.h_lc(method, arg) → _level0.lc_recieve.getReady / transferData / callMethodAS2
```

* `FunkeyReborn\launcher\as3shell.py` **assembles ActionScript 3 bytecode by hand** (no Flash compiler): a `Shell extends Sprite` that adds one `Loader` per URL.
  It writes `web\as3shell.swf` (loads `lcrelay.swf` and `MainAS3.swf`). `web\lcrelay.swf` is built from a few lines of mod-language AS2.
* `host.as` (`rufflehost.swf`) gets two additions: the callback `h_lc` (AS3 → AS2) and the patch of `Comm.lc_send.send` (AS2 → AS3).
* The second player is invisible (`visibility:hidden`, no pointer events) until the host answers `as3_show`.
* With `--no-as3` the launcher answers `as3_load` with `<leavegame />` (the AS3 player is not even created).
* Debug: `?log=info` in the page address (or `console.info` lines): `[game>host]`, `[host>game]`, `[lc AS2>AS3]`, `[lc AS3>AS2]`, `[as3_loaded]`.

## Verified / not verified

| | |
|---|---|
| hand-assembled `as3shell.swf` runs, loads AS2 and AS3 children | **verified** (Ruffle 0.8.0, headless Chrome) |
| `openNewScreen("game", {id:"46"})` → `as3_load` → player 2 shown → "How to play" screen → board with a bot opponent | **verified** |
| `LocalConnection` both ways between AVM1 relay and AVM2 wrapper in one player | **verified** (`[lc AS2>AS3]` / `[lc AS3>AS2]` lines) |
| click a tile, the bot answers (score changes), leave dialog → `as3_close` → back to the zone, player 2 hidden | **verified** |
| second game started after the first one | **verified** |
| Rasteroids (id 47), Bomber (48), Recycle (49 — they need `games/bomber`, `games/recycle`, `games/ugassets`), saving scores/coins at the end of a game | **not tested** |
| sound in the AS3 player, keyboard focus switching between the two players | **not tested** |

Two bugs found on the way, worth remembering: a `LocalConnection` call must have **exactly** the argument count the AS3 method declares
(AS3 throws on extra arguments, so the relay must not pad with `undefined`), and a child element with its own `visibility` ignores the
parent's `visibility:hidden` (hide the player element itself).

## How to test a game by hand

Start `FunkeyReborn\Play_FunkeyReborn.bat`, log in, open a game from the Paradox Green world. To read the traffic, open
`http://127.0.0.1:8765/?log=info` in a browser tab and look at the console (`[game>host]`, `[host>game]`, `[lc …]`), or `FunkeyReborn\launcher\launcher.log`.
From a mod: `_level0.screenMng_mc.openNewScreen("game", {id: "46"})` opens a game directly.

## Ideas if the relay does not work

* Replace `LocalConnection` by direct calls: patch `MainAS3.swf` / `gameAS3.swf` (change the strings `channelAS2send` / `lc_in`) is not needed, but the AS3 `CCommunicatorAS3`
  could be rewritten to use `ExternalInterface` only (bytecode patch).
* Write the AS3 game wrapper in AS2 (`MainAS3` is only a 41 KB message pump) and run the real AS3 games alone in player 2.
* Run the original OpenFK (`Flash.ocx`) for AS3 games only.
