@echo off
rem Cree les images manquantes des cartes Funkeys du menu F8 (Henchman, Tach, Speed Racer, rois...).
rem Resultat : Game\misc\codex\auto_<id>.png  (relancer ne refait que ce qui manque ; "force" refait tout)
cd /d "%~dp0"
set FORCE=
if /i "%1"=="force" set FORCE=--force
py -m pip install --quiet playwright pillow
py tools\fk_cards.py "%~dp0..\Game" --ruffle "%~dp0..\Ruffle\ruffle" %FORCE%
pause
