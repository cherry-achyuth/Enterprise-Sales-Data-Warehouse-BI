@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  Enterprise Sales Data Warehouse ^& BI - Local Runner
echo ============================================================

echo.
echo [1/4] Checking Python environment...
python --version
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    exit /b 1
)

echo.
echo [2/4] Generating synthetic retail dataset ^(if missing or --regen^)...
python -m src.generate_data
if errorlevel 1 (
    echo ERROR: Data generation failed.
    exit /b 1
)

echo.
echo [3/4] Running ETL Pipeline ^(Extract -^> Transform -^> DQ -^> Load^)...
python -m src.pipeline
if errorlevel 1 (
    echo ERROR: ETL pipeline failed.
    exit /b 1
)

echo.
echo [4/4] Running pytest unit tests...
python -m pytest -v
if errorlevel 1 (
    echo ERROR: Some unit tests failed.
    exit /b 1
)

echo.
echo ============================================================
echo  Pipeline and tests completed successfully!
echo ============================================================
endlocal
