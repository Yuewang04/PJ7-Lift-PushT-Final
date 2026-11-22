@echo off
setlocal
echo ============================================================
echo   PJ7 Robotic Imitation Learning: Automated Reproduction
echo   Fudan University Machine Learning Course Project (ICE50015.02)
echo ============================================================
echo.

echo [1/3] Verifying MANIFEST.sha256 integrity...
python "03_代码与复现\rebuild_manifest.py" --check
if errorlevel 1 (
    echo [ERROR] Manifest check failed!
    exit /b 1
)

echo.
echo [2/3] Verifying All 10 Benchmark Reproduction Scores...
python "03_代码与复现\scripts_v4xx\verify_all_benchmarks.py"
if errorlevel 1 (
    echo [ERROR] Benchmark reproduction verification failed!
    exit /b 1
)

echo.
echo [3/3] Verifying Seed Pairing and Statistical Containment...
python "03_代码与复现\single_env_rebuild\verify_seed_pairing.py"
if errorlevel 1 (
    echo [ERROR] Seed pairing verification failed!
    exit /b 1
)

echo.
echo ============================================================
echo   [SUCCESS] ALL REPRODUCTION AND INTEGRITY CHECKS PASSED 100%%!
echo ============================================================
exit /b 0
