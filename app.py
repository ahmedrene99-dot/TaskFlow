
import sqlite3
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash
)

app = Flask(__name__)
app.secret_key = "taskflow-secret-key"

DATABASE = "tasks.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                priority TEXT DEFAULT 'Mellem',
                deadline TEXT
            )
        """)

        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(tasks)")
        ]

        if "priority" not in columns:
            conn.execute("""
                ALTER TABLE tasks
                ADD COLUMN priority TEXT DEFAULT 'Mellem'
            """)

        if "deadline" not in columns:
            conn.execute("""
                ALTER TABLE tasks
                ADD COLUMN deadline TEXT
            """)


@app.route("/")
def home():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")
    priority_filter = request.args.get("priority", "all")

    query = "SELECT * FROM tasks WHERE 1=1"
    params = []

    if search:
        query += " AND text LIKE ?"
        params.append(f"%{search}%")

    if status == "active":
        query += " AND done = 0"
    elif status == "completed":
        query += " AND done = 1"

    if priority_filter in ["Lav", "Mellem", "Høj"]:
        query += " AND priority = ?"
        params.append(priority_filter)

    query += " ORDER BY id DESC"

    with get_db() as conn:
        tasks = conn.execute(query, params).fetchall()

        total = conn.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]

        completed = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE done = 1"
        ).fetchone()[0]

        active = total - completed

        high_priority = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE priority = 'Høj' AND done = 0"
        ).fetchone()[0]

    return render_template(
        "index.html",
        tasks=tasks,
        total=total,
        completed=completed,
        active=active,
        high_priority=high_priority,
        search=search,
        status=status,
        priority_filter=priority_filter
    )


@app.route("/add", methods=["POST"])
def add_task():
    text = request.form.get("task", "").strip()
    priority = request.form.get("priority", "Mellem")
    deadline = request.form.get("deadline", "")

    if priority not in ["Lav", "Mellem", "Høj"]:
        priority = "Mellem"

    if text:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO tasks (text, done, priority, deadline)
                VALUES (?, 0, ?, ?)
            """, (text, priority, deadline))

        flash("Opgaven blev oprettet!", "success")

    return redirect(url_for("home"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    with get_db() as conn:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            return redirect(url_for("home"))

        if request.method == "POST":
            text = request.form.get("task", "").strip()
            priority = request.form.get("priority", "Mellem")
            deadline = request.form.get("deadline", "")

            if priority not in ["Lav", "Mellem", "Høj"]:
                priority = "Mellem"

            if text:
                conn.execute("""
                    UPDATE tasks
                    SET text = ?, priority = ?, deadline = ?
                    WHERE id = ?
                """, (text, priority, deadline, task_id))

                flash("Opgaven blev opdateret!", "success")
                return redirect(url_for("home"))

    return render_template("edit.html", task=task)


@app.route("/complete/<int:task_id>", methods=["POST"])
def complete_task(task_id):
    with get_db() as conn:
        conn.execute("""
            UPDATE tasks
            SET done = CASE WHEN done = 0 THEN 1 ELSE 0 END
            WHERE id = ?
        """, (task_id,))

    return redirect(url_for("home"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

    flash("Opgaven blev slettet.", "success")
    return redirect(url_for("home"))


init_db()


if __name__ == "__main__":
    app.run(debug=True)

