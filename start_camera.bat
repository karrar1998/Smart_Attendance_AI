@echo off
call .venv\Scripts\activate.bat
set /p lecture=Lecture name: 
set /p classroom=Classroom (example Classroom 1): 
set /p camera=Camera source (Enter for configured phone, 0, RTSP URL, or HTTP URL): 
if "%camera%"=="" set camera=rtsp://192.168.68.100:8554/live
python ai\face_detection.py --lecture "%lecture%" --classroom "%classroom%" --camera "%camera%"
pause
