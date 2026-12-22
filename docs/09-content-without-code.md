# Content without code

Some things need no ActionScript: write a JSON file next to your mod and the build turns it into code.

Contents: [content.json](#contentjson) · [Promo codes](#promo-codes) · [Redeeming from a mod](#redeeming-from-a-mod) · [Checking it](#checking-it)

## content.json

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
