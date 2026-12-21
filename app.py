
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "smart-reminder-change-this-key"

DB_PATH = Path(__file__).with_name("smart_reminder.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                instructions TEXT,
                reminder_time TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                due_date TEXT
            )
        """)


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        medicines = conn.execute(
            "SELECT * FROM medicines WHERE user_id=?",
            (session["user_id"],)
        ).fetchall()

        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id=?",
            (session["user_id"],)
        ).fetchall()

    return render_template(
        "index.html",
        medicines=medicines,
        tasks=tasks,
        user_name=session["user_name"]
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill all fields.")
            return redirect(url_for("register"))

        try:
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password))
                )
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE email=?",
                (email,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/add_medicine", methods=["POST"])
def add_medicine():
    if "user_id" not in session:
        return redirect(url_for("login"))

    name = request.form.get("name", "").strip()
    instructions = request.form.get("instructions", "")
    reminder_time = request.form.get("reminder_time", "")

    if name and reminder_time:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO medicines
                (user_id, name, instructions, reminder_time)
                VALUES (?, ?, ?, ?)
            """, (session["user_id"], name, instructions, reminder_time))

    return redirect(url_for("home"))


@app.route("/add_task", methods=["POST"])
def add_task():
    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form.get("title", "").strip()
    due_date = request.form.get("due_date", "")

    if title:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO tasks (user_id, title, due_date)
                VALUES (?, ?, ?)
            """, (session["user_id"], title, due_date))

    return redirect(url_for("home"))


@app.route("/delete_medicine/<int:medicine_id>")
def delete_medicine(medicine_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        conn.execute(
            "DELETE FROM medicines WHERE id=? AND user_id=?",
            (medicine_id, session["user_id"])
        )

    return redirect(url_for("home"))


@app.route("/delete_task/<int:task_id>")
def delete_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        conn.execute(
            "DELETE FROM tasks WHERE id=? AND user_id=?",
            (task_id, session["user_id"])
        )

    return redirect(url_for("home"))


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

