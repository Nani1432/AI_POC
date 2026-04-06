# Run Script for AI Natural Language to SQL Query System

Write-Host "--- Starting Backend (FastAPI) and Frontend (Streamlit) ---" -ForegroundColor Green

# Start Backend in a new window
# This way you can see the logs for both separately
# Using the python executable directly to bypass strict PowerShell Execution Policies
Start-Process powershell -ArgumentList "-NoExit -Command .\venv\Scripts\python.exe -m uvicorn backend.app:app --host 0.0.0.0 --port 8001 --reload"

# Start Frontend in this window
# Using the python executable directly to bypass strict PowerShell Execution Policies
.\venv\Scripts\python.exe -m streamlit run frontend/streamlit_app.py
