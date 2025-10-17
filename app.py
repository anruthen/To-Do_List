# app.py
from flask import Flask, render_template, request, jsonify
# import der Flask Bibliothek von der Klasse Flask und der Funktion render_template (unterscheidbar wegen groß und kleinschreibung)
# Flask Hauptanwendung zum erstellen einer Webanwendung, render_template Funktion zum Anzeigen von HTML-Templates: 
# Nimmt eine Template-Datei (z.B. "index.html"), Ersetzt Platzhalter mit echten Werten, Gibt fertiges HTML zurück, das der Browser anzeigen kann

app = Flask(__name__) #erstellt neue 
# __name__ = enthält den Namen der aktuellen Datei ("app")
# Flask(__name__) = erstellt eine Webanwendung und gibt Flask den Dateinamen
# app = = speichert die Webanwendung (nicht den Dateinamen!) in der Variable app

# --- Startseite / Template ---
@app.route("/")
def home():
    return render_template("index.html")

# --- Testroute ---
@app.get("/ping")
def ping():
    return {"ok": True, "msg": "pong"}, 200

# --- In-Memory-Daten (nur für Demo) ---
todos = []      # aktive Aufgaben
next_id = 1     # eindeutige IDs hochzählen

# --- API: aktive Todos ---
# Wenn ein Request auf /api/active kommt, rufe diese Python-Funktion auf.
# Liste lesen (GET)
@app.get("/api/active")
def list_active():
    return jsonify({"items": todos}), 200

# Eintrag anlegen (POST)
# POST nimmt JSON an, validiert, speichert, antwortet mit 201.
@app.post("/api/active")
def create_active():
    global next_id
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text ist leer"}), 400
    item = {"id": next_id, "text": text, "done": False}
    next_id += 1
    todos.append(item)
    return jsonify(item), 201

@app.post("/api/active/<int:todo_id>/toggle_done")
def toggle_done(todo_id):
    for it in todos:
        if it["id"] == todo_id:
            it["done"] = not it["done"]
            return jsonify(it), 200
    return jsonify({"error": "id nicht gefunden"}), 404

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8000)