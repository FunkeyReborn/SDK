# Studio

`studio.html` makes worlds, Funkeys and items for U.B. Funkeys. Nothing to install: open it with **Chrome or Edge** on a computer and choose your game folder (the one with `Main.swf`). English and French.

It only reads and writes the folder you choose. The first version of every data file is kept as `<name>.rdf.bak`. Restart the game to see your changes, then press F8.

You need FunkeyReborn from December 2026 or later in the game folder, so that F8 lists what you made.

## Your own Funkey

* **From a Funkey**: change its colours, add accessories that follow the head.
* **My drawings**: a transparent PNG of the front (side looking left and back are optional). The Studio cuts it at the feet, makes the two feet step in turn and builds the eight walks, the idle moves and the face.
* **Full sheet**: 1430 × 1240 pixels (26 columns of 55, 20 rows of 62), or 2 or 3 times that. Rows: foot_tapping (10 pictures), tapping (7), head_move (24), scratch_head (7), scratch (17), look_around (26), faces (3), left_down, left, left_up, up, right_up, right, right_down, down (10 each), turns (8), shake (7). *Export this Funkey as a sheet* gives you one to paint over.

*Goes where … goes* gives your Funkey the worlds, games and shops of another one.

## Your own item

Drop a PNG or an animated GIF. Click the floor to set the blocked cells and the cells where other items can stand. Wallpapers and floors repeat your picture.

## Changing the Studio

The sources are in `src/`. `py studio\build_studio.py` builds `studio.html` (it needs the FunkeyReborn core next to this repository, or `FK_CORE`).

## Scripts

They need FunkeyReborn installed: set `FK_GAME` to the game folder, or put this repository inside it.

- `Thumbnails.bat` (`editor_thumbs.py`): optional. The Studio draws the objects by itself; this plays each animated object in Ruffle for exact previews (10-30 min, resumable).
- `Funkey_cards.bat` (`fk_cards.py`): missing Funkey card images for the F8 menu.
- `render_zone.py`, `zone_preview.py`: render a zone to an image.
