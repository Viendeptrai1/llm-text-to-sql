@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0..\..\.."
if errorlevel 1 exit /b 1
call uv run --locked --group modal python notebooks\sft\shared\run_sft.py --model qwen2.5-coder-7b %*
set "sftExitCode=%ERRORLEVEL%"
popd
exit /b %sftExitCode%
