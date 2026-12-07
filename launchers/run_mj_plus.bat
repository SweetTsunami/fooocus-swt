@echo off
rem fooocus-swt launcher. Your normal run.bat is untouched; this only picks a preset.
rem RealVisXL V5 + MJ v5.2 mimic LoRA 0.25 + UltraSharp upscaler + face fix after U + MJ skin
setlocal
set "REPO=%~dp0.."
set "PY=%~dp0..\..\python_embeded\python.exe"
set "PYFLAGS=-s"
if not exist "%PY%" (
    rem not the Windows standalone package: use the python on PATH (activate your venv first)
    set "PY=python"
    set "PYFLAGS="
)
rem the gallery page runs in its own window; a second copy just fails to bind the port and exits
start "Fooocus gallery" /min "%PY%" %PYFLAGS% "%REPO%\extras\swt_gallery.py"
"%PY%" %PYFLAGS% "%REPO%\entry_with_update.py" --preset mj_plus %*
pause
