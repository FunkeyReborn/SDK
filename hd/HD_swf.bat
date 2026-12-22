@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0funkey_upscale.py" "%FK_GAME%" --factor 2 --main --dirs zones items stores misc games %*
py "%FK_GAME%\FunkeyReborn\core\build.py" "%FK_GAME%"
pause
