@echo off
REM Activate your virtual environment
call .\.venv\Scripts\activate.bat

REM Change directory to your project source folder (optional but recommended)
cd src\invoice_package

REM Run your main.py script
python main.py

REM Deactivate the virtual environment (optional)
deactivate
