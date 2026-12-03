@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0..\..\.."
if errorlevel 1 exit /b 1
call uv run --locked --group modal python notebooks\sft\shared\run_sft.py --model gemma-4-e4b %*
set "sftExitCode=%ERRORLEVEL%"
popd
exit /b %sftExitCode%
