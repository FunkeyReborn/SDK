U.B. FUNKEYS ON RUFFLE (no Flash.ocx / no OpenFK)
=================================================
Run  Jouer_Ruffle.bat  (double-click).

- First launch: downloads Ruffle 0.8.0 (10 MB) into Ruffle\ruffle.
- Opens the game in an Edge/Chrome window (separate profile in Ruffle\profile), GPU rendering.
- Your mods (F8, widescreen, HD, day/night) work as usual.
- Profiles are the same as OpenFK's: Game\data\<name>\profile.rdf
  (before the first save of a session, the previous version is copied to profile.rdf.bak).
- Closing the window or using the game's Quit button stops everything.

GPU: the window automatically asks for the high-performance graphics card (Windows setting stored for Edge/Chrome).
Options: Jouer_Ruffle.bat --size 1600x900 | --maximized | --browser "C:\...\chrome.exe" | --port 8780

Current limits:
- User-made levels and Paradox Green need the AS3 bridge (see below).
- Mini-games, shops and music are not thoroughly tested on Ruffle: if something breaks, run with OpenFK (Game\OpenFK.exe).
- Log: Ruffle\launcher.log

Rendering: Jouer_Ruffle.bat --renderer webgl   (or canvas, wgpu-webgl) changes Ruffle's renderer.
Ruffle warnings/errors are written to launcher.log ("perf [warn] ..." lines).


AS3: the Paradox Green games (Lillytadd Tiles, Rasteroids) and user-made levels run in a 2nd hidden player (see ModSDK\docs\07-as3-bridge.md).
Enabled by default. To turn it off: py launcher.py --no-as3


LOCAL MULTIPLAYER SERVER (mpserver.py)
--------------------------------------
The launcher embeds a small "Arkone" server (pure Python, nothing to install): the game connects to it instead of the
long-gone Mattel servers. What changes:
 - on the first login of a profile, the game offers to create a "Unique Funkey Name" (unique name + password).
   Accounts are stored in Game\data\mp\users.json, online copies of profiles in Game\data\mp\profiles\.
 - online login, player status, profile copy (local "cloud" save).
 - friends (added automatically), an always-online friend "FunkeyBot" that accepts every invitation, and Dominoes
   (Lillytadd) games against it: EXPERIMENTAL, only tested at protocol level. Online Rasteroids: not yet.
Options: --no-mp turns the server off (the game goes back to 100% offline), --mp-debug logs messages to launcher.log.
