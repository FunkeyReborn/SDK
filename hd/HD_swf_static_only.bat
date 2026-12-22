@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0funkey_upscale.py" "%FK_GAME%" --dirs zones items stores misc games --restore-animated
pause
