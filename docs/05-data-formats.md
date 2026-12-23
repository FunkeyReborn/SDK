# 5. Data formats

Everything the game knows is in `Game\data\system\*.rdf` (the database) and `Game\data\<profile>\profile.rdf` (a save).
All of it is XML. Numbers below are for the vanilla game (extracted from the real files).

## RDF files

An `.rdf` is an XML document in Latin-1 with a light obfuscation. You never need to understand it, just use:

```python
import sys; sys.path.insert(0, r"<game>\FunkeyReborn\core")
import rdf
xml  = rdf.decode(open(r"Game\data\system\items.rdf", "rb").read())     # -> str (XML)
data = rdf.encode(xml)                                                   # -> bytes
```

* OpenFK reads either `.rdf` or plain `.xml` depending on its *RDF* setting; the Ruffle launcher reads `.rdf` first and
  falls back to `.xml`. So for **your own experiments you can drop plain XML files** (launcher) and skip the encoder.
* Keep a `.bak` before editing. The Ruffle launcher makes one on the first write of each session.
* After editing `data/system/*.rdf` just restart the game (the data manager loads them at start).
* `index.rdf` lists the files: `<file id="items" url="items.rdf" l="1"/>`; `l="1"` = loaded at start, `l="0"` = on demand.
  To add a new data file, add a line there (the *Funky Park* and *Ashen Hollow* worlds are registered this way:
  `<file id="ashen" url="ashen.rdf" l="0"/>` + an entry in `zones.rdf`).

### Index of the system files

| File | Root / row | Rows | What |
|---|---|---|---|
| `zones.rdf` | `<zone id name acr series><access><funkey id/>…` | 15 | worlds + which Funkeys may enter |
| `<zone>.rdf` (`city`, `lava`, `space`, `underwater`, `island`, `racer`, `rib`, `night`, `day`, `realm`, `testzone`, `ashen`…) | `<zone id name url>` | 1 each | one world: map, grid, objects, bots |
| `funkeys.rdf` | `<funkey series mega id url rarity name codex><txt>` | 176 | every Funkey |
| `items.rdf` | `<item id name i f cat loc type cost ox oy busy p1 r>` | 2675 | crib items |
| `marts.rdf` | `<mart id url show-items currency><access/><items><item id/>` | 68 | shops (67 coins, 1 coconuts) |
| `games.rdf` | `<game id url name iconurl zone series><access/><points-to-*>` | 49 | mini-games and their rewards |
| `gamerooms.rdf` | `<gameroom id><access/><game id/><store id/><bitty-start/><layout/>` (54) and `<chat id name…>` (4) | | game rooms + chat rooms |
| `milestones.rdf` | `<slide id ord url voice t name><txt>` | 267 | story slides shown in popups |
| `quests.rdf` | `<quest_types>` (8) + `<quest id type init>` | 14 | quest scripts |
| `messages.rdf` | `<message id txt desc/>` | 943 | **all the text of the game** (English) |
| `sounds.rdf` | `<music id url/>` (73), `<sound id url/>` (462) | | audio ids |
| `crib.rdf` | `<screens><screen id rid name><layout id iconurl url/>` | 4 | crib room kinds |
| `recycle.rdf` | `<ugsettings><game>` | 1 | settings of the user-level game "Recycle" |
| `options.rdf`, `config.rdf`, `users.rdf`, `profile.rdf` | see below | | host settings, accounts, default profile |
| `guide.rdf`, `helps.rdf`, `fteller.rdf`, `trunk_main.rdf`, `voc.rdf`, `chat.rdf`, `promocodes.rdf` | texts and menus | | |

### zones.rdf and zone files

`zones.rdf` row: `<zone id="lava" name="Magma Gorge" acr="MG" series="…"><access><funkey id="00000047"/>…</access></zone>`.
`<access>` is the list of Funkey ids allowed in (143 for Funkeystown). Add your world here or the game refuses it.

A zone file (`lava.rdf`, `ashen.rdf`…):

