@echo off
cd /d "%~dp0..\Game\hd"
if exist hd.txt.off ren hd.txt.off hd.txt
echo HD active.
pause
