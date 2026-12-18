@echo off
REM Emballe les decors HD dans les fichiers (aucun rescale pendant le jeu, le mod hd devient inutile).
REM Test : HD_bake.bat --limit 20      Retour au mode "mod hd" : HD_bake.bat --unbake
cd /d "%~dp0"
py tools\hd_bake.py "%~dp0..\Game" %*
pause
