TEST BENCH (Ruffle) - test mods without starting the real game
--------------------------------------------------------------
Drives Main.swf in a headless browser (Ruffle 0.8): clicks, F8, reading/writing ActionScript variables, screenshots.

- harness.as / harness.swf: "hook" mod (add it to mods.txt ONLY for tests).
  Exposes _global.H and the ExternalInterface callbacks h_msg, h_get, h_set, h_list, h_info, h_call, h_key.
- server.py: serves the game + Ruffle (port 8770) and emulates the OpenFK host (load, loaded, checkupdate...).
  Missing files: png/jpg/swf are replaced by placeholders.
  Variables: BENCH_ROOTS (game folders, separated by :), BENCH_PLACEHOLDERS=1.
- index.html: host page (allowScriptAccess:true, letterbox:"off", autoplay).
- bench.py: Bench class (start, wait, shot, get, set, list, call, key, click, drag, login...).
  Mouse events are sent straight to the canvas (Playwright's own do not get through).
Usage: python3 server.py &   then   python3 -c "import bench; b=bench.Bench(); b.start(); ..."
