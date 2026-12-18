@echo off
REM Agrandit les Funkeys (personnages joueurs) x3 avec Real-ESRGAN + lissage. ~155 fichiers, 15 a 30 min.
REM Test rapide sur 3 fichiers : HD_funkeys.bat --limit 3     Annuler : HD_restore.bat
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install --quiet pillow numpy opencv-contrib-python
%PY% tools\funkey_upscale.py "%~dp0..\Game" --factor 3 %*
pause
