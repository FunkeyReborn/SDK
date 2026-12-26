# 3. API reference

Everything a mod can call. `ModAPI` and `UI` are global (`_global`) as soon as `Main.swf` has started; they are
defined in `src/core.as`, `src/ui_base.as` and `src/ui_widgets.as` (read them: they are short and commented).
Anything not listed here is a game class: see [04 – Map of the game](04-game-map.md).

Contents: [Events](#events) · [ModAPI](#modapi) · [Hooks](#hooks) · [Profile and money](#profile-and-money) · [Overlay and input](#overlay-and-input)
· [UI toolkit](#ui-toolkit) · [Shared services of the bundled mods](#shared-services-of-the-bundled-mods) · [Build placeholders](#build-placeholders)

---

## Events

`ModAPI.on(name, fn)` – `fn` is called with the arguments below. Several mods can listen to the same event.
`ModAPI.emit(name, a, b)` fires an event (yours too: any string is a valid event name).

| Event | Args | When |
|---|---|---|
| `ready` | – | once, after the SDK asked for all the mods (the mods themselves finish loading a few frames later) |
| `frame` | – | every frame (30 per second). **Keep the handler cheap**; throttle with a counter (`n++ ; if (n % 3 != 0) return;`) |
| `key` | `code` | a key went down (`Key.getCode()`: F8 = 119, F9 = 120, F10 = 121, PageUp = 33, PageDown = 34, A–Z = 65–90, digits = 48–57, Esc = 27, Space = 32) |
| `balance` | `amount, currency` | `User.setBalance` ran (`currency` is `"coins"` or `"coconuts"`; `amount` is the new value) |
| `wide` | – | the widescreen mod measured a new window width (`ModAPI.ex` changed) |
| `lang` | – | the menu language changed (`I18n.lang`) |
| `login` | `name` | the player was logged in automatically on the current server (`ModAPI.net.logged()` is now true) |
| `hub`, `hubunknown` | `FKHub` / `id` | the real USB hub changed (`_global.FKHub`: `state`, `toy`, `id`); a toy with no Funkey in the game was put on it |
| `ifunk` | | iFunk was turned on or off, or another song starts (`FunkeyTools.on`, `FunkeyTools.playing()`) |
| `gift` | `gift` | a gift from the server's admin was added to the save (`gift.id`, `.coins`, `.nuts`, `.items`, `.fam`, `.text`) |
| `net` | – | once, when the game's server connection object exists and `ModAPI.net` is hooked in (see [Server plugins](08-server-plugins.md)) |

Order of loading: `mods/mods.txt` is read top to bottom, each line `loadMovie`d. They load asynchronously so two mods
can finish in either order. **Never assume another mod's global exists when your script starts**: test it
(`if (_global.CheatMenu) {…}`) or do the work later, inside a `frame`/`key` handler.

## ModAPI

| Call | Returns | Notes |
|---|---|---|
| `ModAPI.version` | `"1.0"` | |
| `ModAPI.register({name, version, onRegister})` | – | puts the mod in the list shown by *F8 → Mods* (name and `"vX.Y"`); `onRegister()` is called right away |
| `ModAPI.modList` / `ModAPI.mods[name]` | array / object | what has been registered |
| `ModAPI.log(s)` | – | `trace("[ModAPI] " + s)` |
| `ModAPI.on(ev, fn)` / `ModAPI.emit(ev, a, b)` | – | see [Events](#events) |
| `ModAPI.hook(obj, "method", before, after)` | `true` / `false` | see [Hooks](#hooks) |
| `ModAPI.user()` | the `CUser` (`_level0.User`) | `undefined` before the game has created it |
| `ModAPI.top` | the overlay clip | everything of the SDK is drawn here, above the game (depth 9 990 000) |
| `ModAPI.depth` | number | counter used to hand out depths; `ModAPI.newClip` / `UI.label` increment it. Never reuse a depth |
| `ModAPI.anims` | array | push any object with a `tick()` method: it is called every frame (widgets use it for animations) |
| `ModAPI.trim(s)`, `ModAPI.child(xmlNode, name)` | | small helpers (the second finds a child node by name) |
| `ModAPI.net.send(id, xml, bid)` / `ModAPI.net.on(id, tag, fn)` / `ModAPI.net.online()` | | talk to server plugins: see [Server plugins](08-server-plugins.md) |
| `ModAPI.addCode(code, coins, items)` / `ModAPI.redeem(code)` / `ModAPI.hasCode` / `ModAPI.codeUsed` | | promo codes: see [Content without code](09-content-without-code.md) |
| `ModAPI.loadMod(path)` | – | `loadMovie` one more mod at run time (`"mods/x.swf"`) |

## Hooks

```js
ModAPI.hook(object, "methodName", before, after);
//   before(self, a, b, c, d, e)          – runs first; cannot cancel the call or change the arguments
//   after (self, result, a, b, c, d, e)  – runs after; `result` is what the method returned
```

* `object` is usually a class prototype (`_global.CUser.prototype`, `_global.CScreenMng.prototype`) so it affects all
  instances; or one live object (`_level0.User`, `_level0.Comm`). Returns `false` if the method does not exist.
* Up to **5 arguments** are forwarded.
* Pass `null` for the half you do not need. Hooks stack: hook the same method from two mods and both run.
* Verified: `ModAPI.hook(_global.CScreenMng.prototype, "openNewScreen", null, function (self, r, id, params) {…})` fires on
  every screen change (`"main_menu"`, `"zone"` with `params.id`, `"crib"`…);
  `ModAPI.hook(_global.CUser.prototype, "setBittyByte", null, function (self, r, id) {…})` fires on Funkey change.
* To **replace** a method completely, assign it yourself (`_global.CUser.prototype.getBalance = function (cur) {…}`);
  remember the original first if you still need it.

## Profile and money

| Call | Notes |
|---|---|
| `ModAPI.getMoney()` / `setMoney(n)` / `addMoney(n)` | coins; changes are live (the HUD updates) |
| `ModAPI.getCoconuts()` / `setCoconuts(n)` | coconuts |
| `ModAPI.giveItem(id)` | adds one item (`"113g"`) to the profile XML; `true` if it was new. Not visible until the profile is reloaded |
| `ModAPI.giveItems([ids])` | many ids, then saves; returns how many were added. All ids: `src/item_ids.txt` (2 675) |
| `ModAPI.setFunkey(id)` | the player becomes this Funkey (8 hex digits of `funkeys.rdf`), in a world or in the main menu |
| `ModAPI.saveProfile()` | `User.forceSaveProfile()` → the host writes `data/<profile>/profile.rdf` |

For anything else use the `CUser` methods (list in [04 – Map of the game](04-game-map.md), section *CUser*): `addItem`, `setBittyByte`, `setDirtLevel`, `addMilestone`, `setQuest`…
The profile XML is `ModAPI.user().data_xml`.

## Overlay and input

Your drawings must live under `ModAPI.top` (or a clip inside it). The game's own clicks keep working underneath.

| Call | Notes |
|---|---|
| `ModAPI.newClip(parent, name, x, y)` | empty clip with a fresh depth |
| `ModAPI.rect(mc, x, y, w, h, color, alpha)` / `ModAPI.frame(mc, x, y, w, h, color, thick)` | filled / outlined rectangle |
| `ModAPI.text(parent, name, x, y, w, h, str, size, color)` | a text field (font `_sans`); `ModAPI.input(…)` = a digits-only input box |
| `ModAPI.button(parent, name, x, y, w, h, label, fn)` | the old green button; use `UI.button` |
| `ModAPI.draggable(handle, target)` | dragging `handle` moves `target` |
| `ModAPI.capture(clip)` | while the mouse is over `clip`, the game's custom cursor is switched off and the system cursor shows (windows built with `UI.window` do it already) |
| `ModAPI.shown(clip)` | `true` if the clip and all its parents are visible |
| `ModAPI.setQuality("HIGH"/"MEDIUM"/"LOW"/"BEST")`, `ModAPI.sharpen(bool)`, `ModAPI.setScale(mode)` | rendering options |
| `ModAPI.ex` | extra stage width on each side (px) when the window is wider than 4:3 (set by the widescreen mod, `0` otherwise) |

**Clicks are not handled by `onPress` on your clips.** One global mouse listener hit-tests the registered buttons,
sliders and drag handles (top-most first). It exists because the game's cursor and `startDrag` interfere with
normal Flash mouse events. So: create buttons with `UI.button`/`UI.toggle`/`UI.slider` (they register themselves);
do not set `onPress` on a clip that sits over the game and expect it to work everywhere. `ModAPI.modal` (a visible
clip) swallows clicks outside itself (used by dropdown lists).

## UI toolkit

The look of the F8 menu: dark cards, one accent colour. Coordinates are in pixels of the 800×600 stage
(inside a window they are relative to the clip you pass).

### Palette and helpers

`UI.C` = `{ bg, side, card, field, hover, line, text, muted, accent, accent2, bad, ok }` (numbers like `0x6C5CFF`).
`UI.FONT = "Segoe UI"`. `UI.mix(c1, c2, t)` blends two colours (`t` 0..1). `UI.fmt(n)` → `"100 000"`. `UI.num("12")` → 12.

### Shapes (draw on any clip, then `clear()` it to redraw)

| Call | |
|---|---|
| `UI.fill(mc, x, y, w, h, radius, color, alpha)` | rounded filled rectangle |
| `UI.grad(mc, x, y, w, h, r, color1, color2, alpha)` | vertical gradient |
| `UI.stroke(mc, x, y, w, h, r, thickness, color, alpha)` | rounded outline |
| `UI.dot(mc, x, y, r, color, alpha)` / `UI.circle(mc, x, y, r)` | disc / path of a circle |
| `UI.hline(mc, x, y, w, color, alpha)` | 1 px line |
| `UI.icon(mc, kind, cx, cy, size, color)` | line icons: `coin nut box monitor gear cross search chevron arrow swap check sun bolt` |

### Text

`UI.label(parent, name, x, y, width, text, size, color, bold, align)` → the `TextField` (`align`: `"left" | "center" | "right"`; change with `.text`, `.textColor`).
`UI.note(parent, name, x, y, w, h, text)` → wrapped muted paragraph.

### Widgets

| Call | Returns / callback |
|---|---|
| `UI.button(parent, name, x, y, w, h, label, fn, kind)` | `kind`: `"primary"` (accent), `"secondary"`, `"ghost"`, `"tab"`, `"close"`. `fn` is called with `this` = the button, so you can store data on it (`b.index = 3`). Fields: `.txt` (label), `.icon`, `.active`, set `.dirty = true` after changing them |
| `UI.toggle(parent, name, x, y, on, fn)` | switch, 38×20. `fn(on)`; `.set(bool)` changes it from code |
| `UI.slider(parent, name, x, y, width, min, max, step, value, fn)` | `fn(value)` while dragging; `.value`, `.set(v)` |
| `UI.dropdown(parent, name, x, y, w, h, ["a","b"], selectedIndex, fn)` | `fn(index)`; `.sel`, `.val.text` |
| `UI.search(parent, name, x, y, w, h, placeholder, fn)` | text box with a magnifier; `fn(text)` on every change; `.tf` is the input field |
| `UI.group(parent, name, x, y, width, caption)` | a **card of rows** (below) |
| `UI.window(parent, name, x, y, w, h, sidebarWidth)` | a window (below) |

**Group / rows** – the layout used by every page of the menu. A row is 42 px tall; the control goes on the right:

```js
var g = UI.group(win.content, "g", 24, 30, 462, "MONEY");          // caption is optional ("" → no title)
var r = g.row("Money", "Current balance", "coins argent");           // label, small description (or ""), search keywords
UI.toggle(r, "t", r.W - 52, 11, true, function (on) { … });          // r.W = row width
UI.button(r, "b", r.W - 100, 7, 86, 28, "Set", function () { … }, "secondary");
g.finish();                                                          // draws the card; g.y = height used so far
```

**Window** – `UI.window(parent, name, x, y, w, h, sideW)` returns a clip with:

* `win.side` (left column, width `sideW`) and `win.content` (the rest) – put your clips there; `win.bg`, `win.closeBtn` (a ✕), `win.dockBtn`;
* `win.place()` – apply scale/dock/position (call after creating; call again after changing `win.sc`, `win.dock`, `win.w`);
* `win.show()`, `win.hide()`, `win.toggle()` – fades in/out; `win.opened` is the state;
* `win.dock` = `"left" | "right"`, `win.flip()` swaps sides; `win.sc` = scale (0.75 default); `win.idle` = opacity (0–100) when the mouse is not over it;
* it is draggable by the top 58 px; the mouse cursor and wide-screen offset are handled for you.

Pattern for a page switch: create one clip per page inside `win.content`, set `_visible` on the others (see `CheatMenu.tab`).

## Shared services of the bundled mods

Plain `_global` objects you can call from your own mods (test they exist first).

### I18n
`I18n.t(frenchText)` → translation in the current language (`"fr"` returns the text as is; unknown strings come back unchanged).
`I18n.lang` (`"en"|"fr"|"es"|"de"`), `I18n.setLang(code)`, `I18n.next()`, `I18n.list`, `I18n.names`, `I18n.code()`.
Strings are listed in `src/i18n.txt`, one per line: `french@@english@@spanish@@german`. Add yours there; `build.py` embeds them.

### CheatMenu
`CheatMenu.tr(s)` (= `I18n.t`), `CheatMenu.toast(text, color)` (a message in the menu's status bar: only visible while the F8 menu is open),
`CheatMenu.toggle()` / `tab(i)` / `rebuild()`, `CheatMenu.hasUser()`, `CheatMenu.goZone(id)` (teleport, switches Funkey if needed),
`CheatMenu.reloadZone(params)`, `CheatMenu.hasAccess(zone, funkeyId)`, `CheatMenu.shopOpen(row)`,
`CheatMenu.pget(key, default)` / `CheatMenu.pset(key, value)` (the menu's own saved settings; keys are short: `lock q sh wd fp sz dock op amt`).
Mods cannot add pages to it yet: open your own `UI.window` (hotkey), as `examples/zone_diary.as` does.

### Environment mods
| Global | Main API |
|---|---|
| `Wide` | `Wide.on` (HUD at the window edges), `Wide.ex` (extra px per side) |
| `DayNight` | `mode` (0 off, 1 PC clock, 2 fast, 3 fixed hour), `setMode(m)`, `setMinutes(v)`, `setFixed(h)`, `setStrength(v)`, `getHour()` |
| `Weather` | `type` (0 none, 1 rain, 2 snow, 3 storm, 4 fog, 5 auto), `setType(t)`, `setIntensity(v)`, `setWind(v)`, `setDark(b)`, `setLightning(b)` |
| `Seasons` | `mode` (index in `Seasons.NAMES`: 0 off, 1 auto by date, 2 winter … 9 new year), `setMode(m)`, `setDensity(v)`, `setTint(b)`, `eff` (scene in use) |
| `Comfort` | `setClock(b)`, `setKeys(b)` (session clock, PageUp/PageDown between worlds) |
| `Cribs` | several houses per profile, slots `0 … Cribs.MAX-1` (6): `count()`, `active()`, `name(n)`, `go(n)`, `create(n)` (`false` if the slot exists), `dup()` (→ new slot or -1), `remove(n)` (to a trash node, recoverable), `restore()` |
| `HD` | the HD texture list (`HD.files`, `HD.factor`); see `tools/hd_*.py` |

They all keep their settings with `SharedObject.getLocal("modsdk_<name>")`.

## Build placeholders

`tools/build.py` replaces these tokens inside every `mods/*.as` before compiling (the text is inserted as a string
literal body, so use it as `var raw = "@IDS@";`):

| Token | From | Content |
|---|---|---|
| `@IDS@` | `src/item_ids.txt` | all 2 675 item ids, separated by `,` |
| `@FUNKEYS@`, `@FKG@` | `src/funkey_ids.txt`, `src/funkey_groups.txt` | Funkey ids; menu groups `name|page|normal|rare|veryrare;…` |
| `@ZACC@` | `src/zone_access.txt` | `zone:id,id,…;…` who may enter which zone |
| `@MARTS@` | `src/marts.txt` | shop list for the menu |
| `@I18N@` | `src/i18n.txt` | the translations |

Regenerate those `.txt` files from the data (`Game\data\system\*.rdf`) if you change the vanilla data.

---

Back: [02 – The language](02-language.md) · Next: [04 – Map of the game](04-game-map.md)
