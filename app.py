"""
FaceTrack Pro — Face Recognition Attendance System
Main application with a premium dark-themed CustomTkinter UI.

Modules:
  • Dashboard       — live stats, recent attendance
  • Mark Attendance — camera feed with real-time face recognition
  • Register Face   — capture and register new students
  • Students        — view / search / manage registered students
  • Attendance Log  — browse and filter attendance records
"""

import customtkinter as ctk
from PIL import Image, ImageTk, ImageDraw, ImageFont
import cv2
import threading
import os
from datetime import datetime, date, timedelta

from config import (
    APP_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT, COLORS,
)
from database import Database
from face_recognition_engine import FaceRecognitionEngine


# ─── CustomTkinter Setup ───────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ═══════════════════════════════════════════════════════════════════
#  MAIN APPLICATION CLASS
# ═══════════════════════════════════════════════════════════════════
class FaceAttendanceApp(ctk.CTk):
    """Root application window."""

    def __init__(self):
        super().__init__()

        # ── Window Setup ────────────────────────────────────────────
        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(1100, 700)
        self.configure(fg_color=COLORS["bg_dark"])

        # ── Backend Initialization ──────────────────────────────────
        self.db = Database()
        self.engine = FaceRecognitionEngine()

        # ── State ───────────────────────────────────────────────────
        self.camera_running = False
        self.current_frame = None
        self.current_page = None
        self._after_ids = []       # track all after() callbacks for cleanup

        # ── Layout ──────────────────────────────────────────────────
        self._build_sidebar()
        self._build_content_area()

        # ── Show Dashboard ──────────────────────────────────────────
        self._show_dashboard()

        # ── Window close handler ────────────────────────────────────
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─────────────────────────────────────────────────────────────────
    #  SIDEBAR
    # ─────────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        """Create the left navigation sidebar."""
        self.sidebar = ctk.CTkFrame(
            self, width=260, corner_radius=0,
            fg_color=COLORS["bg_sidebar"],
            border_width=0,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # ── Logo / Brand ────────────────────────────────────────────
        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.pack(fill="x", padx=20, pady=(30, 10))

        # Gradient circle icon
        logo_canvas = ctk.CTkCanvas(
            brand_frame, width=48, height=48,
            bg=COLORS["bg_sidebar"], highlightthickness=0,
        )
        logo_canvas.pack(side="left", padx=(0, 12))
        # Draw a simple gradient circle as logo
        logo_canvas.create_oval(4, 4, 44, 44, fill=COLORS["accent"], outline=COLORS["accent_hover"], width=2)
        logo_canvas.create_text(24, 24, text="FT", fill="white", font=("Segoe UI", 14, "bold"))

        brand_text = ctk.CTkFrame(brand_frame, fg_color="transparent")
        brand_text.pack(side="left")
        ctk.CTkLabel(
            brand_text, text="FaceTrack",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_text, text="Pro Attendance",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        # Divider
        ctk.CTkFrame(
            self.sidebar, height=1, fg_color=COLORS["border"],
        ).pack(fill="x", padx=20, pady=(20, 15))

        # ── Navigation Buttons ──────────────────────────────────────
        self.nav_buttons = {}
        nav_items = [
            ("📊", "Dashboard",       self._show_dashboard),
            ("📸", "Mark Attendance",  self._show_mark_attendance),
            ("🧑", "Register Face",   self._show_register_face),
            ("👥", "Students",        self._show_employees),
            ("📋", "Attendance Log",  self._show_attendance_log),
        ]

        for icon, label, command in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}   {label}",
                font=ctk.CTkFont(family="Segoe UI", size=14),
                anchor="w",
                height=44,
                corner_radius=10,
                fg_color="transparent",
                text_color=COLORS["text_secondary"],
                hover_color=COLORS["bg_card_hover"],
                command=command,
            )
            btn.pack(fill="x", padx=14, pady=3)
            self.nav_buttons[label] = btn

        # ── Bottom Info ─────────────────────────────────────────────
        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=20, pady=20)

        ctk.CTkFrame(
            self.sidebar, height=1, fg_color=COLORS["border"],
        ).pack(side="bottom", fill="x", padx=20, pady=(0, 5))

        ctk.CTkLabel(
            bottom, text="v1.0.0  •  DeepFace + OpenCV",
            font=ctk.CTkFont(size=10), text_color=COLORS["text_muted"],
        ).pack(anchor="w")

    def _set_active_nav(self, active_label):
        """Highlight the currently active sidebar button."""
        for label, btn in self.nav_buttons.items():
            if label == active_label:
                btn.configure(
                    fg_color=COLORS["accent"],
                    text_color="#ffffff",
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_secondary"],
                )

    # ─────────────────────────────────────────────────────────────────
    #  CONTENT AREA
    # ─────────────────────────────────────────────────────────────────
    def _build_content_area(self):
        """Create the right-side content container."""
        self.content = ctk.CTkFrame(self, fg_color=COLORS["bg_dark"], corner_radius=0)
        self.content.pack(side="right", fill="both", expand=True)

    def _clear_content(self):
        """Remove all widgets from the content area and stop camera."""
        self._stop_camera()
        # Cancel pending after() calls
        for aid in self._after_ids:
            try:
                self.after_cancel(aid)
            except Exception:
                pass
        self._after_ids.clear()
        for widget in self.content.winfo_children():
            widget.destroy()

    # ─────────────────────────────────────────────────────────────────
    #  PAGE: DASHBOARD
    # ─────────────────────────────────────────────────────────────────
    def _show_dashboard(self):
        self._clear_content()
        self._set_active_nav("Dashboard")
        self.current_page = "dashboard"

        # Header
        self._page_header("📊  Dashboard", "Real-time overview of today's attendance")

        # Stats Cards
        stats = self.db.get_dashboard_stats()
        cards_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        cards_frame.pack(fill="x", padx=30, pady=(0, 20))

        card_data = [
            ("Total Students", str(stats["total_employees"]), COLORS["accent"], "👥"),
            ("Present Today",   str(stats["present_today"]),   COLORS["success"], "✅"),
            ("Absent Today",    str(stats["absent_today"]),    COLORS["danger"],  "❌"),
            ("Checked Out",     str(stats["checked_out"]),     COLORS["warning"], "🚪"),
        ]

        for i, (title, value, color, icon) in enumerate(card_data):
            card = ctk.CTkFrame(
                cards_frame, corner_radius=16,
                fg_color=COLORS["bg_card"],
                border_width=1, border_color=COLORS["border"],
            )
            card.pack(side="left", fill="both", expand=True, padx=(0 if i == 0 else 8, 8 if i < 3 else 0))

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(padx=20, pady=20)

            # Icon badge
            badge = ctk.CTkFrame(inner, width=48, height=48, corner_radius=12, fg_color=color)
            badge.pack(anchor="w")
            badge.pack_propagate(False)
            ctk.CTkLabel(badge, text=icon, font=ctk.CTkFont(size=20)).pack(expand=True)

            ctk.CTkLabel(
                inner, text=value,
                font=ctk.CTkFont(family="Segoe UI", size=36, weight="bold"),
                text_color=COLORS["text_primary"],
            ).pack(anchor="w", pady=(10, 2))
            ctk.CTkLabel(
                inner, text=title,
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
            ).pack(anchor="w")

        # Today's Attendance Table
        table_frame = ctk.CTkFrame(
            self.content, corner_radius=16,
            fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        table_frame.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Table header
        header_bar = ctk.CTkFrame(table_frame, fg_color="transparent")
        header_bar.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(
            header_bar, text="📋  Today's Attendance",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")
        ctk.CTkLabel(
            header_bar, text=date.today().strftime("%A, %B %d, %Y"),
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"],
        ).pack(side="right")

        # Column headers
        col_header = ctk.CTkFrame(table_frame, height=36, fg_color=COLORS["bg_dark"], corner_radius=8)
        col_header.pack(fill="x", padx=16, pady=(4, 0))
        cols = [("Student ID", 0.15), ("Name", 0.25), ("Check In", 0.2),
                ("Check Out", 0.2), ("Status", 0.2)]
        for text, weight in cols:
            ctk.CTkLabel(
                col_header, text=text,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_muted"],
            ).pack(side="left", expand=True, fill="x", padx=8)

        # Scrollable rows
        scroll = ctk.CTkScrollableFrame(
            table_frame, fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["border_light"],
        )
        scroll.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        records = self.db.get_today_attendance()
        if not records:
            ctk.CTkLabel(
                scroll, text="No attendance records for today yet.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
            ).pack(pady=40)
        else:
            for idx, rec in enumerate(records):
                row_color = COLORS["bg_card"] if idx % 2 == 0 else COLORS["bg_dark"]
                row = ctk.CTkFrame(scroll, height=40, fg_color=row_color, corner_radius=6)
                row.pack(fill="x", pady=1)
                row.pack_propagate(False)

                values = [
                    str(rec.get("employee_id", "")),
                    str(rec.get("name", "")),
                    str(rec.get("check_in", "—")),
                    str(rec.get("check_out", "—") or "—"),
                    str(rec.get("status", "")),
                ]
                for val in values:
                    ctk.CTkLabel(
                        row, text=val,
                        font=ctk.CTkFont(size=12),
                        text_color=COLORS["text_primary"],
                    ).pack(side="left", expand=True, fill="x", padx=8)

    # ─────────────────────────────────────────────────────────────────
    #  PAGE: MARK ATTENDANCE
    # ─────────────────────────────────────────────────────────────────
    def _show_mark_attendance(self):
        self._clear_content()
        self._set_active_nav("Mark Attendance")
        self.current_page = "mark_attendance"

        self._page_header("📸  Mark Attendance", "Look at the camera to check in or check out")

        main = ctk.CTkFrame(self.content, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Left: Camera Feed
        cam_frame = ctk.CTkFrame(
            main, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        cam_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        cam_header = ctk.CTkFrame(cam_frame, fg_color="transparent")
        cam_header.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(
            cam_header, text="📷  Live Camera",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        self.camera_status_label = ctk.CTkLabel(
            cam_header, text="● Offline",
            font=ctk.CTkFont(size=12), text_color=COLORS["danger"],
        )
        self.camera_status_label.pack(side="right")

        # Camera display label
        self.camera_label = ctk.CTkLabel(
            cam_frame, text="Camera feed will appear here\n\nClick 'Start Camera' below",
            font=ctk.CTkFont(size=14), text_color=COLORS["text_muted"],
            fg_color=COLORS["bg_dark"], corner_radius=12,
            width=520, height=390,
        )
        self.camera_label.pack(padx=20, pady=(4, 12))

        # Camera control buttons
        btn_row = ctk.CTkFrame(cam_frame, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 16))

        self.start_cam_btn = ctk.CTkButton(
            btn_row, text="▶  Start Camera", height=40, corner_radius=10,
            fg_color=COLORS["success"], hover_color=COLORS["success_glow"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._start_camera,
        )
        self.start_cam_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self.stop_cam_btn = ctk.CTkButton(
            btn_row, text="⏹  Stop Camera", height=40, corner_radius=10,
            fg_color=COLORS["danger"], hover_color=COLORS["danger_glow"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._stop_camera,
        )
        self.stop_cam_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        # Right: Recognition Result Panel
        result_frame = ctk.CTkFrame(
            main, width=320, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        result_frame.pack(side="right", fill="y", padx=(10, 0))
        result_frame.pack_propagate(False)

        ctk.CTkLabel(
            result_frame, text="🔍  Recognition",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(padx=20, pady=(20, 16))

        # Recognize button
        self.recognize_btn = ctk.CTkButton(
            result_frame, text="🔍  Recognize Face", height=48, corner_radius=12,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._recognize_face,
        )
        self.recognize_btn.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkFrame(result_frame, height=1, fg_color=COLORS["border"]).pack(fill="x", padx=20)

        # Result display
        self.result_name = ctk.CTkLabel(
            result_frame, text="—",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text_primary"],
        )
        self.result_name.pack(pady=(20, 4))

        self.result_id = ctk.CTkLabel(
            result_frame, text="",
            font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
        )
        self.result_id.pack(pady=(0, 16))

        ctk.CTkFrame(result_frame, height=1, fg_color=COLORS["border"]).pack(fill="x", padx=20)

        # Check-in / Check-out buttons
        self.checkin_btn = ctk.CTkButton(
            result_frame, text="✅  Check In", height=44, corner_radius=10,
            fg_color=COLORS["success"], hover_color=COLORS["success_glow"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._mark_action("in"),
            state="disabled",
        )
        self.checkin_btn.pack(fill="x", padx=20, pady=(16, 6))

        self.checkout_btn = ctk.CTkButton(
            result_frame, text="🚪  Check Out", height=44, corner_radius=10,
            fg_color=COLORS["warning"], hover_color="#d97706",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._mark_action("out"),
            state="disabled",
        )
        self.checkout_btn.pack(fill="x", padx=20, pady=(0, 16))

        # Status message
        self.mark_status = ctk.CTkLabel(
            result_frame, text="",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"],
            wraplength=260,
        )
        self.mark_status.pack(padx=20, pady=(0, 20))

        # Store the recognized employee info
        self._recognized_emp_id = None
        self._recognized_name = None
        self._recognized_confidence = 0

    # ─── Camera Helpers ─────────────────────────────────────────────

    def _start_camera(self):
        """Start the camera feed in a background thread."""
        if self.camera_running:
            return
        if not self.engine.start_camera():
            self.camera_status_label.configure(text="● Failed to open", text_color=COLORS["danger"])
            return
        self.camera_running = True
        self.camera_status_label.configure(text="● Live", text_color=COLORS["success"])
        self._update_camera_feed()

    def _stop_camera(self):
        """Stop the camera feed."""
        self.camera_running = False
        self.engine.stop_camera()
        try:
            self.camera_status_label.configure(text="● Offline", text_color=COLORS["danger"])
        except Exception:
            pass

    def _update_camera_feed(self):
        """Read frames and update the camera label (runs via after())."""
        if not self.camera_running or self.current_page not in ("mark_attendance", "register_face"):
            return

        ret, frame = self.engine.read_frame()
        if ret and frame is not None:
            self.current_frame = frame.copy()

            # Detect and draw face boxes
            faces = self.engine.detect_faces_haar(frame)
            frame = self.engine.draw_face_boxes(frame, faces)

            # Convert BGR → RGB → PIL → CTkImage
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb)
            pil_img = pil_img.resize((520, 390), Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(520, 390))
            try:
                self.camera_label.configure(image=ctk_img, text="")
                self.camera_label._ctk_image = ctk_img  # prevent garbage collection
            except Exception:
                return

        # Schedule next frame
        aid = self.after(30, self._update_camera_feed)
        self._after_ids.append(aid)

    def _recognize_face(self):
        """Run face recognition on the current frame."""
        if self.current_frame is None:
            self.mark_status.configure(text="⚠ Start the camera first!", text_color=COLORS["warning"])
            return

        self.recognize_btn.configure(state="disabled", text="⏳  Recognizing...")
        self.mark_status.configure(text="Processing face recognition...", text_color=COLORS["text_muted"])
        self.update_idletasks()

        # Run in a thread to keep UI responsive
        def _run():
            emp_id, confidence = self.engine.recognize_face(self.current_frame)
            self.after(0, lambda: self._on_recognition_result(emp_id, confidence))

        threading.Thread(target=_run, daemon=True).start()

    def _on_recognition_result(self, emp_id, confidence):
        """Handle recognition result on the main thread."""
        self.recognize_btn.configure(state="normal", text="🔍  Recognize Face")

        if emp_id is None:
            self.result_name.configure(text="Unknown", text_color=COLORS["danger"])
            self.result_id.configure(text="No matching face found")
            self.checkin_btn.configure(state="disabled")
            self.checkout_btn.configure(state="disabled")
            self.mark_status.configure(
                text="⚠ Face not recognized. Please register first.",
                text_color=COLORS["warning"],
            )
            self._recognized_emp_id = None
            return

        # Look up employee in DB
        emp = self.db.get_employee(emp_id)
        name = emp["name"] if emp else emp_id

        self._recognized_emp_id = emp_id
        self._recognized_name = name
        self._recognized_confidence = confidence

        self.result_name.configure(text=name, text_color=COLORS["success"])
        self.result_id.configure(text=f"ID: {emp_id}")
        self.checkin_btn.configure(state="normal")
        self.checkout_btn.configure(state="normal")
        self.mark_status.configure(
            text=f"✅ Face matched! Select an action.",
            text_color=COLORS["success"],
        )

    def _mark_action(self, action):
        """Check in or check out the recognized employee."""
        if not self._recognized_emp_id:
            return

        if action == "in":
            result = self.db.mark_check_in(
                self._recognized_emp_id, self._recognized_name, self._recognized_confidence
            )
            if result == "checked_in":
                self.mark_status.configure(
                    text=f"✅ {self._recognized_name} checked in at {datetime.now().strftime('%I:%M %p')}",
                    text_color=COLORS["success"],
                )
            elif result == "already_checked_in":
                self.mark_status.configure(
                    text=f"ℹ {self._recognized_name} is already checked in today.",
                    text_color=COLORS["warning"],
                )
        else:
            result = self.db.mark_check_out(self._recognized_emp_id)
            if result == "checked_out":
                self.mark_status.configure(
                    text=f"🚪 {self._recognized_name} checked out at {datetime.now().strftime('%I:%M %p')}",
                    text_color=COLORS["success"],
                )
            elif result == "no_check_in":
                self.mark_status.configure(
                    text=f"⚠ {self._recognized_name} has not checked in today.",
                    text_color=COLORS["warning"],
                )
            elif result == "already_checked_out":
                self.mark_status.configure(
                    text=f"ℹ {self._recognized_name} already checked out.",
                    text_color=COLORS["warning"],
                )

    # ─────────────────────────────────────────────────────────────────
    #  PAGE: REGISTER FACE
    # ─────────────────────────────────────────────────────────────────
    def _show_register_face(self):
        self._clear_content()
        self._set_active_nav("Register Face")
        self.current_page = "register_face"

        self._page_header("🧑  Register New Student", "Capture a face photo and fill in student details")

        main = ctk.CTkFrame(self.content, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Left: Camera + Capture
        cam_card = ctk.CTkFrame(
            main, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        cam_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        ctk.CTkLabel(
            cam_card, text="📷  Face Capture",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(padx=20, pady=(16, 8))

        self.camera_label = ctk.CTkLabel(
            cam_card, text="Camera feed will appear here\n\nClick 'Start Camera' below",
            font=ctk.CTkFont(size=14), text_color=COLORS["text_muted"],
            fg_color=COLORS["bg_dark"], corner_radius=12,
            width=480, height=360,
        )
        self.camera_label.pack(padx=20, pady=(4, 12))

        self.camera_status_label = ctk.CTkLabel(
            cam_card, text="● Offline",
            font=ctk.CTkFont(size=12), text_color=COLORS["danger"],
        )
        self.camera_status_label.pack()

        cam_btns = ctk.CTkFrame(cam_card, fg_color="transparent")
        cam_btns.pack(fill="x", padx=20, pady=(8, 16))

        ctk.CTkButton(
            cam_btns, text="▶  Start Camera", height=38, corner_radius=10,
            fg_color=COLORS["success"], hover_color=COLORS["success_glow"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._start_camera,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))

        ctk.CTkButton(
            cam_btns, text="⏹  Stop", height=38, corner_radius=10,
            fg_color=COLORS["danger"], hover_color=COLORS["danger_glow"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._stop_camera,
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

        # Right: Registration Form
        form_card = ctk.CTkFrame(
            main, width=360, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        form_card.pack(side="right", fill="y", padx=(10, 0))
        form_card.pack_propagate(False)

        ctk.CTkLabel(
            form_card, text="📝  Student Details",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(padx=20, pady=(20, 16))

        # Form fields
        form_fields = ctk.CTkScrollableFrame(form_card, fg_color="transparent")
        form_fields.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.reg_entries = {}
        fields = [
            ("Student ID *", "employee_id", "e.g. STU001"),
            ("Full Name *",   "name",        "e.g. John Doe"),
            ("Hostel Room No", "department",   "e.g. 101"),
            ("Hostel Name",   "designation",  "e.g. Boys Hostel A"),
            ("Email",         "email",        "e.g. john@example.com"),
            ("Phone",         "phone",        "e.g. +91 98765 43210"),
        ]

        for label_text, key, placeholder in fields:
            ctk.CTkLabel(
                form_fields, text=label_text,
                font=ctk.CTkFont(size=12), text_color=COLORS["text_secondary"],
            ).pack(anchor="w", pady=(8, 2))
            entry = ctk.CTkEntry(
                form_fields, height=38, corner_radius=8,
                fg_color=COLORS["bg_dark"], border_color=COLORS["border"],
                text_color=COLORS["text_primary"],
                placeholder_text=placeholder,
                placeholder_text_color=COLORS["text_muted"],
                font=ctk.CTkFont(size=13),
            )
            entry.pack(fill="x")
            self.reg_entries[key] = entry

        # Register button
        self.register_btn = ctk.CTkButton(
            form_card, text="📸  Capture & Register", height=48, corner_radius=12,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._register_employee,
        )
        self.register_btn.pack(fill="x", padx=20, pady=(6, 10))

        # Status
        self.reg_status = ctk.CTkLabel(
            form_card, text="",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"],
            wraplength=300,
        )
        self.reg_status.pack(padx=20, pady=(0, 16))

    def _register_employee(self):
        """Capture face and register a new employee."""
        emp_id = self.reg_entries["employee_id"].get().strip()
        name = self.reg_entries["name"].get().strip()

        if not emp_id or not name:
            self.reg_status.configure(
                text="⚠ Student ID and Name are required!",
                text_color=COLORS["danger"],
            )
            return

        if self.db.employee_id_exists(emp_id):
            self.reg_status.configure(
                text=f"⚠ Student ID '{emp_id}' already exists!",
                text_color=COLORS["danger"],
            )
            return

        if self.current_frame is None:
            self.reg_status.configure(
                text="⚠ Start the camera and ensure your face is visible!",
                text_color=COLORS["warning"],
            )
            return

        # Capture face
        self.reg_status.configure(text="📸 Capturing face...", text_color=COLORS["text_muted"])
        self.update_idletasks()

        face_path = self.engine.register_face(self.current_frame, emp_id)
        if face_path is None:
            self.reg_status.configure(
                text="⚠ No face detected in frame! Please look at the camera.",
                text_color=COLORS["danger"],
            )
            return

        # Save to DB
        try:
            self.db.add_employee(
                employee_id=emp_id,
                name=name,
                department=self.reg_entries["department"].get().strip(),
                designation=self.reg_entries["designation"].get().strip(),
                email=self.reg_entries["email"].get().strip(),
                phone=self.reg_entries["phone"].get().strip(),
                face_image_path=face_path,
            )
            self.reg_status.configure(
                text=f"✅ {name} (ID: {emp_id}) registered successfully!",
                text_color=COLORS["success"],
            )
            # Clear form
            for entry in self.reg_entries.values():
                entry.delete(0, "end")
        except Exception as e:
            self.reg_status.configure(
                text=f"❌ Registration failed: {str(e)}",
                text_color=COLORS["danger"],
            )

    # ─────────────────────────────────────────────────────────────────
    #  PAGE: EMPLOYEES
    # ─────────────────────────────────────────────────────────────────
    def _show_employees(self):
        self._clear_content()
        self._set_active_nav("Students")
        self.current_page = "employees"

        self._page_header("👥  Registered Students", "View and manage all registered students")

        # Toolbar
        toolbar = ctk.CTkFrame(self.content, fg_color="transparent")
        toolbar.pack(fill="x", padx=30, pady=(0, 12))

        self.emp_search = ctk.CTkEntry(
            toolbar, width=300, height=40, corner_radius=10,
            fg_color=COLORS["bg_card"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text="🔍  Search by name or ID...",
            placeholder_text_color=COLORS["text_muted"],
            font=ctk.CTkFont(size=13),
        )
        self.emp_search.pack(side="left")
        self.emp_search.bind("<KeyRelease>", self._on_employee_search)

        ctk.CTkButton(
            toolbar, text="🔄  Refresh", height=40, width=120, corner_radius=10,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=13),
            command=self._show_employees,
        ).pack(side="right")

        # Table
        table_card = ctk.CTkFrame(
            self.content, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Column headers
        col_header = ctk.CTkFrame(table_card, height=40, fg_color=COLORS["bg_dark"], corner_radius=8)
        col_header.pack(fill="x", padx=16, pady=(16, 0))
        cols = ["Student ID", "Name", "Hostel Room No", "Hostel Name", "Email", "Phone", "Actions"]
        for text in cols:
            ctk.CTkLabel(
                col_header, text=text,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_muted"],
            ).pack(side="left", expand=True, fill="x", padx=6)

        # Scrollable rows
        self.emp_scroll = ctk.CTkScrollableFrame(
            table_card, fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["border_light"],
        )
        self.emp_scroll.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        self._populate_employee_list()

    def _populate_employee_list(self, keyword=""):
        """Fill the employee table rows."""
        # Clear existing rows
        for w in self.emp_scroll.winfo_children():
            w.destroy()

        employees = (
            self.db.search_employees(keyword) if keyword
            else self.db.get_all_employees()
        )

        if not employees:
            ctk.CTkLabel(
                self.emp_scroll, text="No students found.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
            ).pack(pady=40)
            return

        for idx, emp in enumerate(employees):
            row_color = COLORS["bg_card"] if idx % 2 == 0 else COLORS["bg_dark"]
            row = ctk.CTkFrame(self.emp_scroll, height=42, fg_color=row_color, corner_radius=6)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)

            values = [
                emp.get("employee_id", ""),
                emp.get("name", ""),
                emp.get("department", ""),
                emp.get("designation", ""),
                emp.get("email", ""),
                emp.get("phone", ""),
            ]
            for val in values:
                ctk.CTkLabel(
                    row, text=val,
                    font=ctk.CTkFont(size=12),
                    text_color=COLORS["text_primary"],
                ).pack(side="left", expand=True, fill="x", padx=6)

            # Delete button
            del_btn = ctk.CTkButton(
                row, text="🗑", width=36, height=30, corner_radius=6,
                fg_color=COLORS["danger"], hover_color=COLORS["danger_glow"],
                font=ctk.CTkFont(size=14),
                command=lambda eid=emp["employee_id"]: self._delete_employee(eid),
            )
            del_btn.pack(side="right", padx=(2, 8))

    def _on_employee_search(self, event=None):
        """Handle employee search input."""
        keyword = self.emp_search.get().strip()
        self._populate_employee_list(keyword)

    def _delete_employee(self, employee_id):
        """Delete (deactivate) an employee after confirmation."""
        dialog = ctk.CTkInputDialog(
            text=f"Type '{employee_id}' to confirm deletion:",
            title="Confirm Delete",
        )
        result = dialog.get_input()
        if result == employee_id:
            self.db.delete_employee(employee_id)
            self.engine.delete_face_image(employee_id)
            self._populate_employee_list()

    # ─────────────────────────────────────────────────────────────────
    #  PAGE: ATTENDANCE LOG
    # ─────────────────────────────────────────────────────────────────
    def _show_attendance_log(self):
        self._clear_content()
        self._set_active_nav("Attendance Log")
        self.current_page = "attendance_log"

        self._page_header("📋  Attendance Log", "Browse attendance records by date range")

        # Filters
        filters = ctk.CTkFrame(self.content, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 12))

        # Date range inputs
        date_frame = ctk.CTkFrame(filters, fg_color="transparent")
        date_frame.pack(side="left")

        ctk.CTkLabel(
            date_frame, text="From:", font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, 6))

        self.log_from = ctk.CTkEntry(
            date_frame, width=130, height=38, corner_radius=8,
            fg_color=COLORS["bg_card"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text="YYYY-MM-DD",
            font=ctk.CTkFont(size=12),
        )
        self.log_from.pack(side="left", padx=(0, 12))
        self.log_from.insert(0, (date.today() - timedelta(days=7)).isoformat())

        ctk.CTkLabel(
            date_frame, text="To:", font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, 6))

        self.log_to = ctk.CTkEntry(
            date_frame, width=130, height=38, corner_radius=8,
            fg_color=COLORS["bg_card"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text="YYYY-MM-DD",
            font=ctk.CTkFont(size=12),
        )
        self.log_to.pack(side="left", padx=(0, 12))
        self.log_to.insert(0, date.today().isoformat())

        ctk.CTkButton(
            filters, text="🔍  Search", height=38, width=110, corner_radius=10,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._search_attendance_log,
        ).pack(side="left", padx=(8, 0))

        # Quick filters
        quick_frame = ctk.CTkFrame(filters, fg_color="transparent")
        quick_frame.pack(side="right")

        for label, days in [("Today", 0), ("Week", 7), ("Month", 30)]:
            ctk.CTkButton(
                quick_frame, text=label, width=70, height=34, corner_radius=8,
                fg_color=COLORS["bg_card"], hover_color=COLORS["bg_card_hover"],
                border_width=1, border_color=COLORS["border"],
                text_color=COLORS["text_secondary"],
                font=ctk.CTkFont(size=12),
                command=lambda d=days: self._quick_filter(d),
            ).pack(side="left", padx=3)

        # Table
        table_card = ctk.CTkFrame(
            self.content, corner_radius=16, fg_color=COLORS["bg_card"],
            border_width=1, border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Column headers
        col_header = ctk.CTkFrame(table_card, height=40, fg_color=COLORS["bg_dark"], corner_radius=8)
        col_header.pack(fill="x", padx=16, pady=(16, 0))
        cols = ["Student ID", "Name", "Date", "Check In", "Check Out", "Status"]
        for text in cols:
            ctk.CTkLabel(
                col_header, text=text,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_muted"],
            ).pack(side="left", expand=True, fill="x", padx=6)

        self.log_scroll = ctk.CTkScrollableFrame(
            table_card, fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["border_light"],
        )
        self.log_scroll.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        # Load default (last 7 days)
        self._search_attendance_log()

    def _search_attendance_log(self):
        """Fetch and display attendance records for the date range."""
        for w in self.log_scroll.winfo_children():
            w.destroy()

        try:
            start = self.log_from.get().strip()
            end = self.log_to.get().strip()
            records = self.db.get_attendance_range(start, end)
        except Exception:
            records = []

        if not records:
            ctk.CTkLabel(
                self.log_scroll, text="No attendance records found for this period.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
            ).pack(pady=40)
            return

        for idx, rec in enumerate(records):
            row_color = COLORS["bg_card"] if idx % 2 == 0 else COLORS["bg_dark"]
            row = ctk.CTkFrame(self.log_scroll, height=40, fg_color=row_color, corner_radius=6)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)

            values = [
                str(rec.get("employee_id", "")),
                str(rec.get("name", "")),
                str(rec.get("date", "")),
                str(rec.get("check_in", "—")),
                str(rec.get("check_out", "—") or "—"),
                str(rec.get("status", "")),
            ]
            for val in values:
                ctk.CTkLabel(
                    row, text=val,
                    font=ctk.CTkFont(size=12),
                    text_color=COLORS["text_primary"],
                ).pack(side="left", expand=True, fill="x", padx=6)

    def _quick_filter(self, days):
        """Set the date range to the last N days and search."""
        self.log_from.delete(0, "end")
        self.log_to.delete(0, "end")
        self.log_to.insert(0, date.today().isoformat())
        self.log_from.insert(0, (date.today() - timedelta(days=days)).isoformat())
        self._search_attendance_log()

    # ─────────────────────────────────────────────────────────────────
    #  SHARED UI HELPERS
    # ─────────────────────────────────────────────────────────────────
    def _page_header(self, title, subtitle):
        """Create a consistent page header."""
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 18))

        ctk.CTkLabel(
            header, text=title,
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text=subtitle,
            font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(2, 0))

    # ─────────────────────────────────────────────────────────────────
    #  CLEANUP
    # ─────────────────────────────────────────────────────────────────
    def _on_close(self):
        """Clean up resources and close the application."""
        self.camera_running = False
        self.engine.stop_camera()
        self.db.close()
        self.destroy()


# ═══════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = FaceAttendanceApp()
    app.mainloop()
