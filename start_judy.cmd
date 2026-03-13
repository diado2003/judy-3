@echo off
setlocal

set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"

if not exist "%OLLAMA_EXE%" (
  echo [ERROR] Ollama not found at "%OLLAMA_EXE%".
  echo Install Ollama first: winget install -e --id Ollama.Ollama
  pause
  exit /b 1
)

echo Starting Ollama server in a new window...
start "Ollama Server" "%OLLAMA_EXE%" serve

echo Starting Streamlit app...
python -m streamlit run judy_ollama.py
