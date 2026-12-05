import os
from functools import wraps

import mysql.connector
from flask import (Flask, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "result_db"),
}
PASS_MARK = 35


def query(sql, params=(), one=False, commit=False):
    """Run one SQL statement and return rows (or the new row id if commit=True)."""
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        if commit:
            conn.commit()
            return cur.lastrowid
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        cur.close()
        conn.close()


def summarize(results):
    """Total, percentage, grade and pass/fail for a list of subject results."""
    if not results:
        return {"total": 0, "max": 0, "percent": 0, "grade": "-", "passed": False}
    total = sum(r["marks"] for r in results)
    max_total = len(results) * 100
    percent = round(total * 100 / max_total, 2)
    passed = all(r["marks"] >= PASS_MARK for r in results)
    if not passed:
        grade = "F"
    elif percent >= 90:
        grade = "A+"
    elif percent >= 80:
        grade = "A"
    elif percent >= 70:
        grade = "B"
    elif percent >= 60:
        grade = "C"
    elif percent >= 50:
        grade = "D"
    else:
        grade = "E"
    return {"total": total, "max": max_total, "percent": percent,
            "grade": grade, "passed": passed}


def login_required(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in first.", "error")
                return redirect(url_for("admin_login" if role == "admin" else "student_login"))
            return view(*args, **kwargs)
        return wrapper
    return decorator


@app.route("/")
def home():
    return redirect(url_for("student_login"))


# ---------- Student ----------
@app.route("/login", methods=["GET", "POST"])
def student_login():
    if request.method == "POST":
        roll_no = request.form["roll_no"].strip()
        student = query("SELECT * FROM students WHERE roll_no = %s", (roll_no,), one=True)
        if student and check_password_hash(student["password_hash"], request.form["password"]):
            session.clear()
            session.update(role="student", student_id=student["id"])
            return redirect(url_for("my_result"))
        flash("Invalid roll number or password.", "error")
    return render_template("login.html", title="Student Login", admin=False)


@app.route("/result")
@login_required("student")
def my_result():
    student = query("SELECT * FROM students WHERE id = %s", (session["student_id"],), one=True)
    results = query("SELECT subject, marks FROM results WHERE student_id = %s ORDER BY subject",
                    (student["id"],))
    return render_template("my_result.html", student=student, results=results,
                           summary=summarize(results), pass_mark=PASS_MARK)


# ---------- Admin ----------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin = query("SELECT * FROM admins WHERE username = %s",
                      (request.form["username"].strip(),), one=True)
        if admin and check_password_hash(admin["password_hash"], request.form["password"]):
            session.clear()
            session.update(role="admin", admin=admin["username"])
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html", title="Admin Login", admin=True)


@app.route("/admin")
@login_required("admin")
def dashboard():
    students = query("""SELECT s.id, s.roll_no, s.name, s.branch,
                               COUNT(r.id) AS subjects, COALESCE(SUM(r.marks), 0) AS total
                        FROM students s LEFT JOIN results r ON r.student_id = s.id
                        GROUP BY s.id ORDER BY s.roll_no""")
    return render_template("dashboard.html", students=students)


@app.route("/admin/student/add", methods=["GET", "POST"])
@login_required("admin")
def add_student():
    if request.method == "POST":
        f = request.form
        try:
            query("INSERT INTO students (roll_no, name, branch, password_hash) VALUES (%s,%s,%s,%s)",
                  (f["roll_no"].strip(), f["name"].strip(), f["branch"].strip(),
                   generate_password_hash(f["password"])), commit=True)
            flash("Student added.", "success")
            return redirect(url_for("dashboard"))
        except mysql.connector.IntegrityError:
            flash("That roll number already exists.", "error")
    return render_template("add_student.html")


@app.route("/admin/student/<int:student_id>", methods=["GET", "POST"])
@login_required("admin")
def student_detail(student_id):
    student = query("SELECT * FROM students WHERE id = %s", (student_id,), one=True)
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        subject = request.form["subject"].strip()
        try:
            marks = int(request.form["marks"])
        except ValueError:
            marks = -1
        if not subject or not 0 <= marks <= 100:
            flash("Enter a subject and marks between 0 and 100.", "error")
        else:
            query("""INSERT INTO results (student_id, subject, marks) VALUES (%s,%s,%s)
                     ON DUPLICATE KEY UPDATE marks = %s""",
                  (student_id, subject, marks, marks), commit=True)
            flash("Result saved.", "success")
        return redirect(url_for("student_detail", student_id=student_id))
    results = query("SELECT id, subject, marks FROM results WHERE student_id = %s ORDER BY subject",
                    (student_id,))
    return render_template("student_detail.html", student=student, results=results,
                           summary=summarize(results), pass_mark=PASS_MARK)


@app.post("/admin/result/<int:result_id>/delete")
@login_required("admin")
def delete_result(result_id):
    row = query("SELECT student_id FROM results WHERE id = %s", (result_id,), one=True)
    if row:
        query("DELETE FROM results WHERE id = %s", (result_id,), commit=True)
        flash("Result deleted.", "success")
        return redirect(url_for("student_detail", student_id=row["student_id"]))
    return redirect(url_for("dashboard"))


@app.post("/admin/student/<int:student_id>/delete")
@login_required("admin")
def delete_student(student_id):
    query("DELETE FROM students WHERE id = %s", (student_id,), commit=True)
    flash("Student deleted.", "success")
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    role = session.get("role")
    session.clear()
    return redirect(url_for("admin_login" if role == "admin" else "student_login"))


if __name__ == "__main__":
    app.run(debug=True)
