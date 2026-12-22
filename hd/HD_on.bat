@echo off
call "%~dp0_game.bat" || exit /b 1
if exist "%FK_GAME%\hd\hd.txt.off" ren "%FK_GAME%\hd\hd.txt.off" hd.txt
echo HD on.
pause
