@echo off
rem fooocus-swt launcher. Your normal run.bat is untouched; this only picks a preset.
rem RealVisXL V5, stock Fooocus look (same as PR 1)
setlocal
set "REPO=%~dp0.."
set "PY=%~dp0..\..\python_embeded\python.exe"
set "PYFLAGS=-s"
if not exist "%PY%" (
    rem not the Windows standalone package: use the python on PATH (activate your venv first)
    set "PY=python"
    set "PYFLAGS="
)
"%PY%" %PYFLAGS% "%REPO%\entry_with_update.py" --preset mj %*
pause
