from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date
import sqlite3

app = Flask(__name__)
app.secret_key = "studyplanner2024"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class User(UserMixin):
    def __init__(self, id, username, password):
        self.id = id
        self.username = username
        self.password = password

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    if user:
        return User(user[0], user[1], user[2])
    return None

def get_db():
    conn = sqlite3.connect("tasks.db")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            deadline TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            user_id INTEGER
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        conn = get_db()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            conn.close()
            return redirect("/login")
        except:
            conn.close()
            error = "Username already taken, try another!"
            return render_template("register.html", error=error)
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[2], password):
            login_user(User(user[0], user[1], user[2]))
            return redirect("/")
        return render_template("login.html", error="Invalid username or password")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/login")

@app.route("/")
@app.route("/filter/<subject>")
@login_required
def home(subject=None):
    conn = get_db()
    c = conn.cursor()
    today = date.today().isoformat()
    if subject:
        c.execute("SELECT * FROM tasks WHERE completed = 0 AND subject = ? AND user_id = ? ORDER BY deadline ASC", (subject, current_user.id))
    else:
        c.execute("SELECT * FROM tasks WHERE completed = 0 AND user_id = ? ORDER BY deadline ASC", (current_user.id,))
    all_pending = c.fetchall()
    due_today = [t for t in all_pending if t[3] == today]
    tasks = [t for t in all_pending if t[3] != today]
    c.execute("SELECT * FROM tasks WHERE completed = 1 AND user_id = ? ORDER BY deadline ASC", (current_user.id,))
    completed = c.fetchall()
    c.execute("SELECT DISTINCT subject FROM tasks WHERE completed = 0 AND user_id = ?", (current_user.id,))
    subjects = [row[0] for row in c.fetchall()]
    conn.close()
    total = len(all_pending) + len(completed)
    return render_template("index.html", tasks=tasks, completed=completed, today=today, total=total, subjects=subjects, active_subject=subject, due_today=due_today)

@app.route("/add", methods=["POST"])
@login_required
def add_task():
    title = request.form["title"]
    subject = request.form["subject"]
    deadline = request.form["deadline"]
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO tasks (title, subject, deadline, user_id) VALUES (?, ?, ?, ?)", (title, subject, deadline, current_user.id))
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/complete/<int:task_id>")
@login_required
def complete_task(task_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE tasks SET completed = 1 WHERE id = ? AND user_id = ?", (task_id, current_user.id))
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/delete/<int:task_id>")
@login_required
def delete_task(task_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, current_user.id))
    conn.commit()
    conn.close()
    return redirect("/")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)