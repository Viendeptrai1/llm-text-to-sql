@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0..\..\.."
if errorlevel 1 exit /b 1
call uv run --locked --group modal python -u notebooks\sft\shared\watch_sft.py --model qwen2.5-coder-7b %*
set "sftExitCode=%ERRORLEVEL%"
popd
exit /b %sftExitCode%
