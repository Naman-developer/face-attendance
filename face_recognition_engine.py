"""
Face Recognition module — wraps OpenCV camera capture and DeepFace verification.
Handles face registration (capture & save) and real-time recognition.
"""

import os
import cv2
import numpy as np
from deepface import DeepFace
from config import (
    FACE_IMAGES_DIR,
    CAMERA_INDEX,
    RECOGNITION_MODEL,
    DETECTOR_BACKEND,
    DISTANCE_METRIC,
    RECOGNITION_THRESHOLD,
)


class FaceRecognitionEngine:
    """Manages camera capture, face registration, and recognition."""

    def __init__(self):
        self.cap = None
        self._ensure_face_dir()

    # ─── Directory Setup ────────────────────────────────────────────

    @staticmethod
    def _ensure_face_dir():
        """Create the face images directory if it doesn't exist."""
        os.makedirs(FACE_IMAGES_DIR, exist_ok=True)

    # ─── Camera Controls ────────────────────────────────────────────

    def start_camera(self):
        """Open the default webcam."""
        if self.cap is not None and self.cap.isOpened():
            return True
        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        return self.cap.isOpened()

    def stop_camera(self):
        """Release the webcam."""
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
        self.cap = None

    def read_frame(self):
        """Read a single frame from the webcam. Returns (success, frame)."""
        if self.cap is None or not self.cap.isOpened():
            return False, None
        return self.cap.read()

    # ─── Face Detection (lightweight, for live bounding boxes) ──────

    @staticmethod
    def detect_faces_haar(frame):
        """
        Use OpenCV's Haar cascade to detect faces in a frame.
        Returns list of (x, y, w, h) tuples.
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        faces = cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60)
        )
        return faces if len(faces) > 0 else []

    # ─── Face Registration ──────────────────────────────────────────

    def register_face(self, frame, employee_id):
        """
        Save a captured face image for the given employee ID.
        Returns the saved file path, or None on failure.
        """
        if frame is None:
            return None

        # Detect faces to ensure there's exactly one face
        faces = self.detect_faces_haar(frame)
        if len(faces) == 0:
            return None  # No face found

        # Crop to the largest face region (with some padding)
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        pad = 40
        y1 = max(0, y - pad)
        y2 = min(frame.shape[0], y + h + pad)
        x1 = max(0, x - pad)
        x2 = min(frame.shape[1], x + w + pad)
        face_crop = frame[y1:y2, x1:x2]

        # Save
        filename = f"{employee_id}.jpg"
        filepath = os.path.join(FACE_IMAGES_DIR, filename)
        cv2.imwrite(filepath, face_crop)
        return filepath

    # ─── Face Recognition ───────────────────────────────────────────

    def recognize_face(self, frame):
        """
        Attempt to match a face in the given frame against all registered faces.
        Returns (employee_id, confidence) or (None, 0) if no match found.
        """
        if frame is None:
            return None, 0

        # Ensure there are registered face images
        registered = self._get_registered_images()
        if not registered:
            return None, 0

        best_match_id = None
        best_distance = float("inf")

        for emp_id, img_path in registered:
            try:
                result = DeepFace.verify(
                    img1_path=frame,          # numpy array (current frame)
                    img2_path=img_path,        # file path of registered face
                    model_name=RECOGNITION_MODEL,
                    detector_backend=DETECTOR_BACKEND,
                    distance_metric=DISTANCE_METRIC,
                    enforce_detection=False,
                )
                distance = result.get("distance", 1.0)
                verified = result.get("verified", False)

                if verified and distance < best_distance:
                    best_distance = distance
                    best_match_id = emp_id

            except Exception:
                # If DeepFace fails on a particular comparison, skip it
                continue

        if best_match_id is not None:
            # Convert distance to a confidence percentage
            confidence = round(max(0, (1 - best_distance)) * 100, 1)
            return best_match_id, confidence

        return None, 0

    # ─── Helpers ────────────────────────────────────────────────────

    def _get_registered_images(self):
        """
        Return list of (employee_id, image_path) for all registered faces.
        """
        results = []
        if not os.path.isdir(FACE_IMAGES_DIR):
            return results
        for fname in os.listdir(FACE_IMAGES_DIR):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                emp_id = os.path.splitext(fname)[0]
                full_path = os.path.join(FACE_IMAGES_DIR, fname)
                results.append((emp_id, full_path))
        return results

    def is_face_registered(self, employee_id):
        """Check if a face image exists for the given employee."""
        for ext in (".jpg", ".jpeg", ".png"):
            path = os.path.join(FACE_IMAGES_DIR, f"{employee_id}{ext}")
            if os.path.isfile(path):
                return True
        return False

    def delete_face_image(self, employee_id):
        """Remove the face image for an employee."""
        for ext in (".jpg", ".jpeg", ".png"):
            path = os.path.join(FACE_IMAGES_DIR, f"{employee_id}{ext}")
            if os.path.isfile(path):
                os.remove(path)
                return True
        return False

    @staticmethod
    def draw_face_boxes(frame, faces, color=(99, 102, 241), thickness=2):
        """Draw rectangles around detected faces with a futuristic style."""
        for (x, y, w, h) in faces:
            # Main rectangle
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)
            # Corner accents (top-left)
            corner_len = 20
            cv2.line(frame, (x, y), (x + corner_len, y), color, thickness + 1)
            cv2.line(frame, (x, y), (x, y + corner_len), color, thickness + 1)
            # Corner accents (top-right)
            cv2.line(frame, (x + w, y), (x + w - corner_len, y), color, thickness + 1)
            cv2.line(frame, (x + w, y), (x + w, y + corner_len), color, thickness + 1)
            # Corner accents (bottom-left)
            cv2.line(frame, (x, y + h), (x + corner_len, y + h), color, thickness + 1)
            cv2.line(frame, (x, y + h), (x, y + h - corner_len), color, thickness + 1)
            # Corner accents (bottom-right)
            cv2.line(frame, (x + w, y + h), (x + w - corner_len, y + h), color, thickness + 1)
            cv2.line(frame, (x + w, y + h), (x + w, y + h - corner_len), color, thickness + 1)
        return frame
