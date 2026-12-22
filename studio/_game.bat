if defined FK_GAME goto :have
if exist "%~dp0..\..\Main.swf" set "FK_GAME=%~dp0..\.."
:have
if not defined FK_GAME (echo Could not find the game folder. Set FK_GAME=C:\path\to\your\U.B. Funkeys folder ^(the one with Main.swf^) & pause & exit /b 1)
