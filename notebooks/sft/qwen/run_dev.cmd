@echo off
setlocal
pushd "%~dp0..\..\.."
uv run --locked --group modal python notebooks\sft\shared\run_dev.py --model qwen2.5-coder-7b %*
set "dev_exit=%errorlevel%"
popd
exit /b %dev_exit%
