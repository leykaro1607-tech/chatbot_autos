@echo off
echo ========================================
echo  Rasa Server - Puerto 5005
echo ========================================
python -m rasa run --enable-api --cors "*" --port 5005
pause
