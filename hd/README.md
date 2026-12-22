# HD pipeline

Upscales the game's images. Needs FunkeyReborn installed; set `FK_GAME` to the game folder, or put this repository inside it. Heavy dependencies (GPU, Real-ESRGAN, OpenCV) stay here on purpose: nothing else needs them.
The `.bat` files call `py` and pass the game folder for you.

**Backgrounds**
1. `HD_upscale.bat` (test: `HD_upscale.bat --limit 20`): downloads the Real-ESRGAN engine (Vulkan GPU, ~10-20 min), processes `zones\` and `games\`, saves originals in `Game\hd_original` (resumable).
2. Start the game: the `hd` mod (from the Mods repository) reads `hd\hd.txt` and scales each image back to size.
- Undo: `HD_restore.bat`. Options: `--model realesrgan-x4plus` | `realesr-animevideov3-x2`, `--factor 3`, `--engine fsrcnn` (no GPU).

**Baked HD (recommended, no lag)**: after `HD_upscale.bat`, run `HD_bake.bat`. Each image is wrapped in a small SWF that displays it at its original size; the `hd` mod no longer scans anything. `HD_bake.bat --unbake` goes back.

**Funkeys**: `HD_funkeys.bat` upscales the Funkey images inside their SWFs x3 and turns smoothing on.

**Images inside SWFs (HUD, popups, shops, games)**: `HD_swf.bat`, then it rebuilds `Main.swf`. If animated objects show black areas or noise: `HD_swf_static_only.bat`.

**HD_on.bat / HD_off.bat** toggle the hd mod; **HD_repair.bat** verifies and fixes.
Limit: images embedded in animations are not upscaled. 60 fps: `py FunkeyReborn\core\build.py <game> --fps=60` (the game runs 2x faster).
