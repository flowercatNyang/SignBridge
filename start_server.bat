@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.10 or newer and enable Python on PATH.
  pause
  exit /b 1
)
if not exist "backend\.env" (
  %PY% -c "import secrets; from pathlib import Path; p=Path('backend/.env'); p.open('x', encoding='utf-8').write(p.with_name('.env.example').read_text(encoding='utf-8').replace('ASSISTANT_ACCESS_TOKEN=', 'ASSISTANT_ACCESS_TOKEN='+secrets.token_urlsafe(32)))"
  if errorlevel 1 exit /b 1
  echo Enter NVIDIA_API_KEY or set LLM_MODE=mock. For a trusted LAN set HOST=0.0.0.0.
  echo Save the file and close Notepad to start the server.
  start /wait "" notepad.exe "backend\.env"
)
%PY% -m backend.server
if errorlevel 1 (
  pause
  exit /b 1
)
