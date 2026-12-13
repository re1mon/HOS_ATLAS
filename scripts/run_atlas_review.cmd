@echo off
setlocal
cd /d "%~dp0.."
set "PYTHONPATH=%CD%;%CD%\third_party\opencv_4_13"
python -m atlas_lab.server --root "%CD%" --port 18765
pause