```xml
<zone id="lava" name="Magma Gorge" url="Zone.swf" version="5.0.01">
  <bitty-start x="…" y="…"/>               <!-- where you arrive -->
  <wizard/> <talisman/> <henchman .../>    <!-- special things, optional -->
  <bots><bot id nx ny walk/>…</bots>       <!-- walking NPCs, nx/ny = grid cell -->
  <layout id iconurl url path="lava_map/" w h tw th vw vh>   <!-- map: tiles of tw×th px, path = folder, files r_c.jpg -->
    <doors>…</doors>
    <grid layer y x nh nw h w><busy>nx:ny,nx:ny,…</busy></grid>   <!-- walkable grid; busy = blocked cells -->
  </layout>
  <objects>
    <object url="lava_tree_5.png" name width height type kind enabled
            offsetx offsety x y busy="dx:dy,…"/>                   <!-- props, portals, game rooms, marts -->
  </objects>
</zone>
```

Grid maths (isometric): with `X = floor(w / nw)`, a cell `(nx, ny)` is at map position
`x = gx + (nx − ny + X) · nw / 2`, `y = gy + (nx + ny − X + 1) · nh / 2`  (`gx, gy` = grid `x`, `y`).
The vanilla `lava` zone has 76 `<object>` rows; its map is a grid of 500×367 px tiles.
`core/rdf.py`, `core/make_zone.py`, `worlds/make_ashen.py` (Mods repository), `studio/render_zone.py` and the Studio
(`studio/studio.html`) all work on this format; read `make_ashen.py` for a complete generator.

### funkeys.rdf

```xml
<funkey series="1" mega="1" id="FFFFFFF0" url="UB.swf" rarity="0" name="U.B." codex="page1"><txt>…lore…</txt></funkey>
<funkey series="1" id="00000047" url="scratch.swf"  rarity="0" name="Scratch" codex="page37">…
<funkey series="1" id="00000048" url="scratchR.swf" rarity="1" name="Scratch"/>
<funkey series="1" id="00000049" url="scratchV.swf" rarity="2" name="Scratch"/>
```

* `id`: 8 hex digits, **the number a real Funkey toy sent over USB**. The game gets `id + "00000000"` (16 digits).
  `FFFFFFF0` is the U.B. (mega Funkey, "the player").
* `rarity` 0 = normal, 1 = rare (url ends `R`), 2 = very rare (url ends `V`). 86 / 45 / 45 in the vanilla file.
* `series` 1 … 5 (and `2.5`, `3.1`… for special editions). `codex="pageN"` = codex page `misc/codex/pageN.png`
  (Funkeys without it get a generated card from `tools/fk_cards.py`).
* The picture shown in the game is `funkeys/<url>`: a flip-book of 55 × 62 pictures, 30 per second. The game jumps to fixed frames: 1 idle clip (`idle_mc`), 2 `head` (42 × 42), 3 `headlib`, 4 `headlib_` (55 × 55), then ten frames each for
  `left_down` 5, `left` 15, `left_up` 25, `up` 35, `right_up` 45, `right` 55, `right_down` 65, `down` 75; `turns` 85 (8 frames), `appear` 93, `disappear` 100, `shake` 105. The labels inside `idle_mc`: `foot_tapping` 1, `tapping` 11, `head_move` 18, `scratch_head` 42, `scratch` 49, `look_around` 66.
* A real toy sends the decimal value of its `id`: see `docs/HUB.md` in the FunkeyReborn repository.

### items.rdf

```xml
<item id="485a" name="Star Walk" i="485_i.swf" f="485.swf" cat="0" loc="floor" type="25"
      cost="0" ox="-39" oy="-19" busy="0:0" p1="1" r="0"/>
```

* `id` = number + a letter (`a`…`g`: the colour variants of one design, 7 variants share the number) ; a few ids are `P1…P5` (promo items) or digits (`1`–`5`).
* `i` = icon SWF, `f` = the object SWF in `items/`. `loc` = `floor` | `wall` | `all` | `air`.
  `ox, oy` = registration offset, `busy` = grid cells the object blocks (`dx:dy,…`). `cost` in coins (0 = not sold in a shop).
