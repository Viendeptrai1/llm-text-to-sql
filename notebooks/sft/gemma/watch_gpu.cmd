@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0..\..\.."
if errorlevel 1 exit /b 1
call uv run --locked --group modal python -u notebooks\sft\shared\watch_gpu.py --model gemma-4-e4b %*
set "sftExitCode=%ERRORLEVEL%"
popd
exit /b %sftExitCode%
