@echo off
echo ========================================
echo   OLX Imoveis Viewer - Quick Start
echo ========================================
echo.

echo [1/2] Generating file list...
cd output
python generate_file_list.py
cd ..
echo.

echo [2/2] Starting web server...
echo.
echo Viewer will be available at:
echo   http://localhost:8000/viewer/
echo.
echo Opening browser...
timeout /t 2 /nobreak >nul
start http://localhost:8000/viewer/
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

python -m http.server 8000
