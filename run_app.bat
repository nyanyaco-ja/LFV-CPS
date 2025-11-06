@echo off
REM Navigate to the directory where this batch file is located
cd /d %~dp0

REM Explicitly run the Python GUI application using the virtual environment's python.exe
venv\Scripts\python.exe main.py

REM Keep the window open after the application closes
pause