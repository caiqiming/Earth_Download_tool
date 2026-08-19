@echo off
setlocal

cd /d "%~dp0"

echo Installing build dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo.
echo Building EarthdataAutoResume.exe...
python -m PyInstaller ^
  --onefile ^
  --console ^
  --name EarthdataAutoResume ^
  earthdata_auto_resume.py

echo.
echo Done.
echo EXE path: %cd%\dist\EarthdataAutoResume.exe
pause
