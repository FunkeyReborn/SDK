@echo off
rem Regenere le monde Ashen Hollow (zone "ashen") a partir de Magma Gorge.
rem Change le chiffre de --seed pour obtenir une autre disposition.
cd /d "%~dp0"
py tools\make_ashen.py "%~dp0..\Game" --seed 7
pause
