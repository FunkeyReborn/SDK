@echo off
cd /d "%~dp0..\Game"
if exist Main.swf.mods copy /y Main.swf.mods Main.swf >nul
echo Main.swf avec les mods remis.
pause
