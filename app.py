# app.py
from flask import Flask, render_template, request, jsonify, redirect, session, url_for
# import der Flask Bibliothek von der Klasse Flask und der Funktion render_template (unterscheidbar wegen groß und kleinschreibung)
# Flask Hauptanwendung zum erstellen einer Webanwendung, render_template Funktion zum Anzeigen von HTML-Templates: 
# Nimmt eine Template-Datei (z.B. "index.html"), Ersetzt Platzhalter mit echten Werten, Gibt fertiges HTML zurück, das der Browser anzeigen kann
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import g # 'g' ist mein Request-Kontext (hier kann ich die DB-Verbindung „zwischenparken“)
import os

app = Flask(__name__) #erstellt neue 
# __name__ = enthält den Namen der aktuellen Datei ("app")
# Flask(__name__) = erstellt eine Webanwendung und gibt Flask den Dateinamen
# app = = speichert die Webanwendung (nicht den Dateinamen!) in der Variable app

# ⚠️ in der Entwicklung okay; in Produktion aus ENV laden
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-very-secret")

# (optional) sinnvolle Defaults
app.config.update(
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,  # in Produktion: True (HTTPS)
)

DB_PATH = Path(__file__).with_name("db.sqlite3")  # ich speichere die DB-Datei neben app.py

def get_db():
    # ich hole mir pro Request genau EINE DB-Verbindung und cache sie in 'g'
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row  # ich möchte dict-ähnliche Zeilen zurückbekommen
    return g.db

@app.teardown_appcontext
def close_db(_exc):
    # nach dem Request mache ich die Verbindung wieder zu
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    # ich lege meine Tabelle an, falls sie noch nicht existiert
    db = get_db()
    # benutzer zuerst (wegen Foreign Key)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        """
    )
    # aktive todos mit Foreign Key Constraint
    db.execute(
    """
    CREATE TABLE IF NOT EXISTS active_todos (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        user_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """
    )
    # archivierte todos mit Foreign Key Constraint
    db.execute(
    """
    CREATE TABLE IF NOT EXISTS archived_todos (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        user_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """
    )
    db.commit()

def row_to_dict(row):   # rows sind sqlite3.Row → ich konvertiere sie in „echte“ dicts
    return {"id": row["id"], "text": row["text"], "done": bool(row["done"])}

# ---------------- Auth-Hilfen ----------------

def current_user_id():
    return session.get("user_id")

def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view

# ---------------- Auth-Routen ----------------

# Login liegt auf "/"
@app.route("/", methods=["GET", "POST"])
def login():
    # schon eingeloggt? -> direkt zur Todo-Seite
    if "user_id" in session:
        return redirect(url_for("todos"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            return render_template("login.html", error="Bitte Benutzername und Passwort eingeben.")

        db = get_db()
        row = db.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,)).fetchone()
        if not row or not check_password_hash(row["password_hash"], password):
            return render_template("login.html", error="Ungültige Zugangsdaten.")

        # login ok
        session.clear()
        session["user_id"] = row["id"]
        session["username"] = username  # optional, für Anzeige
        return redirect(url_for("todos"))

    # GET -> Formular anzeigen
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("todos"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            return render_template("register.html", error="Bitte Benutzername und Passwort angeben.")

        db = get_db()
        # existiert der Benutzer schon?
        exists = db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            return render_template("register.html", error="Benutzername ist bereits vergeben.")

        pw_hash = generate_password_hash(password)
        cur = db.execute("INSERT INTO users(username, password_hash) VALUES(?, ?)", (username, pw_hash))
        db.commit()

        # Auto-Login nach Registrierung (optional)
        session.clear()
        session["user_id"] = cur.lastrowid
        session["username"] = username
        return redirect(url_for("todos"))

    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------- Geschützte HTML-Seite ----------------

@app.route("/todos")
@login_required
def todos():
    return render_template("index.html")

# ---------------- API (alle geschützt) ----------------

@app.get("/api/active")
@login_required
def list_active():
    db = get_db()
    rows = db.execute(
        "SELECT id, text, done FROM active_todos WHERE user_id = ? ORDER BY id ASC",
        (current_user_id(),)
    ).fetchall()
    items = [row_to_dict(r) for r in rows]
    return jsonify({"items": items}), 200

@app.post("/api/active")
@login_required
def create_active():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text ist leer"}), 400

    db = get_db()
    cur = db.execute(
        "INSERT INTO active_todos(text, done, user_id) VALUES(?, 0, ?)",
        (text, current_user_id())
    )
    db.commit()
    new_id = cur.lastrowid
    return jsonify({"id": new_id, "text": text, "done": False}), 201

@app.patch("/api/active/<int:todo_id>")
@login_required
def toggle_done(todo_id):
    db = get_db()
    row = db.execute(
        "SELECT id, text, done FROM active_todos WHERE id = ? AND user_id = ?",
        (todo_id, current_user_id())
    ).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404
    new_done = 0 if row["done"] else 1
    db.execute("UPDATE active_todos SET done = ? WHERE id = ? AND user_id = ?", (new_done, todo_id, current_user_id()))
    db.commit()
    return jsonify({"id": row["id"], "text": row["text"], "done": bool(new_done)}), 200

@app.get("/api/archive")
@login_required
def list_archive():
    db = get_db()
    rows = db.execute(
        "SELECT id, text, done FROM archived_todos WHERE user_id = ? ORDER BY id ASC",
        (current_user_id(),)
    ).fetchall()
    items = [row_to_dict(r) for r in rows]
    return jsonify({"items": items}), 200

@app.post("/api/active/<int:todo_id>/archive")
@login_required
def move_to_archive(todo_id):
    db = get_db()
    row = db.execute(
        "SELECT id, text, done FROM active_todos WHERE id = ? AND user_id = ?",
        (todo_id, current_user_id())
    ).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404

    db.execute("INSERT INTO archived_todos(text, done, user_id) VALUES(?, ?, ?)", (row["text"], row["done"], current_user_id()))
    db.execute("DELETE FROM active_todos WHERE id = ? AND user_id = ?", (todo_id, current_user_id()))
    db.commit()
    return jsonify({"moved": True}), 200

@app.post("/api/archive/<int:todo_id>/activate")
@login_required
def move_to_active(todo_id):
    db = get_db()
    row = db.execute(
        "SELECT id, text, done FROM archived_todos WHERE id = ? AND user_id = ?",
        (todo_id, current_user_id())
    ).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404

    db.execute("INSERT INTO active_todos(text, done, user_id) VALUES(?, ?, ?)", (row["text"], row["done"], current_user_id()))
    db.execute("DELETE FROM archived_todos WHERE id = ? AND user_id = ?", (todo_id, current_user_id()))
    db.commit()
    return jsonify({"moved": True}), 200

@app.delete("/api/active/<int:todo_id>")
@login_required
def delete_active(todo_id):
    db = get_db()
    cur = db.execute("DELETE FROM active_todos WHERE id = ? AND user_id = ?", (todo_id, current_user_id()))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "id nicht gefunden"}), 404
    return jsonify({"deleted": True}), 200

@app.delete("/api/archive/<int:todo_id>")
@login_required
def delete_archive(todo_id):
    db = get_db()
    cur = db.execute("DELETE FROM archived_todos WHERE id = ? AND user_id = ?", (todo_id, current_user_id()))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "id nicht gefunden"}), 404
    return jsonify({"deleted": True}), 200


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True, host="0.0.0.0", port=8000)