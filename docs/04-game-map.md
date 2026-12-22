# 4. Map of the game

What U.B. Funkeys is made of, how it starts, who talks to whom, and where to hook in.
Everything here was read from the real files (`Main.swf`, the RDF data, the OpenFK source) or checked
by running the game in the test bench (see [01-getting-started](01-getting-started.md#test-bench)).
Where something is a guess it says so.

Contents: [Big picture](#big-picture) · [Folders](#folders-of-the-game) · [The AS2 code](#the-as2-code-in-mainswf)
· [Boot](#boot-sequence) · [Host protocol](#the-host-protocol) · [Screens](#screens-and-the-zone) · [Classes](#classes-worth-knowing)
· [The zone clip tree](#the-zone-clip-tree) · [AS3 mini-games](#the-as3-part) · [Online services](#online-services-that-no-longer-exist)

---

## Big picture

```
 ┌────────────────────────────── host (a program that runs Flash) ──────────────────────────────┐
 │  UBFunkeys.exe (original)  |  OpenFK.exe (C#, Flash.ocx)  |  launcher/launcher.py (browser)     │
 │  - reads / writes Game\data\*.rdf        - answers the game's commands (fscommand)           │
 │  - tells the game which Funkey is plugged in ("bitty byte")                                  │
 └──────────────┬───────────────────────────────────────────────────────────────▲───────────────┘
        fscommand("<commands>…")                                   SetVariable("msg", "<xml/>")
                ▼                                                               │
 ┌──────────────────────────────  Main.swf  (ActionScript 2, Flash 8, 800×600)  ─────────────────┐
 │  CCommunicator ─ CParser ─ CUser ─ CDataMng ─ CScreenMng ─ CPopupMng ─ CToolBar ─ CQuestMng …  │
 │  loads the other SWFs:  zones/…  funkeys/…  items/…  stores/…  games/…  misc/…  crib/…         │
 │  ┌───────── FunkeyReborn core ─────────┐                                                   │
 │  │ ModAPI + UI, loads Game\mods\*.swf      │  ← patched into Main.swf by tools/build.py        │
 │  └─────────────────────────────────────────┘                                                   │
 └────────────────────────────────────────────────────────────────────────────────────────────────┘
```

* **Flash 8 / ActionScript 2.** The whole game logic is one big AS2 movie, `Main.swf` (about 1.6 MB, 1641 tags).
  It runs at **800×600, 30 fps**.
* **The game has no server any more.** It was made to talk to Mattel's servers; the host fakes the few answers
  the game needs (see [Host protocol](#the-host-protocol)). Everything is stored in plain files.
* **Mods run inside the game.** `tools/build.py` inserts a bootstrap (`ModAPI`, `UI`) into `Main.swf`; at start
  it reads `mods/mods.txt` and `loadMovie`s every listed `.swf`. A mod is just a SWF that contains one block of
  ActionScript and runs in the same VM, so it can read and change every `_global` class and every clip.

## Folders of the game

Paths the game itself uses (constants set at the top of `Main.swf`, all relative to the game folder):

| Folder | Contents | Constant |
|---|---|---|
| `data/system/*.rdf` | The game's database (zones, items, Funkeys, shops, quests…). Listed in `index.rdf`. | – |
| `data/<profile>/profile.rdf` | One save file per player (`.bak` kept by the Ruffle launcher). | – |
| `zones/` | One folder-ish per world: map tiles `xxx_map/r_c.jpg`, props, `Zone.swf` | `PATH_ZONE` |
| `funkeys/` | One SWF per Funkey (`scratch.swf`, `scratchR.swf` rare, `scratchV.swf` very rare) | `PATH_BITTY` |
| `items/` | Crib item SWFs (`485.swf` and its icon `485_i.swf`) | `PATH_ITEMS` |
| `stores/` | Shop SWFs (`lotus.swf`…) | `PATH_STORE` |
| `games/` | The 49 mini-games (`BlossomBoogie.swf`…) | `PATH_GAME` |
| `misc/` | Popups, screens (`Station.swf`, `MainMenu.swf`), codex pages `codex/pageN.png`, sounds | `PATH_MISC` |
| `crib/` | Crib room layouts | `PATH_CRIB_LAYOUT` |
| `mods/` | **FunkeyReborn**: `mods.txt` + compiled mods + `icons/` | – |
| `hd/`, `hd_original/`, `hd_upscaled/` | HD pipeline (this project) | – |

> Many files called `.png` / `.jpg` in `zones/` are actually **Flash movies** (header `FWS`/`CWS`).
> The map tiles `xxx_map/r_c.jpg` are SWFs holding one JPEG. Check the first 3 bytes, not the extension.

Other files in the game folder: `Main.swf` (patched), `Main.swf.orig` (the original, kept by `build.py`),
`UBFunkeys.exe` (original host), `OpenFK.exe` (open source host), `Flash.ocx` (Flash player used by both).

## The AS2 code in Main.swf

All classes are `_global.X` (old style, `X.prototype.method = function`). Counts come from the bytecode.
The bulk is **not** the game: it is libraries.

| Group | What | Where to look |
|---|---|---|
| **The game** | `CUser`, `CDataMng`, `CScreenMng`, `CScreen`, `CPopupMng`, `CPopup`, `CToolBar`, `CParser`, `CCommunicator`, `CQuestMng`, `CUserTrunk`, `CChatMng`, `CChatPluginMng`, `CSoundFX`, `CCursor`, `CHardware`, `CHintHud`, `CMessageMng`, `CPromotion`, `CVersion`, `CLogger` | [Classes](#classes-worth-knowing) |
| Server plumbing (dead) | `Arkone.*` (`CArkoneApplication`, `CArkoneService`, `CUserPlugin`, `CTrunkPlugin`, `CChatPlugin`…), `connect.CCommUgg` | [Online services](#online-services-that-no-longer-exist) |
| UI components | `mx.*` (Macromedia Flash components: ComboBox, List, ScrollPane…), `controls.*` (the game's own widgets and popups) | rarely useful |
| Libraries | `org.as2lib.*` (logging, collections, exceptions), `utils.*` (XML, storage, delegates), `com.potapenko` | ignore |

Useful facts:

* **`_level0`** is the root. Verified at run time, it holds the objects `User` (`CUser`), `Comm` (`CCommunicator`),
  `Parser` (`CParser`), `MsgMng` (`CMessageMng`), the clips `screenMng_mc`, `popupMng_mc`, `toolBar_mc`,
  `chatMng_mc`, `cursor_mc`, `version_mc`, and the string variable `msg` (the mailbox from the host).
  FunkeyReborn adds `__modapi` (the overlay, depth 9 990 000).
* **Everything is data driven.** `CDataMng` (`User._DataMng`) loads the RDF files and gives them out:
  `getZoneData(id)`, `getFunkeyData(id)`, `getItemData(id)`, `getMartData(id)`, `getGameData(id)`…
  Each answer carries its XML node (`.xmlData`).
* **Logging.** `_global.CLogger.trace(msg)` (and `debug/info/warning/error/fatal`) is what the game prints. The F8
  menu's *Log* tab hooks it.

## Boot sequence

1. Host starts the Flash player on `Main.swf`.
2. Frame 1 script (tag 822) creates `Comm` (`CCommunicator`), `Parser` (`CParser`), `MsgMng`, sets the path
   constants, watches `_level0.msg` (`Comm.onMsgReceive`) and opens a `LocalConnection` (`lc_recieve`) for the
   old wrapper. ← **FunkeyReborn's bootstrap is inserted right after this script** (before the first frame is shown).
3. The game sends `<load section="…" name="system">` for the start files, the ones flagged `l="1"` in `index.rdf`
   (options, config, users, items, funkeys, messages, sounds, gamerooms, games, marts, milestones, helps, guide,
   promocodes, zones, profile, crib, chat, voc, quests, trunk_main). The host answers with the decoded XML.
   The others (`l="0"`: one file per zone, `trunk`, `ss_rooms`, `fteller`, `sphinx`, `bomber`) are loaded when needed.
4. The intro / main menu (`openNewScreen("main_menu")`), the login popup (users come from `users.rdf`).
5. On login the host sends the player's `profile.rdf`; `CUser.onUserLogin` builds everything and the game opens
   the player's world: `openNewScreen("zone", {id:"city", …})`.
6. The host tells the game which Funkey is "plugged in": `<bitybyte id="FFFFFFF000000000"/>` (the 8 hex digits of
   the Funkey id followed by `00000000`). Without it you are not "inside" a Funkey. `CUser.setBittyByte(id)`
   does the same from inside the game.

The SDK fires `ready` once every mod has been *requested* (mods themselves load asynchronously, a few frames
later: use `ModAPI.on("ready")` only for things that do not need another mod, or wait with a `frame` counter).

## The host protocol

The game talks to its host with `fscommand("…", "<commands><tag …/></commands>")` and the host answers by
setting the AS2 variable `msg` to an XML string (also wrapped in `<commands>`). The tags the game sends
(`CCommunicator.send*`) and what the host must do. The first 12 are what the Ruffle launcher implements
(`launcher/launcher.py`, function `host`); the OpenFK equivalent is `GameForm.flashPlayer_FSCommand`.

| Game → host | Answer | Notes |
|---|---|---|
| `load section name` | `<load section name result="0">XML</load>` | reads `data/<name>/<section>.rdf` (or `.xml`) |
| `save section name …` | – | writes `data/<name>/<section>.rdf` (keeps a `.bak`) |
| `createuser …` | – | adds a line to `data/system/users.rdf` |
| `loaded` | `<bitybyte id="FFFFFFF000000000"/>` | "the game is ready" → plug the U.B. Funkey |
| `checkupdate` / `loadupdate` / `checktrunkupdate` | `result="0"` | "everything is up to date" |
| `fullscreen 0/1` | – | host switches mode |
| `radicaclose` | `<radicaclose/>` | quit |
| `log`, `staticstorage` (get/set/delete), `netcommands`, `readytorecieve` | – | ignored / local storage |
| `as3_load`, `as3_close`, `as3_setcurrentid` | see [AS3](#the-as3-part) | the AS3 side of the game |

`CParser` has one handler per kind of answer: `parseLoad`, `parseSave`, `parseCreateUser`, `parseBittyByte`,
`parseRightClick`, `parseOpenDialog`, `parseCheckUpdate`, `parseProgress`, `parseLoadUpdate`, `parseCheckTrunkUpdate`,
`parseRegisterCrib`, `parseSaveCrib`, `parseLoadCrib`, `parseStatistics`, `parseError`, `parsePing`, `parseVersion`,
`parsePostCards`, `parseClosedURL`, `parseAS3` (the XML tag is the lower-case name, e.g. `bitybyte`, `load`,
`checkupdate` as seen above). You can **inject an answer from a mod** the same way the host does: `_level0.msg = '<bitybyte id="00000026' + '00000000"/>'`
(the F8 menu does exactly this to change Funkey when no zone is open).

Files are **RDF** ("rdf" = XML, Latin-1, with a simple obfuscation). `tools/rdf.py` has `decode(bytes)->str`
and `encode(str)->bytes`; see [05-data-formats](05-data-formats.md).

## Screens and the zone

`_level0.screenMng_mc` (`CScreenMng`) keeps a stack in `screen_array`. A screen is a `CScreen` with
`type` (`"zone"`, …), `oParams` (what it was opened with), `container` (the loaded SWF's root clip),
`isActive`, `isVisible`.

| Call | Does |
|---|---|
| `openNewScreen(id, params)` | `id` is `"main_menu"`, `"zone"` (params `{id:"lava", to:"lava", path:""}`), `"crib"`… **Ignored while a zone screen already exists**: close it first with `closeScreen(getScreenByType("zone"))` (that is what `CheatMenu.reloadZone` does). |
| `openStore(name, data, access, zone, isMega)` | a Funkey shop; `data` = `User._DataMng.getMartData(id).xmlData` |
| `openCarMart / openStation / openLabs / openSlideRoom / openCrib` | special rooms |
| `getScreenByType("zone")`, `getTop()`, `getLast()`, `closeAll()`, `closeScreen(s)` | stack handling |

Popups are `_level0.popupMng_mc` (`CPopupMng`): `openPopup(kind, msg, time, okObject, okEvent, okArg, okFun, sound)`,
`openSmartPopup(id, params)`, `openMilestonePopup(id, zone, …)`, `closeAll()`… The little toast text in the
toolbar is `toolBar_mc.showMessage(msg, time)`.

**Teleport recipe** (works, used by the F8 menu): make sure the current Funkey has access to the zone
(`CheatMenu.hasAccess`), then close the current zone screen and `openNewScreen("zone", {id:z, to:z, path:""})`.

## Classes worth knowing

Method lists below are the real ones (argument names come from the bytecode). Arguments named `__x` are private
by convention but nothing stops you calling them.

### `_level0.User` — `CUser` (137 methods; the player)

* **Identity / saves:** `getName()`, `getUserId()`, `getProfileId()`, `saveProfile()`, `forceSaveProfile()` (writes `profile.rdf` through the host), `data_xml` (the profile XML, an AS2 `XML` object).
* **Money:** `getBalance(cur)`, `setBalance(n, cur)`, `changeBalance(n, cur)` with `cur` = `"coins"` or `"coconuts"`. Fields `nBalance`, `nCoconuts`.
* **Funkey:** `setBittyByte(id)`, `getBittyByte()`, field `oBittyByte` = `{id, name, url, rarity, series, mega, xmlData, …}`.
* **Items:** `addItem(id, cnt)`, `removeItem(id, cnt)`, `findItem(id)`, `getItems()`, `buyItem(id, cnt, cur)`, `addAllItem(cnt)`. (A faster bulk version is `ModAPI.giveItems`.)
* **Progress:** `addGame/findGame/updateGame/completeGame`, `addMilestone/findMilestone`, `addTrophy/findTrophy/getTrophies`, `updateHighScore`, `saveGameScore`, shards/gems (`addShard`, `hasShard`, `getGemCount`, `hasGem`), `setQuest/getQuest`.
* **World state:** `getMap/setMap(zone, tiles)` (the "explored" map), `addRemovedObject(zone, id, type, kind)` (objects the player already picked up), `setActivityBridge/setStoneUsage/setOpenGate`, `hasTalisman/setTalisman`, `hasPineapple/setPineapple`, `hasCar/setCar`, `hasPhone/setPhone`.
* **Crib:** `getCrib/setCrib`, `getSaveCribs`, `setSaveCrib`, `setDirtLevel(n)/getDirtLevel()` (0 clean … 5 filthy), `setCleaning`, `getCribName`.
* **Statistics:** `addStats`, `getStats`, `getProfileStats`, `getPlayTime`; sub-object `stats_cls` (`CUserStatistics`).
* **Other objects it owns:** `_DataMng` (the data manager), `_Trunk` (`CUserTrunk`: the paid "trunk" items), `itemsDP_cls` (`CUserItemDataProvider`).

### `User._DataMng` — `CDataMng` (the database)

Getters for every table: `getZoneData(id)`, `getZonesAll()`, `getFunkeyData(id)`, `getFunkeysAll()`,
`getNormalFunkeyByName(name)`, `getItemData(id)`, `getItemsAll()`, `getItemsByCat(type)`, `getGameData(id)`,
`getGamesAll()`, `getMartData(id)`, `getMartsAll()`, `getGameRoomData/getChatRoomData/getSSRoomData`,
`getMilestoneData`, `getPostCardData`, `getSoundData/getMusicData`, `getTrophyData`, `getHelpData`,
`getFamiliarData`, `getJammerData`, `getMoodData`, `getCribRoomData`, `getLootData`, `getTrunkData`,
`getParams(id)`. Loading: `loadFile(id, params)`, `loadStartFiles(list)`, `parse*Data(xml)` (one per table).
The returned objects have `.xmlData` (the original node) plus the attributes as fields.

### `CScreenMng`, `CScreen`, `CPopupMng`, `CPopup`, `CToolBar`

See [Screens](#screens-and-the-zone). `CToolBar` (`_level0.toolBar_mc`) is the HUD: `showBalance(str)`,
`showName(str)`, `showCoconut(bool)`, `showMessage(msg, time)`, `setVisibleBtn(flag)`, `showBtomHUD()`,
`hideBtomHUD()`, `blockAllBtn(bool)`, `hideMap()`, `isCribOpen()`, `isChatHUDAvailable()`.
Its clips: `balance_txt`, `name_txt`, `head_mc` (your Funkey's face), `btnMap`, `btnCrib`, `btnMyStaff`,
`volume_btn`, `mainMenu_btn`, `chat_btn`, `coconut_mc`, `map_mc`, `hud2_mc`, `__bar_mc` (named by build.py).

### `CQuestMng` (`quests.CQuestMng`) — the 14 quests of `quests.rdf`

`getQuestByID(id)`, `getActiveQuests()`, `startQuest/failQuest/completeQuest(data)`, `rewardUser`,
`addQuestItem/removeQuestItem/checkQuestItem`, `addQuestBot/walkQuestBot/removeQuestBot`, `openPortal`, `openObject`,
`checkEvent/checkAction(xml)`, `openQuestPopup(params)`. Quests are XML scripts: events (`<event name loc>`)
trigger actions (`accept`, `show`, `decline`). Eight quest types: Delivery, Fetch, Information, Scavenger,
Donation, Escort, Job, Progress.

### `CParser`, `CCommunicator`

`CCommunicator` = the sender: `sendMsg(xml)`, `loadData(user, section, folder)`, `saveData(user, section, data, folder)`,
`saveOptions(xml)`, `sendLoaded()`, `sendFullScreen(flag)`, `sendRegisterCrib/sendSaveCrib/sendLoadCrib`,
`transitToAS3Game(xml)`, `openAS3Screen()`, `closeAS3Game()`. `CParser` = the receiver (`parseLoad`, `parseBittyByte`…).
Hooking `_level0.Comm.sendMsg` (with `ModAPI.hook`) lets a mod *see* everything the game tells the host.

### Others

* `CHardware` – the "is a Funkey plugged in?" logic (`checkNewFunkey`, `funkeyIsConnected(code, type)`).
* `CSoundFX` – sound effects (`init(id, ext)`, `playSound(loops)`, `setVolume`, `fade`).
* `CCursor` – the game's custom mouse cursor (`setCursor(name)`, `setActive(flag)`). The SDK switches it off
  while the mouse is over a mod window (`ModAPI.capture`).
* `CChatMng` / `CChatPluginMng` / `CChatBubble` – chat phrase menus, `CChatBubble(text, funkey, crd)` draws a speech bubble.
* `CUserTrunk` – the "trunk" (extra loot that was sold through the web store): items, cleanings, rooms, familiars, jammers, moods.
* `CPromotion` – promo codes (`showPromoCodePrize`, `ultimatePromocode`; codes are in `options.rdf`).
* `CVersion` – the version label (`_level0.version_mc`: `showVersion`, `hideVersion`).

## The zone clip tree

When a world is open, `screenMng_mc.screen_array[i]` has `type == "zone"` and:

```
screen.container                  – root of the loaded Zone.swf
  .container                      – "the zone": this is the clip mods tint / decorate  (has grid_mc)
      .grid_mc                    – isometric grid: xNodes/yNodes, nodeWidth/nodeHeight, busy_array, pathFinder, path_mc
      .layout_mc                  – map tiles mc_<row>_<col>, tiles_array, nTileWidth/Height, nViewWidth/Height, nZoneWidth/Height
      .xmlData                    – the zone's RDF node (layout, objects, bots, …)
      .sZone / .sId               – zone id ("city", "lava", …),  .oParams  – how it was opened
      .portals_array .henchmen_array .natives_array .cars_array …   (live objects)
      .talisman_mc  .coconutTrees_arr  …
```

Detect "is a zone": `c = screen.container.container; if (c.grid_mc) …` — that is what DayNight, Weather and
Seasons do, every few frames, then build their layer inside `c` so it disappears with the zone (and never covers
the HUD or the shops).

## The AS3 part

Some mini-games (Paradox Green, user-made levels "UGG") were written in **AS3**, which cannot run inside the AS2
movie. The original host loads `misc/MainAS3.swf` in a second Flash control and bridges the two (`as3_load`,
`as3_transit`, `as3_loaded`, `WrapperCall`). Consequences for modding:

* a mod (AS2) cannot see inside an AS3 game, and its overlay is hidden while one is on top;
* the Ruffle launcher answers `as3_load` with `<leavegame/>` unless started with `--no-as3`; the bridge that hosts the AS3 games is described in [07 – The AS3 bridge](07-as3-bridge.md).

## Online services that no longer exist

`config.rdf` still points at `funkeys.mattel.com` (host, store, trunk store) and an "Arkone" chat/user/trunk
server (`a1.mattel.com`, plugin ids 1–8+). They are dead. The game works offline because the host answers the few
`load/save/update` commands itself and **the plugins never connect** (buddy list, chat, trunk purchases,
multiplayer games, user levels are therefore unavailable). A mod that wanted a real multiplayer would have to
replace `CArkoneApplication`/`CArkoneService` (their methods are listed in the bytecode: `connect`, `send2server`,
`registerPlugin`, `sendJoinRoom`, …).

---

Next: [05 – Data formats](05-data-formats.md) · [06 – Cookbook](06-cookbook.md)