* `type` is the category of the crib menu: the `id` of `<category>` in `guide.rdf` (2 Couches, 5 Furniture, 8 Lights, 12 Pets …). 0 = paint, 1 = wallpaper or floor.
* The letter at the end of the id is the colour: `a` = frame 1 of the SWF, `b` = frame 2, up to `z`. Ids from 70000 belong to Angus' Lab.
* `p1="1"`: cannot be put on other items. `p2="1"` + `pa` = cells of the item where others can stand. `no_busy` or an empty `busy`: a rug.
* `r` = 0 normal, 1 rare, 2 very rare: shops only show rare items to rare Funkeys. A shop shows `show-items` normal items, picked at random.
* Inside the SWF, `_btn` is the clickable outline and `_mc`, when there is one, plays when the item is clicked. Wallpapers export their bitmap under the item id, and with `_IL` `_IR` `_OL` `_OR` for the corners.
* Which items a shop sells: `marts.rdf` → `<mart><items><item id="57f"/>…`.
* `ModAPI.giveItems(ids)` writes ids into the profile; `FunkeyReborn/core/src/item_ids.txt` is the list of all 2 675.

### marts.rdf, games.rdf

```xml
<mart id="1" url="lotus.swf" show-items="19" currency="coins"><access><funkey id="0000004A"/>…</access><items><item id="57f"/>…</items></mart>
<game id="1" url="BlossomBoogie.swf" name="Blossom Boogie" iconurl="…jpg" zone="underwater" series="1">
  <access><funkey id/>…</access> <txt>…</txt>
  <points-to-coins points="…" coins="…"/> … <points-to-item/> <points-to-gameroom/> <points-to-trophy/> <points-to-shard/>
</game>
```

`<access>` = which Funkeys may use it ("try another Funkey" is the game's own hint when you are refused).

## A save: `data/<profile>/profile.rdf`

```xml
<profile ver="5" userid="0" name="…" gname="…" password="…" hintQ hintA savepassword="1"
         balance="99920" coconuts="200000" sid="8" pineapple="0">
  <music volume="50"/> <soundfx volume="50"/>
  <menu><items fixed="1"><item id="1c" total="1" used="0"/> …</items></menu>   <!-- inventory: total owned, used in the crib -->
  <games/> <trophies/> <milestones><milestone id="1"/>…</milestones>
  <zones><zone id="city"><gem count="0"/><map tiles="1111011111…"/><removed-objects/></zone> …</zones>
  <bitty-crib><screens><screen rid="l" id="0" name="Living Room">…</screen>…</screens></bitty-crib>
  <statistics date minutes days sessions> <funkeys><funkey id count t/>… <seriess/> <promocodes/> <crib/> <henchmans/> <quests/> <games/> <portals/> <items/></statistics>
  <trunk><items/><familiars/><moods/><jammers/></trunk>
  <dirt timer level/> <distractions/> <chats/> <artefacts/> <quests><quest id r time cnt/></quests> <promocodes/>
  <firstclickontrunk/>
  <modsdk-cribs active="0"><slot name="Maison 1" n="0"><screens/></slot>…</modsdk-cribs>   <!-- added by the "cribs" mod -->
</profile>
```

* In the game this tree is `User.data_xml` (an AS2 `XML` object). **Adding your own node** (like `modsdk-cribs`)
  is safe: the game copies unknown nodes through when it saves (that is how the *cribs* mod keeps its houses in the save).
  Then call `ModAPI.saveProfile()`.
* `balance` / `coconuts` are the money (`User.nBalance` / `nCoconuts` in memory).
* Passwords are stored as plain text in the file and in `users.rdf` (it is an offline game).
* `zones/zone/map tiles="…"`: the "explored squares" bit-string of the minimap.

## `options.rdf`, `config.rdf`, `users.rdf`

* `options.rdf`: `<options><fullscreen value/><checkupdate value/><intro value/><installationid value/><promocodes>…</promocodes>`.
  Promo codes (`<promocode value="…"><coins value/><item id cnt/></promocode>`) live here (14 of them).
* `config.rdf`: dead server addresses (`host`, `host1`, `store`, `trunkstore`, `arkone_host`, `arkone_port`, plugin ids…).
* `users.rdf`: `<users><user name gname password hinta hintq savepassword/>…</users>` – the login list.

## Where text lives (translations)

All in-game text is `messages.rdf` (`<message id txt desc/>`, 943 rows) plus `<txt>` children of Funkeys, games,
quests, milestones and helps. To translate the *game*, replace those strings; the *mod menu* has its own
mechanism (`I18n`, see [03](03-api-reference.md#i18n)).

---

Back: [04 – Map of the game](04-game-map.md) · Next: [06 – Cookbook](06-cookbook.md)
