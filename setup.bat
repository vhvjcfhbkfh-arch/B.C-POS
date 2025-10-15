@echo off
echo Installing Python dependencies for B.C POS System...
echo.

REM Try to install dependencies
python -m pip install flask flask-login werkzeug openpyxl

if %errorlevel% neq 0 (
    echo.
    echo Error: Python or pip not found!
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

echo.
echo Dependencies installed successfully!
echo Starting B.C POS System...
echo.
echo The application will be available at:
echo - http://localhost:5000
echo - http://127.0.0.1:5000
echo.
echo Super Admin Login:
echo Email: blackcelestial254@gmail.com
echo Password: Nathan@0792533282
echo.
echo Press Ctrl+C to stop the server
echo.

python app.py

pause
