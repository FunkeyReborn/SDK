@echo off
call "%~dp0_game.bat" || exit /b 1
py "%~dp0hd_upscale.py" "%FK_GAME%" --restore
py "%~dp0funkey_upscale.py" "%FK_GAME%" --restore
py "%~dp0funkey_upscale.py" "%FK_GAME%" --dirs zones items stores misc games --restore
if exist "%FK_GAME%\hd\baked.txt" del "%FK_GAME%\hd\baked.txt"
if exist "%FK_GAME%\hd\hd.txt.baked" del "%FK_GAME%\hd\hd.txt.baked"
py "%FK_GAME%\FunkeyReborn\core\build.py" "%FK_GAME%"
pause
