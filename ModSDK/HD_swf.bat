@echo off
REM Agrandit x2 les images cachees DANS les .swf (HUD, popups, boutiques, zones, objets, animes compris). 
REM (les icones de gauche, le sac, les menus...). Les Funkeys sont a part (HD_funkeys.bat).
REM Test rapide : HD_swf.bat --limit 5      Annuler : HD_restore.bat
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --quiet pillow numpy opencv-contrib-python
%PY% tools\funkey_upscale.py "%~dp0..\Game" --factor 2 --main --dirs zones items stores misc games %*
if errorlevel 1 goto fin
REM Main.swf.orig vient d'etre agrandi : on reconstruit Main.swf (mods inclus)
%PY% tools\build.py "%~dp0..\Game"
:fin
pause
