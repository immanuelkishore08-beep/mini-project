@echo off
REM ============================================================================
REM STREAMLIT DASHBOARD LAUNCHER (BATCH FILE)
REM ============================================================================

echo.
echo    ^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<^<
echo    AIRPORT DISRUPTION MANAGEMENT SYSTEM
echo    ^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>^>
echo.

REM Kill old Streamlit processes
taskkill /f /im streamlit.exe >nul 2>&1
timeout /t 1 /nobreak >nul

REM Activate venv
call .venv\Scripts\activate.bat

REM Launch dashboard
echo.
echo   Launching dashboard on http://localhost:8501
echo   Go to "Home / Demo" in the sidebar for the interactive demo
echo.
echo   Press Ctrl+C to stop the server
echo.

streamlit run src/dashboard.py --logger.level=error
