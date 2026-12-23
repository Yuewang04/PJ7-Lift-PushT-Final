@echo off
setlocal
set MODE=%1
if "%MODE%"=="" set MODE=auto
set PYEXE=python
python -c "import robosuite, mujoco, torch" >nul 2>&1
if errorlevel 1 (
    py -3.12 -c "import robosuite, mujoco, torch" >nul 2>&1
    if not errorlevel 1 set PYEXE=py -3.12
)
echo ============================================================
echo   PJ7 Robotic Imitation Learning: End-to-End Reproduction
echo ============================================================
if "%MODE%"=="auto" (
    %PYEXE% -c "import robosuite, mujoco, torch" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] MuJoCo/robosuite not installed locally - running audit, E11 CPU smoke and offline pytest.
        %PYEXE% reproduce.py --mode audit
        %PYEXE% reproduce.py --mode e11-smoke
        %PYEXE% -m pytest tests -q
    ) else (
        echo [INFO] Detected MuJoCo + robosuite + torch - running FULL LIVE reproduction and offline pytest.
        %PYEXE% -m pytest tests -q
        %PYEXE% reproduce.py --mode all --workers 1 --device cpu --color-n 10
    )
) else (
    %PYEXE% reproduce.py --mode %*
)
