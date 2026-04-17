"""
Configuration settings for the Face Recognition Attendance System.
Update these values to match your MySQL setup.
"""

# ─── MySQL Database Configuration ───────────────────────────────────
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",          # ← Set your MySQL root password here
    "database": "face_attendance_db",
    "port": 3306,
}

# ─── Application Settings ──────────────────────────────────────────
APP_TITLE = "FaceTrack Pro — Attendance System"
APP_VERSION = "1.0.0"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 780

# ─── Face Recognition Settings ─────────────────────────────────────
FACE_IMAGES_DIR = "face_data"         # Directory to store registered face images
CAMERA_INDEX = 1                       # Default camera index (0 = built-in webcam)
RECOGNITION_MODEL = "VGG-Face"        # DeepFace model: VGG-Face, Facenet, ArcFace, etc.
DETECTOR_BACKEND = "opencv"           # Detector: opencv, ssd, mtcnn, retinaface
DISTANCE_METRIC = "cosine"            # Metric: cosine, euclidean, euclidean_l2
RECOGNITION_THRESHOLD = 0.40          # Lower = stricter matching

# ─── UI Theme Colors (Dark Futuristic) ─────────────────────────────
COLORS = {
    "bg_dark":       "#0a0e17",
    "bg_card":       "#111827",
    "bg_card_hover": "#1a2332",
    "bg_sidebar":    "#0d1321",
    "accent":        "#6366f1",        # Indigo
    "accent_hover":  "#818cf8",
    "accent_glow":   "#4f46e5",
    "success":       "#10b981",
    "success_glow":  "#059669",
    "warning":       "#f59e0b",
    "danger":        "#ef4444",
    "danger_glow":   "#dc2626",
    "text_primary":  "#f1f5f9",
    "text_secondary":"#94a3b8",
    "text_muted":    "#64748b",
    "border":        "#1e293b",
    "border_light":  "#334155",
    "gradient_start":"#6366f1",
    "gradient_end":  "#a855f7",
    "cyan":          "#06b6d4",
    "pink":          "#ec4899",
}
