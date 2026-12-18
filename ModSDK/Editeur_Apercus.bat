@echo off
rem Genere les apercus de TOUS les objets animes (.swf) pour l'editeur de niveau.
rem Ca peut prendre 10 a 30 minutes. On peut relancer : ce qui est deja fait est saute.
rem Pour tout refaire : Editeur_Apercus.bat force
cd /d "%~dp0"
set GAME=%~dp0..\Game
set FORCE=
if /i "%1"=="force" set FORCE=--force
py -m pip install --quiet playwright pillow
if errorlevel 1 goto err
py tools\editor_thumbs.py "%GAME%" --ruffle "%~dp0..\Ruffle\ruffle" %FORCE%
if errorlevel 1 goto err
echo.
echo Termine. Recharge l'editeur (Ouvrir le dossier Game) pour voir les images.
pause
exit /b 0
:err
echo.
echo Erreur : regarde le message ci-dessus.
pause
exit /b 1
