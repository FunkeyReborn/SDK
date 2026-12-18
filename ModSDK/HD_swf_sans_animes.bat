@echo off
REM Remet a l ORIGINAL tous les .swf ANIMES (portails, dome DJ...) deja agrandis, garde les objets fixes en HD.
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% tools\funkey_upscale.py "%~dp0..\Game" --dirs zones items stores misc games --restore-animated
pause
