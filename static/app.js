// Aus dem ursprünglichen <script>-Block übernommen – mit ALLEN Kommentaren

const inputFeld   = document.getElementById("todoInput");
const addButton   = document.getElementById("addButton");
const todoList    = document.getElementById("todoList");
const archiveList = document.getElementById("archiveList");

const countActive  = document.getElementById("countActive");
const countArchive = document.getElementById("countArchive");

// NEU (Speicherung): Keys für localStorage
const STORAGE_KEY = "todos_v1";                             // Versionieren hilft bei späteren Änderungen
const STORAGE_ARCHIVE_OPEN_KEY = "archive_open_v1";         // Zustand des <details> merken
const archiveDetails = document.querySelector("section.stack details"); // referenziert das <details> vom Archiv

function addTodo() {
  const text = inputFeld.value.trim();
  if (!text) return;

  const li = createTodoItem(text);
  todoList.appendChild(li);

  inputFeld.value = "";
  inputFeld.focus();
  updateCounts();
  save();                                                   // NEU: nach Änderungen speichern
}

addButton.addEventListener("click", addTodo);
inputFeld.addEventListener("keydown", (e) => {
  if (e.key === "Enter") addTodo();
});

function createTodoItem(text) {
  const li   = document.createElement("li");

  const chk  = document.createElement("input");
  chk.type = "checkbox";
  chk.className = "chk-done";

  const span = document.createElement("span");
  span.className = "text";
  span.textContent = text;

  const btnArchive = document.createElement("button");
  btnArchive.type = "button";
  btnArchive.className = "btn-archive";
  btnArchive.textContent = "Archiv";

  const btnDelete = document.createElement("button");
  btnDelete.type = "button";
  btnDelete.className = "btn-delete";
  btnDelete.textContent = "Löschen";

  li.append(chk, span, btnArchive, btnDelete);
  return li;
}

function updateCounts() {
  countActive.textContent  = todoList.children.length;
  countArchive.textContent = archiveList.children.length;
}

function onListClick(e, list) {
  if (e.target.matches('input[type="checkbox"]')) {
    const li = e.target.closest("li");
    if (!li || !list.contains(li)) return;
    // Checkbox soll nur im aktiven Bereich funktionieren
    if (list === todoList) {
      li.classList.toggle("done", e.target.checked);
      save();                                             // NEU: Statuswechsel speichern
    } else {
      // Falls im Archiv angeklickt → Checkbox wieder zurücksetzen auf ursprünglichen Zustand
      e.target.checked = li.classList.contains("done");
    }
    return;
  }

  const btn = e.target.closest("button");
  if (!btn) return;
  const li = btn.closest("li");
  if (!li || !list.contains(li)) return;

  if (btn.classList.contains("btn-archive")) {
    if (list === todoList) {
      archiveList.appendChild(li);
      btn.textContent = "Aktivieren";
    } else {
      todoList.appendChild(li);
      btn.textContent = "Archiv";
    }
  } else if (btn.classList.contains("btn-delete")) {
    li.remove();
  }

  updateCounts();
  save();                                                   // NEU: Verschieben/Löschen speichern
}

todoList.addEventListener("click", (e) => onListClick(e, todoList));
archiveList.addEventListener("click", (e) => onListClick(e, archiveList));

// NEU (Speicherung): Archiv auf/zu speichern, wenn Nutzer toggelt
if (archiveDetails) {
  archiveDetails.addEventListener("toggle", () => {
    try { localStorage.setItem(STORAGE_ARCHIVE_OPEN_KEY, archiveDetails.open ? "1" : "0"); } catch (_) {}
  });
}

// --- localStorage Helfer ---

// NEU: aktuelles DOM → JS-Array serialisieren
function serialize() {
  const items = [];
  // Hilfsfunktion: alle <li> einer Liste durchgehen
  function pushFromList(listEl, listName) {
    Array.from(listEl.children).forEach(li => {
      const textEl = li.querySelector('.text');
      const chkEl  = li.querySelector('input[type="checkbox"]');
      items.push({
        text: textEl ? textEl.textContent : "",
        done: li.classList.contains("done"),                    // Quelle der Wahrheit: Klasse
        checked: chkEl ? chkEl.checked : false,                 // redundant, aber praktisch beim Wiederaufbau
        list: listName                                          // "active" oder "archive"
      });
    });
  }
  pushFromList(todoList, "active");
  pushFromList(archiveList, "archive");
  return items;
}

// NEU: speichern
function save() {
  try {
    const data = { version: 1, items: serialize() };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    if (archiveDetails) {
      localStorage.setItem(STORAGE_ARCHIVE_OPEN_KEY, archiveDetails.open ? "1" : "0");
    }
  } catch (err) {
    // optional: Fehlermeldung/Logging
    // console.warn('Speichern fehlgeschlagen', err);
  }
}

// NEU: laden (bestehende DOM-Listen zuerst leeren, dann aus Daten neu aufbauen)
function load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const openRaw = localStorage.getItem(STORAGE_ARCHIVE_OPEN_KEY);

    if (archiveDetails && openRaw !== null) {
      archiveDetails.open = openRaw === "1";                   // gemerkten Zustand übernehmen
    }

    if (!raw) return;                                          // nichts gespeichert → nichts tun
    const data = JSON.parse(raw);
    const items = Array.isArray(data?.items) ? data.items : [];

    // vorhandene Einträge im DOM leeren
    todoList.innerHTML = "";
    archiveList.innerHTML = "";

    // Items wiederherstellen
    items.forEach(item => {
      const li = createTodoItem(item.text);
      const chk = li.querySelector('input[type="checkbox"]');

      // Status herstellen
      if (item.done) {
        li.classList.add("done");
      }
      if (chk) {
        // Checkbox zeigt den aktuellen done-Status an
        chk.checked = !!item.done;
      }

      // In richtige Liste einfügen + Button-Text anpassen
      if (item.list === "archive") {
        archiveList.appendChild(li);
        li.querySelector('.btn-archive').textContent = "Aktivieren";
      } else {
        todoList.appendChild(li);
        li.querySelector('.btn-archive').textContent = "Archiv";
      }
    });
  } catch (err) {
    // Falls JSON korrupt ist, einfach leer starten
    // console.warn('Laden fehlgeschlagen, starte leer', err);
  }
}

// Initial laden → Zähler aktualisieren
load();
updateCounts();
