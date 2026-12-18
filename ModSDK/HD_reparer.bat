@echo off
REM Repare les images agrandies NOIRES ou BRUITEES (sortie Real-ESRGAN defaillante) : decors, .swf (animes inclus), Funkeys, HUD.
REM Ne refait QUE les fichiers rates (les autres ne sont pas touches). Duree : quelques minutes a quelques dizaines.
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --quiet pillow numpy opencv-contrib-python
%PY% tools\hd_verify.py "%~dp0..\Game"
%PY% tools\funkey_upscale.py "%~dp0..\Game" --verify
%PY% tools\funkey_upscale.py "%~dp0..\Game" --factor 2 --main --dirs zones items stores misc games
%PY% tools\funkey_upscale.py "%~dp0..\Game" --factor 3
%PY% tools\build.py "%~dp0..\Game"
pause
