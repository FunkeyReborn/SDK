@echo off
cd /d "%~dp0"
title U.B. Funkeys - Ruffle
py launcher.py %*
if errorlevel 1 (echo. & echo Erreur - voir launcher.log & pause)
