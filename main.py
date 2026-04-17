"""
FaceTrack Pro — Face Recognition Attendance System
===================================================
Entry point for the application.

Launch this file to start the system:
    python main.py
"""

import os
# Hide TensorFlow logs to keep output clean
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

print("=" * 55)
print("  FaceTrack Pro — Face Recognition Attendance System")
print("=" * 55)
print("  Starting application...")
print("  Tech Stack: CustomTkinter + OpenCV + DeepFace + MySQL")
print("  (Please wait a few moments while the recognition engine loads...)")
print("=" * 55)

from app import FaceAttendanceApp


def main():
    app = FaceAttendanceApp()
    app.mainloop()

if __name__ == "__main__":
    main()
