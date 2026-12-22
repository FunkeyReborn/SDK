@echo off
rem Renders previews of every animated object for the level editor (10-30 min, resumable; 'force' redoes all).
call "%~dp0_game.bat" || exit /b 1
set FORCE=
if /i "%1"=="force" set FORCE=--force
py -m pip install --quiet playwright pillow
py "%~dp0editor_thumbs.py" "%FK_GAME%" %FORCE%
pause
