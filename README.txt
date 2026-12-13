SMART ATTENDANCE AI - Quick Start
1) Double-click start_web.bat, then open http://127.0.0.1:5000
2) Add/import students and upload face photos named with Student ID (1006.jpg).
3) Add classrooms and lectures in the web interface.
4) Double-click start_camera.bat for webcam or phone-camera attendance.
5) For a phone IP camera, enter its stream URL, for example:
   python ai\face_detection.py --lecture "Name" --classroom "Classroom 1" --camera "rtsp://PHONE_IP:8554/live"
   or python ai\face_detection.py --lecture "Name" --classroom "Classroom 1" --camera "http://PHONE_IP:8080/video"
   The configured phone stream is: rtsp://192.168.68.100:8554/live
   The phone and computer must be on the same Wi-Fi network.
6) Reports can be filtered and exported to Excel from the Reports page.
Note: Face data is biometric data. Keep the project/database on an authorized university computer/server and restrict access.
