"""
Database module — handles all MySQL operations for the Face Attendance System.
Creates the database and tables on first run, then provides CRUD helpers.
"""

import mysql.connector
from mysql.connector import Error
from datetime import datetime, date
from config import DB_CONFIG


class Database:
    """MySQL database manager for the attendance system."""

    def __init__(self):
        self.connection = None
        self._initialize_database()

    # ─── Connection Helpers ─────────────────────────────────────────

    def _get_server_connection(self):
        """Connect to MySQL server (no specific database)."""
        cfg = DB_CONFIG.copy()
        cfg.pop("database", None)
        return mysql.connector.connect(**cfg)

    def _get_connection(self):
        """Get or create a connection to the target database."""
        if self.connection is None or not self.connection.is_connected():
            self.connection = mysql.connector.connect(**DB_CONFIG)
        return self.connection

    def _execute(self, query, params=None, fetch=False, fetchone=False, commit=False):
        """General-purpose query executor."""
        conn = self._get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if commit:
                conn.commit()
                return cursor.lastrowid
            if fetchone:
                return cursor.fetchone()
            if fetch:
                return cursor.fetchall()
        except Error as e:
            print(f"[DB ERROR] {e}")
            if commit:
                conn.rollback()
            raise
        finally:
            cursor.close()

    # ─── Initialization ─────────────────────────────────────────────

    def _initialize_database(self):
        """Create the database and tables if they don't exist."""
        # 1. Create the database
        try:
            conn = self._get_server_connection()
            cursor = conn.cursor()
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.close()
            conn.close()
        except Error as e:
            print(f"[DB INIT ERROR] Could not create database: {e}")
            raise

        # 2. Create tables
        self._create_tables()

    def _create_tables(self):
        """Create all required tables."""
        employees_table = """
        CREATE TABLE IF NOT EXISTS employees (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            employee_id     VARCHAR(20)  NOT NULL UNIQUE,
            name            VARCHAR(100) NOT NULL,
            department      VARCHAR(100) DEFAULT '',
            designation     VARCHAR(100) DEFAULT '',
            email           VARCHAR(150) DEFAULT '',
            phone           VARCHAR(20)  DEFAULT '',
            face_image_path VARCHAR(500) DEFAULT '',
            registered_at   DATETIME     DEFAULT CURRENT_TIMESTAMP,
            is_active       TINYINT(1)   DEFAULT 1,
            INDEX idx_emp_id (employee_id)
        ) ENGINE=InnoDB
        """

        attendance_table = """
        CREATE TABLE IF NOT EXISTS attendance (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            employee_id   VARCHAR(20)  NOT NULL,
            name          VARCHAR(100) NOT NULL,
            date          DATE         NOT NULL,
            check_in      TIME         DEFAULT NULL,
            check_out     TIME         DEFAULT NULL,
            status        VARCHAR(20)  DEFAULT 'Present',
            confidence    FLOAT        DEFAULT 0.0,
            INDEX idx_att_emp (employee_id),
            INDEX idx_att_date (date),
            UNIQUE KEY unique_daily (employee_id, date)
        ) ENGINE=InnoDB
        """

        self._execute(employees_table, commit=True)
        self._execute(attendance_table, commit=True)

    # ─── Employee CRUD ──────────────────────────────────────────────

    def add_employee(self, employee_id, name, department="", designation="",
                     email="", phone="", face_image_path=""):
        """Register a new employee."""
        query = """
            INSERT INTO employees (employee_id, name, department, designation,
                                   email, phone, face_image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        return self._execute(
            query,
            (employee_id, name, department, designation, email, phone, face_image_path),
            commit=True,
        )

    def get_employee(self, employee_id):
        """Fetch a single employee by their ID string."""
        return self._execute(
            "SELECT * FROM employees WHERE employee_id = %s AND is_active = 1",
            (employee_id,),
            fetchone=True,
        )

    def get_all_employees(self):
        """Return all active employees."""
        return self._execute(
            "SELECT * FROM employees WHERE is_active = 1 ORDER BY name",
            fetch=True,
        )

    def update_employee(self, employee_id, **fields):
        """Update employee fields dynamically."""
        if not fields:
            return
        set_clause = ", ".join(f"{k} = %s" for k in fields)
        values = list(fields.values()) + [employee_id]
        self._execute(
            f"UPDATE employees SET {set_clause} WHERE employee_id = %s",
            values,
            commit=True,
        )

    def delete_employee(self, employee_id):
        """Soft-delete an employee."""
        self._execute(
            "UPDATE employees SET is_active = 0 WHERE employee_id = %s",
            (employee_id,),
            commit=True,
        )

    def search_employees(self, keyword):
        """Search employees by name or ID."""
        like = f"%{keyword}%"
        return self._execute(
            "SELECT * FROM employees WHERE is_active = 1 AND "
            "(name LIKE %s OR employee_id LIKE %s) ORDER BY name",
            (like, like),
            fetch=True,
        )

    def employee_id_exists(self, employee_id):
        """Check if an employee ID already exists."""
        row = self._execute(
            "SELECT COUNT(*) AS cnt FROM employees WHERE employee_id = %s",
            (employee_id,),
            fetchone=True,
        )
        return row and row["cnt"] > 0

    # ─── Attendance Operations ──────────────────────────────────────

    def mark_check_in(self, employee_id, name, confidence=0.0):
        """Mark attendance check-in for today."""
        today = date.today()
        now = datetime.now().strftime("%H:%M:%S")

        # Check if already checked in today
        existing = self._execute(
            "SELECT * FROM attendance WHERE employee_id = %s AND date = %s",
            (employee_id, today),
            fetchone=True,
        )
        if existing:
            return "already_checked_in"

        self._execute(
            "INSERT INTO attendance (employee_id, name, date, check_in, status, confidence) "
            "VALUES (%s, %s, %s, %s, 'Present', %s)",
            (employee_id, name, today, now, confidence),
            commit=True,
        )
        return "checked_in"

    def mark_check_out(self, employee_id):
        """Mark attendance check-out for today."""
        today = date.today()
        now = datetime.now().strftime("%H:%M:%S")

        existing = self._execute(
            "SELECT * FROM attendance WHERE employee_id = %s AND date = %s",
            (employee_id, today),
            fetchone=True,
        )
        if not existing:
            return "no_check_in"
        if existing.get("check_out"):
            return "already_checked_out"

        self._execute(
            "UPDATE attendance SET check_out = %s WHERE employee_id = %s AND date = %s",
            (now, employee_id, today),
            commit=True,
        )
        return "checked_out"

    def get_today_attendance(self):
        """Get all attendance records for today."""
        return self._execute(
            "SELECT * FROM attendance WHERE date = %s ORDER BY check_in DESC",
            (date.today(),),
            fetch=True,
        )

    def get_attendance_by_date(self, target_date):
        """Get attendance for a specific date."""
        return self._execute(
            "SELECT * FROM attendance WHERE date = %s ORDER BY check_in DESC",
            (target_date,),
            fetch=True,
        )

    def get_attendance_by_employee(self, employee_id, limit=30):
        """Get recent attendance for an employee."""
        return self._execute(
            "SELECT * FROM attendance WHERE employee_id = %s ORDER BY date DESC LIMIT %s",
            (employee_id, limit),
            fetch=True,
        )

    def get_attendance_range(self, start_date, end_date):
        """Attendance records within a date range."""
        return self._execute(
            "SELECT * FROM attendance WHERE date BETWEEN %s AND %s ORDER BY date DESC, check_in DESC",
            (start_date, end_date),
            fetch=True,
        )

    # ─── Dashboard Stats ────────────────────────────────────────────

    def get_dashboard_stats(self):
        """Return summary statistics for the dashboard."""
        total_emp = self._execute(
            "SELECT COUNT(*) AS cnt FROM employees WHERE is_active = 1",
            fetchone=True,
        )
        today_present = self._execute(
            "SELECT COUNT(*) AS cnt FROM attendance WHERE date = %s",
            (date.today(),),
            fetchone=True,
        )
        today_checked_out = self._execute(
            "SELECT COUNT(*) AS cnt FROM attendance WHERE date = %s AND check_out IS NOT NULL",
            (date.today(),),
            fetchone=True,
        )

        total = total_emp["cnt"] if total_emp else 0
        present = today_present["cnt"] if today_present else 0
        checked_out = today_checked_out["cnt"] if today_checked_out else 0
        absent = max(0, total - present)

        return {
            "total_employees": total,
            "present_today": present,
            "absent_today": absent,
            "checked_out": checked_out,
        }

    # ─── Cleanup ────────────────────────────────────────────────────

    def close(self):
        """Close the database connection."""
        if self.connection and self.connection.is_connected():
            self.connection.close()
