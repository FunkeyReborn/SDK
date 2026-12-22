@echo off
rem Creates the missing Funkey card images of the F8 menu (Game\misc\codex\auto_<id>.png). 'force' redoes all.
call "%~dp0_game.bat" || exit /b 1
set FORCE=
if /i "%1"=="force" set FORCE=--force
py -m pip install --quiet playwright pillow
py "%~dp0fk_cards.py" "%FK_GAME%" %FORCE%
pause
