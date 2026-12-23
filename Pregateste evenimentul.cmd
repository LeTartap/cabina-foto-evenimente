@echo off
title Cabina foto - pregatirea evenimentului (cabina merge cat timp fereastra e deschisa)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0porneste_cabina.ps1" -Pregatire
pause
