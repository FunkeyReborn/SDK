@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0hd_verify.py" "%FK_GAME%"
py "%~dp0funkey_upscale.py" "%FK_GAME%" --verify
py "%~dp0funkey_upscale.py" "%FK_GAME%" --factor 2 --main --dirs zones items stores misc games
py "%~dp0funkey_upscale.py" "%FK_GAME%" --factor 3
py "%FK_GAME%\FunkeyReborn\core\build.py" "%FK_GAME%"
pause
