@echo off
REM TEST : lance le jeu d'origine (sans aucun mod). Sauvegarde ton Main.swf dans Main.swf.mods
cd /d "%~dp0..\Game"
if not exist Main.swf.mods copy /y Main.swf Main.swf.mods >nul
copy /y Main.swf.orig Main.swf >nul
echo Jeu d'origine en place. Lance OpenFK. Pour revenir : Test_remettre.bat
pause
