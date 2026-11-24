@echo off
REM ============================================================
REM  Demo-count comparison: 20 vs 50 demos (course requirement #3)
REM  Eval band: 9500-9519 (first use, does not consume 9000-9019)
REM
REM  Usage:
REM    run_democount_20v50.bat eval    evaluate only (needs 11 ckpts in 03_act)
REM    run_democount_20v50.bat train   train 11 cells first, then evaluate
REM
REM  Notes:
REM    - uses the original scripts in scripts/ unchanged
REM    - only overrides MUJOCO_GL (Windows has no EGL)
REM    - 20 episodes per cell, replan every 1 step, 250-step cap
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0.."
set MUJOCO_GL=glfw
if "%PY%"=="" set PY=python
set SCRIPT=scripts
set ACT=03_act
set DEMO=02_demos
set EVALDIR=04_eval

set SEEDS=
for /L %%i in (9500,1,9519) do set SEEDS=!SEEDS! %%i

if not exist "%EVALDIR%" mkdir "%EVALDIR%"
if not exist "%ACT%" mkdir "%ACT%"

if /I "%~1"=="train" goto TRAIN
goto EVAL

:TRAIN
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos.hdf5"     --n 20 --steps 16000 --seed 1111 --aug  --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos.hdf5"     --n 20 --steps 16000 --seed 2222 --aug  --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos.hdf5"     --n 50 --steps 16000 --seed 1111 --aug  --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos.hdf5"     --n 50 --steps 16000 --seed 2222 --aug  --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos.hdf5"     --n 50 --steps 16000 --seed 3333 --aug  --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 20 --steps 16000 --seed 1111 --call --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 20 --steps 16000 --seed 2222 --call --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 20 --steps 16000 --seed 3333 --call --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 50 --steps 16000 --seed 1111 --call --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 50 --steps 16000 --seed 2222 --call --img-aug --device cuda:0
%PY% "%SCRIPT%\02_train_act.py" --demos "%DEMO%\lift_demos_cal.hdf5" --n 50 --steps 16000 --seed 3333 --call --img-aug --device cuda:0

:EVAL
echo [eval] band: %SEEDS%
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_aug_n20_seed1111_ia.pt"  --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_aug_n20_s1111
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_aug_n20_seed2222_ia.pt"  --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_aug_n20_s2222
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_aug_n50_seed1111_ia.pt"  --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_aug_n50_s1111
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_aug_n50_seed2222_ia.pt"  --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_aug_n50_s2222
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_aug_n50_seed3333_ia.pt"  --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_aug_n50_s3333
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n20_seed1111_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n20_s1111
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n20_seed2222_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n20_s2222
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n20_seed3333_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n20_s3333
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n50_seed1111_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n50_s1111
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n50_seed2222_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n50_s2222
%PY% "%SCRIPT%\03_eval_act.py" --ckpts "%ACT%\act_call_n50_seed3333_ia.pt" --no-oracle --seeds %SEEDS% --replan-list 1 --device cuda:0 --out-prefix eval_dc_call_n50_s3333

echo.
echo [done] per-cell logs: %EVALDIR%\eval_dc_*.json
echo [done] summary: python scripts_v4xx\build_democount_evidence.py --legacy-dir %EVALDIR%\legacy_band_9000
endlocal
