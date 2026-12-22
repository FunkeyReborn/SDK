@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0hd_upscale.py" "%FK_GAME%" --factor 2 %*
pause
