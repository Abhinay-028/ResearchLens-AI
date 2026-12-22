@echo off
title ResearchLens AI
powershell -ExecutionPolicy Bypass -File "%~dp0launch_researchlens.ps1"
if errorlevel 1 (
    echo.
    echo ResearchLens AI stopped with an error. Review the message above.
    pause
)
