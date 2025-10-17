# app.py
from flask import Flask, render_template, request, jsonify
# import der Flask Bibliothek von der Klasse Flask und der Funktion render_template (unterscheidbar wegen groß und kleinschreibung)
# Flask Hauptanwendung zum erstellen einer Webanwendung, render_template Funktion zum Anzeigen von HTML-Templates: 
# Nimmt eine Template-Datei (z.B. "index.html"), Ersetzt Platzhalter mit echten Werten, Gibt fertiges HTML zurück, das der Browser anzeigen kann
import sqlite3
from pathlib import Path
from flask import g # 'g' ist mein Request-Kontext (hier kann ich die DB-Verbindung „zwischenparken“)

app = Flask(__name__) #erstellt neue 
# __name__ = enthält den Namen der aktuellen Datei ("app")
# Flask(__name__) = erstellt eine Webanwendung und gibt Flask den Dateinamen
# app = = speichert die Webanwendung (nicht den Dateinamen!) in der Variable app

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
    # aktive todos
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS active_todos (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    # archivierte todos (eigene tabelle)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS archived_todos (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    db.commit()

# --- Startseite / Template ---
@app.route("/")
def home():
    return render_template("index.html")

def row_to_dict(row):   # rows sind sqlite3.Row → ich konvertiere sie in „echte“ dicts
    return {"id": row["id"], "text": row["text"], "done": bool(row["done"])}

# --- API: aktive Todos ---
# Wenn ein Request auf /api/active kommt, rufe diese Python-Funktion auf.
# Liste lesen (GET)
@app.get("/api/active")
def list_active():
    db = get_db()
    rows = db.execute("SELECT id, text, done FROM active_todos ORDER BY id ASC").fetchall()
    items = [row_to_dict(r) for r in rows]
    return jsonify({"items": items}), 200


# Eintrag anlegen (POST)
# POST nimmt JSON an, validiert, speichert, antwortet mit 201.
@app.post("/api/active")
def create_active():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text ist leer"}), 400

    db = get_db()
    cur = db.execute("INSERT INTO active_todos(text, done) VALUES(?, 0)", (text,))
    db.commit()
    new_id = cur.lastrowid
    return jsonify({"id": new_id, "text": text, "done": False}), 201

@app.patch("/api/active/<int:todo_id>")
def toggle_done(todo_id):
    # PATCH bedeutet: ich ändere teilweise ein bestehendes objekt (hier nur das done-flag)
    db = get_db()
    row = db.execute("SELECT id, text, done FROM active_todos WHERE id = ?", (todo_id,)).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404
    new_done = 0 if row["done"] else 1
    db.execute("UPDATE active_todos SET done = ? WHERE id = ?", (new_done, todo_id))
    db.commit()
    return jsonify({"id": row["id"], "text": row["text"], "done": bool(new_done)}), 200

# liste der archivierten
@app.get("/api/archive")
def list_archive():
    db = get_db()
    rows = db.execute("SELECT id, text, done FROM archived_todos ORDER BY id ASC").fetchall()
    items = [row_to_dict(r) for r in rows]
    return jsonify({"items": items}), 200

# von aktiv → archiv verschieben
@app.post("/api/active/<int:todo_id>/archive")
def move_to_archive(todo_id):
    db = get_db()
    row = db.execute("SELECT id, text, done FROM active_todos WHERE id = ?", (todo_id,)).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404

    # in archiv einfügen, aus aktiv löschen
    db.execute("INSERT INTO archived_todos(text, done) VALUES(?, ?)", (row["text"], row["done"]))
    db.execute("DELETE FROM active_todos WHERE id = ?", (todo_id,))
    db.commit()
    return jsonify({"moved": True}), 200

# von archiv → aktiv zurück verschieben
@app.post("/api/archive/<int:todo_id>/activate")
def move_to_active(todo_id):
    db = get_db()
    row = db.execute("SELECT id, text, done FROM archived_todos WHERE id = ?", (todo_id,)).fetchone()
    if not row:
        return jsonify({"error": "id nicht gefunden"}), 404

    db.execute("INSERT INTO active_todos(text, done) VALUES(?, ?)", (row["text"], row["done"]))
    db.execute("DELETE FROM archived_todos WHERE id = ?", (todo_id,))
    db.commit()
    return jsonify({"moved": True}), 200

# --- löschen eines aktiven todos ---
@app.delete("/api/active/<int:todo_id>")
def delete_active(todo_id):
    db = get_db()
    cur = db.execute("DELETE FROM active_todos WHERE id = ?", (todo_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "id nicht gefunden"}), 404
    return jsonify({"deleted": True}), 200

# --- löschen eines archivierten todos ---
@app.delete("/api/archive/<int:todo_id>")
def delete_archive(todo_id):
    db = get_db()
    cur = db.execute("DELETE FROM archived_todos WHERE id = ?", (todo_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "id nicht gefunden"}), 404
    return jsonify({"deleted": True}), 200


if __name__ == "__main__":
    with app.app_context():
        init_db()  # ich stelle sicher, dass die Tabelle existiert
    app.run(debug=True, host="0.0.0.0", port=8000)
