@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0hd_bake.py" "%FK_GAME%" %*
pause
