HD textures (backgrounds)
  1. Double-click HD_upscale.bat (uses "py" or "python"; test run: HD_upscale.bat --limit 20)
     - the Real-ESRGAN engine is downloaded automatically (Vulkan GPU, ~10-20 min for everything)
     - processes zones/ and games/: PNGs (buildings, objects) and the JPG map tiles
     - saves the originals in Game\hd_original; you can stop and resume
  2. Start the game: the "hd" mod reads Game\hd\hd.txt and scales each image back to its proper size.
     The gain is mostly visible in a larger window / fullscreen.
  Undo: HD_restore.bat
  Options: --model realesrgan-x4plus (more texture) | realesr-animevideov3-x2 (faster)
           --factor 3 (heavier) | --engine fsrcnn (no GPU, lighter)
  Limit: images embedded in .swf files (animations, rides, games) are not upscaled.

60 fps
  Command line only: python ModSDK\tools\build.py <Game> --fps=60 (the game runs 2x faster).

Funkeys (player characters)
  Double-click HD_funkeys.bat (test run: HD_funkeys.bat --limit 3).
  Funkey images live inside the .swf files (tiny, 55x62 px, no smoothing): the tool upscales them x3
  inside the .swf files themselves and turns smoothing on. No mod needed. Originals in Game\hd_original\funkeys.
  HD_restore.bat restores everything (backgrounds + Funkeys).

"Baked" HD (recommended: removes the lag of the hd mod)
  After HD_upscale.bat, double-click HD_bake.bat (test run: HD_bake.bat --limit 20).
  Each upscaled image is wrapped in a small .swf that displays it at the original size: the game has nothing left to
  rescale and the hd mod no longer scans anything (hd.txt is renamed hd.txt.baked). Same file names, works with
  OpenFK and Ruffle. The unwrapped upscaled copies are kept in Game\hd_upscaled.
  Back to "hd mod" mode: HD_bake.bat --unbake. HD_restore.bat restores the originals.

Images inside .swf files (HUD, icons, popups, shops, games, animated objects)
  Double-click HD_swf.bat (test run: HD_swf.bat --limit 5). Upscales x2 + smoothing, same idea as for the Funkeys,
  then rebuilds Main.swf with your mods. Whatever the tool cannot process is left untouched (reported in the console).
  Originals in Game\hd_original (including Main.swf.orig). HD_restore.bat restores everything, then re-runs build.py if needed.

Animated objects (portals, DJ dome...): if they show black areas or noise, run HD_swf_sans_animes.bat: it restores the
original of every animated .swf and keeps static objects in HD. HD_swf.bat no longer touches animated ones (--static-only).
