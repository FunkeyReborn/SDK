# Content without code

Funkeys, items, worlds and pictures are made with the [Studio](#studio). Promo codes are a JSON file next to your mod, and the build turns it into code.

Contents: [Studio](#studio) · [Packs](#packs) · [content.json of a mod](#contentjson-of-a-mod) · [Promo codes](#promo-codes) · [Redeeming from a mod](#redeeming-from-a-mod) · [Checking it](#checking-it)

## Studio

Open `studio/studio.html` with Chrome or Edge, choose the game folder, and restart the game when you are done.

| Tab | What you can do |
|---|---|
| Levels | move, add, copy and remove objects and characters; choose where a portal, a shop or a game room leads; block or free cells; add your own pictures; walk in the world to try it; make a new world from a map of the game or from your picture |
| Funkeys | recolour a Funkey, put an accessory on its head, or draw your own: one front view is enough, side and back make it better. For full control, export the sheet with its 187 pictures, paint over it and import it |
| Items | furniture, animated items (GIF) and wallpapers, up to 26 colours, sold in the shops you choose |
| My content | your packs: share them as one `.zip`, import the ones of others, take them out of the game, open your own shop |

In the game everything is in the **F8** menu: Funkeys (yours come first), Worlds, Shops, and *Actions › Items of your packs*. The people you play with online need the same pack to see your Funkeys and items.

## Packs

```
FunkeyReborn/content/<pack>/
  content.json     what the pack adds
  files/           funkeys/ items/ zones/ misc/codex/ : copied into the game
  src/             lets the Studio open your work again
```

Without the Studio: `py cli\fk.py install pack.zip`, or `py FunkeyReborn\core\content.py <game folder> list | install | remove`.
A pack only brings files under its own names, and its rows in the data files carry `mod="<pack>"`: taking it out gives back the original data. Worlds are not part of a pack yet.

## content.json of a mod

Put `content.json` in the mod folder (`<id>\content.json`, or `<name>.content.json` next to a loose `.as`).
`core\build.py` and `py cli\fk.py check` validate it (unknown keys, item ids that do not exist, bad numbers…) and append the generated code to the mod.

```json
{
  "codes": [
    { "code": "WelcomeFriend", "coins": 50, "items": ["61d", "78c:2"] }
  ]
}
```

## Promo codes

| Field | Meaning |
|---|---|
| `code` | 1-40 characters: letters, digits, space and `_ . ! ? -`. Not case sensitive; unique in the file |
| `coins` | whole number 0-100000 (default 0) |
| `items` | list of item ids from `core\src\item_ids.txt`, optionally `"id:count"` (count 1-99). Existing items only: no new graphics here |

A code must give something (coins or items). The game's own promo-code path hands out the prize (popup and sounds), **once per profile**:
the profile remembers the codes already used, exactly like the original codes of the game.

## Redeeming from a mod

The game has no screen to type a code, so give players one. The bundled UI has a text field (`UI.search`), or you can call it from a hook:

```js
ModAPI.addCode("Bonus", 25, ["61d"]);          // same as content.json, from code
var r = ModAPI.redeem("bonus");                // "ok" | "used" | "unknown" | "busy"
```

| Call | Returns | Notes |
|---|---|---|
| `ModAPI.addCode(code, coins, items)` | – | registers a code (`items` = array of `"id"` / `"id:count"`; `coins` a number or `0`) |
| `ModAPI.hasCode(code)` | `true` / `false` | a code registered by a mod |
| `ModAPI.codeUsed(code)` | `true` / `false` | this profile already used it |
| `ModAPI.redeem(code)` | text | `"ok"` prize shown, `"used"`, `"unknown"` (not registered), `"busy"` (the game's options data was not ready) |

## Checking it

```
py cli\fk.py check C:\mymods\<id>
```

It reports the problems line by line (`ERROR content.json: code "x": unknown item id "zzz"`). The prize screen itself can only be seen in the game.
