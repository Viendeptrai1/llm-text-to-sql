@echo off
setlocal
pushd "%~dp0..\..\.."
uv run --locked --group modal python notebooks\sft\shared\run_dev.py --model gemma-4-e4b --fallback-profile huynghiem %*
set "dev_exit=%errorlevel%"
popd
exit /b %dev_exit%
