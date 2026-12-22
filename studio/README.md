# Studio

Content tools for zones and menus. They need FunkeyReborn installed (they import its `rdf`/`make_zone` modules): set `FK_GAME` to the game folder, or put this repository inside it.

## Level editor (`editor.html`, nothing to install)
1. Open `editor.html` with Chrome or Edge.
2. "Open Game folder" and pick the game folder (the one with `Main.swf`).
3. Pick a zone (Funky Park by default).
4. Tools: Select, View, Block, Free, Funkey, Object, Start.
5. "Save" (Ctrl+S) rewrites `data\system\<zone>.rdf` and keeps `<zone>.rdf.bak`. Restart the game to see changes.

"Check access" verifies that every ride / shop / Funkey can be reached on foot. The Object tool (O) opens the catalogue. "New zone..." creates a zone from an existing map or your own image.
`editor_template.html` + `rdf_tables.json` are the sources of `editor.html`.

## Scripts
- `Thumbnails.bat` (`editor_thumbs.py`): previews of animated objects for the editor (10-30 min, resumable).
- `Funkey_cards.bat` (`fk_cards.py`): missing Funkey card images for the F8 menu.
- `render_zone.py`, `zone_preview.py`: render a zone to an image.
