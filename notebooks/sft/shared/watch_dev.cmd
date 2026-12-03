@echo off
setlocal
pushd "%~dp0..\..\.."
uv run --locked python notebooks\sft\shared\watch_dev.py %*
set "dev_exit=%errorlevel%"
popd
exit /b %dev_exit%
