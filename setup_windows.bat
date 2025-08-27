@echo off
echo AWS Computer Vision Controller - Windows Setup
echo ===============================================

echo Installing Python dependencies...
pip install -r requirements.txt

echo Installing dlib (this may take a few minutes)...
pip install dlib

echo Installing face-recognition library...
pip install face-recognition

echo Setup complete!
echo.
echo To run the application, execute:
echo   python app.py
echo.
pause