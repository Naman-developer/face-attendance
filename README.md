# 🎯 FaceTrack Pro — Face Recognition Attendance System

A premium desktop application for automated attendance tracking using **face recognition** technology.

![Python](https://img.shields.io/badge/Python-3.9+-blue?style=for-the-badge&logo=python)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-5.2-green?style=for-the-badge)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8-red?style=for-the-badge)
![DeepFace](https://img.shields.io/badge/DeepFace-0.0.89-purple?style=for-the-badge)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange?style=for-the-badge)

---

## ✨ Features

| Feature | Description |
|---|---|
| 📊 **Dashboard** | Real-time stats (total students, present, absent, checked out) with today's attendance table |
| 📸 **Mark Attendance** | Live camera feed with face detection boxes + one-click check-in/check-out via DeepFace recognition |
| 🧑 **Register Face** | Capture a face photo from the webcam and register with student details (ID, name, hostel room no, etc.) |
| 👥 **Student Management** | View, search, and delete registered students |
| 📋 **Attendance Log** | Browse attendance records with date-range filters and quick shortcuts (Today, Week, Month) |

---

## 🏗️ Tech Stack

- **UI Framework:** [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — modern dark-themed desktop GUI
- **Camera & Detection:** [OpenCV](https://opencv.org/) — real-time webcam capture + Haar Cascade face detection
- **Face Recognition:** [DeepFace](https://github.com/serengil/deepface) — deep learning face verification (VGG-Face model)
- **Database:** [MySQL](https://www.mysql.com/) — persistent storage for students and attendance records
- **Image Processing:** [Pillow](https://python-pillow.org/) — image conversion for UI display

---

## 📁 Project Structure

```
face attendance/
├── main.py                     # Entry point
├── app.py                      # Main GUI application (CustomTkinter)
├── config.py                   # Configuration (DB, colors, settings)
├── database.py                 # MySQL database operations
├── face_recognition_engine.py  # OpenCV + DeepFace face recognition
├── requirements.txt            # Python dependencies
├── face_data/                  # Auto-created: stores registered face images
└── README.md                   # This file
```

---

## 🚀 Setup & Installation

### Prerequisites

1. **Python 3.9+** installed
2. **MySQL Server** running locally (e.g., XAMPP, MySQL Workbench, or standalone MySQL)
3. A **webcam** connected to your computer

### Step 1: Install Dependencies

```bash
cd "face attendance"
pip install -r requirements.txt
```

### Step 2: Configure MySQL

Open `config.py` and update the database credentials:

```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_PASSWORD_HERE",   # ← Set your MySQL password
    "database": "face_attendance_db",
    "port": 3306,
}
```

> The database and tables will be **auto-created** on first launch.

### Step 3: Run the Application

```bash
python main.py
```

---

## 📖 How to Use

### 1️⃣ Register a Student
1. Go to **Register Face** from the sidebar
2. Click **Start Camera** and look at the webcam
3. Fill in the student details (ID, Name, Hostel Room No, etc.)
4. Click **Capture & Register** — the system saves your face photo and details

### 2️⃣ Mark Attendance
1. Go to **Mark Attendance** from the sidebar
2. Start the camera and look at the webcam
3. Click **Recognize Face** — DeepFace verifies your identity
4. Click **Check In** or **Check Out** as needed

### 3️⃣ View Records
- **Dashboard** shows today's summary with stats cards
- **Attendance Log** lets you search by date range
- **Students** page lets you search and manage registered students

---

## ⚙️ Configuration Options

Key settings in `config.py`:

| Setting | Default | Description |
|---|---|---|
| `CAMERA_INDEX` | `0` | Webcam index (0 = default camera) |
| `RECOGNITION_MODEL` | `VGG-Face` | DeepFace model (options: VGG-Face, Facenet, ArcFace, Dlib) |
| `DETECTOR_BACKEND` | `opencv` | Face detector (options: opencv, ssd, mtcnn, retinaface) |
| `RECOGNITION_THRESHOLD` | `0.40` | Matching strictness (lower = stricter) |
| `DISTANCE_METRIC` | `cosine` | Similarity metric (cosine, euclidean, euclidean_l2) |

---

## 🎨 UI Theme

The app features a **dark futuristic** theme with:
- Deep navy backgrounds (`#0a0e17`, `#111827`)
- Indigo accent colors (`#6366f1`)
- Glassmorphic card design
- Smooth corner radius on all elements
- Color-coded status indicators (green = success, red = danger, amber = warning)

---

## 📝 License

This project is for educational purposes. Feel free to modify and use it.
"# face-attendance" 
