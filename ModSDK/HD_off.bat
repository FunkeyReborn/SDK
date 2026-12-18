@echo off
REM Desactive le mod HD sans toucher aux images (renomme Game\hd\hd.txt). Relancer le jeu pour tester.
cd /d "%~dp0..\Game\hd"
if exist hd.txt ren hd.txt hd.txt.off
echo HD desactive.
pause
