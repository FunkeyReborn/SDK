@echo off
rem Turns the HD mod off without touching the images (renames hd\hd.txt).
call "%~dp0_game.bat" || exit /b 1
if exist "%FK_GAME%\hd\hd.txt" ren "%FK_GAME%\hd\hd.txt" hd.txt.off
echo HD off.
pause
