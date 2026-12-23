@echo off
title Cabina foto - invitati (iesire din ecran complet: Alt+F4)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0porneste_cabina.ps1" -Invitati
pause
