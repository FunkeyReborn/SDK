@echo off
REM Agrandit les decors du jeu (x2) avec Real-ESRGAN (GPU) puis le mod "hd" les remet a la bonne taille en jeu.
REM Le moteur (45 Mo) est telecharge tout seul la premiere fois. Test rapide : HD_upscale.bat --limit 20
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --quiet pillow numpy opencv-contrib-python
%PY% tools\hd_upscale.py "%~dp0..\Game" --factor 2 %*
pause
