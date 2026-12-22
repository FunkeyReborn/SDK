# 6. Cookbook

Short recipes. Each one says how it was checked: **verified** = run in the real game under the test bench,
**untested** = read from the game code, call it and look at the log.
Remember the [language limits](02-language.md): no `break`/`continue`/`switch`/`try`/`do…while`.

## React to a key

```js
ModAPI.on("key", function (code) {
    if (code == 121) { /* F10 */ }          // F8=119 (mod menu), F9=120 (taken by examples), F10=121
});
```
*Verified.* Pick keys that are not used by the menu or by other mods (grep `code ==` in `mods\`).

## Know when the player changes zone  (verified)

```js
ModAPI.hook(_global.CScreenMng.prototype, "openNewScreen", function (self, a, b) {
    var p = a;                                   // first argument = the params object
    if (p.id == "zone") { CLogger.trace("entered zone " + p.id); }
}, null);
```
`openNewScreen` gets `"main_menu"`, `"zone"` (the zone name is in the params) and `"crib"`. See `examples\zone_diary.as`
for the exact argument handling — copy it from there rather than from here.

## Know when the Funkey changes  (verified)

```js
ModAPI.hook(_global.CUser.prototype, "setBittyByte", function (self, bb) { /* bb = Funkey data */ }, null);
```

## Coins

```js
ModAPI.addMoney(500);                 // verified (this is what the cheat menu uses)
ModAPI.on("balance", function (amount, currency) { … });   // fires whenever the balance changes
```

## Read game data (Funkeys, items, zones…)  (verified for the first two)

```js
var dm = _level0.User._DataMng;           // CDataMng
var fk = dm.getFunkeyData("00000047");    // { name, rarity, url, … }   (8-hex id, no trailing zeros)
var it = dm.getItemData("485a");          // { name, … }
```
The data classes only exist once the player is logged in: guard with `CheatMenu.hasUser()`
(it just tests `_level0.User.data_xml`).

## Switch Funkey

```js
// inside a zone: the game's own method
_level0.User.setBittyByte(dataObject);
// from anywhere (title screen included): act as if the base had sent the Funkey
_level0.msg = '<bitybyte id="' + id + '00000000"/>';     // 8 hex + 8 zeros = 16 hex chars
```
*Verified, this is what F8 → Funkeys does.* Look at `cheatmenu.as` (`fkSet`) for the complete version.

## Go to a zone

```js
CheatMenu.goZone("lava");     // verified. Closes the current zone screen and opens the new one.
```
Zone names are the keys of `zones.rdf` (see [05](05-data-formats.md)). Your own zones: add them to `zones.rdf`
(`tools\make_zone.py`, `make_park.py`, `make_ashen.py` show how) and then use the same call.

## Show a message

```js
_level0.toolBar_mc.showMessage("Hello", 5);    // untested visually: the call runs without error; watch the toolbar
CheatMenu.toast("saved");                      // only visible while the F8 menu is open
```

## Persist your own settings

```js
var so = SharedObject.getLocal("mymod");        // one name per mod
var on = so.data.on;                            // undefined the first time
so.data.on = true;  so.flush();
```
Stored by the player, so keep the launcher address stable (see [01](01-getting-started.md#settings-are-kept-per-address)).
Use unique names (`modsdk_menu`, `modsdk_diary` are taken).

## Save into the player's profile (travels with the save file)

```js
// create the node with your own XML document, append it under the profile root, then ask the host to write profile.rdf
var u = _level0.User;
var doc = new XML();                                   // factory for nodes (as Cribs.doc does)
var n = ModAPI.child(u.data_xml, "mymod");             // find it if it already exists
if (!n) { n = doc.createElement("mymod"); u.data_xml.appendChild(n); }
n.attributes.score = "12";
ModAPI.saveProfile();
```
*Verified pattern:* the Cribs mod (`Cribs.store` in `mods\cribs.as`) stores `modsdk-cribs` this way and the game keeps unknown nodes when it saves.

## Draw on a zone (tint, particles, props)  (verified in Seasons / DayNight)

```js
var c = screen.container.container;             // the zone clip, from the screen opened by openNewScreen
if (c.grid_mc) {                                // really a zone?
    var l = c.createEmptyMovieClip("se_mc", 98900);   // high depth = over the scenery
    l.beginFill(0x203060, 30); l.moveTo(0,0); l.lineTo(800,0); l.lineTo(800,600); l.lineTo(0,600); l.endFill();
}
```
Look at `Seasons.build` for particles and at `DayNight` for `Color` transforms. The layer is destroyed with the zone, so
rebuild it on each `openNewScreen`.

## Open a shop

```js
var m = _level0.User._DataMng.getMartData(id).xmlData;   // id from marts.rdf
_level0.screenMng_mc.openStore(…);                       // untested: arguments → read CScreenMng.openStore / openCarMart in 04
```

## Wait for another mod

Mods load in `mods.txt` order but start in parallel. Do not read another mod's global at load time:

```js
ModAPI.on("frame", function () {
    if (_global.Seasons && !started) { started = true; /* use it */ }
});
```
(Declare `var started = false;` above. This is the pattern used between `cheatmenu` and the other mods.)

## Patch game data on load  (idea, untested)

Hook the `CDataMng.parse*Data` methods ([04](04-game-map.md#user_datamng--cdatamng-the-database)) to edit rows after they are decoded (prices, rarities…).
Try with `CLogger.trace` first to check the argument shape. The alternative that is known to work: edit the `.rdf` files with
`tools\rdf.py` before launching.

## Publish a mod

Ship `mods\yourmod.as` + a line for `mods.txt`. Players run `fk.py build (or FunkeyReborn\Rebuild_mods.bat)` (or you ship the `.swf`).
Keep `ModAPI.register({name, version})` so it shows in F8 → Mods, and avoid touching globals that are not yours.
