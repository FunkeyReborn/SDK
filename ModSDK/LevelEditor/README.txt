LEVEL EDITOR (HTML page, nothing to install)

1. Double-click editor.html (open it with Chrome or Edge).
2. "Open Game folder" -> pick the Game folder (the one that contains Main.swf).
3. Pick a zone in the list (Funky Park by default).
4. Tools (left): Select, View, Block, Free, Funkey, Object, Start.
5. "Save" (Ctrl+S) rewrites data\system\<zone>.rdf and keeps a copy <zone>.rdf.bak. Restart the game to see the changes.

"Check access" verifies that every ride / shop / Funkey can be reached on foot from the start point.
Objects are shown with their real images (the game's PNGs, and previews of SWF animations).
For SWF previews: py tools\editor_thumbs.py <Game folder> --ruffle <folder with ruffle.js> (creates Game\data\editor_thumbs.pack; a ready-made pack is provided).
Frames: orange = game room, green = shop, purple = portal, blue = scenery (can be toggled in the panel).
Object tool (O): opens the CATALOG at the bottom (search, filter by type); pick a model then click on the map.
"New zone..." button: creates a zone (.rdf file + entry in zones.rdf), either from the map of an existing zone or from your own image (cut into tiles).

editor_template.html + rdf_tables.json = sources of editor.html (RDF codec tables injected into the page).
