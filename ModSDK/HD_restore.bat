@echo off
REM Remet les originaux : decors (zones, games), Funkeys, images des .swf (HUD, popups...) puis reconstruit Main.swf.
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% tools\hd_upscale.py "%~dp0..\Game" --restore
%PY% tools\funkey_upscale.py "%~dp0..\Game" --restore
%PY% tools\funkey_upscale.py "%~dp0..\Game" --dirs zones items stores misc games --restore
if exist "%~dp0..\Game\hd\baked.txt" del "%~dp0..\Game\hd\baked.txt"
if exist "%~dp0..\Game\hd\hd.txt.baked" del "%~dp0..\Game\hd\hd.txt.baked"
%PY% tools\build.py "%~dp0..\Game"
pause
