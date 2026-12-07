@echo off
rem fooocus-swt launcher. Your normal run.bat is untouched; this only picks a preset.
rem Searchable gallery of everything in outputs, at http://127.0.0.1:7866/
setlocal
set "REPO=%~dp0.."
set "PY=%~dp0..\..\python_embeded\python.exe"
set "PYFLAGS=-s"
if not exist "%PY%" (
    rem not the Windows standalone package: use the python on PATH (activate your venv first)
    set "PY=python"
    set "PYFLAGS="
)
"%PY%" %PYFLAGS% "%REPO%\extras\swt_gallery.py" %*
pause
