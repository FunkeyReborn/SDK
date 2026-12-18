@echo off
rem Compile tous les mods (ModSDK\mods\*.as) vers Game\mods\*.swf et patche Main.swf.
rem Relance-le a chaque fois que tu modifies un mod.
cd /d "%~dp0"
py tools\build.py "%~dp0..\Game"
pause
