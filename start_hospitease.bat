@echo off
cd /d "%~dp0"
echo Starting HospitEase Smart Hospitalization App on http://localhost:8520 ...
"C:\Users\nayan\AppData\Local\Python\bin\python.exe" -m streamlit run app.py --server.port 8520 --browser.gatherUsageStats false
pause
