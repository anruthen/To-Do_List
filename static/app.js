// weiter wie bisher: elemente referenzieren usw.
const inputFeld   = document.getElementById("todoInput");
const addButton   = document.getElementById("addButton");
const todoList    = document.getElementById("todoList");
const archiveList = document.getElementById("archiveList");

const countActive  = document.getElementById("countActive");
const countArchive = document.getElementById("countArchive");

// jetzt zwei keys für getrennte speicherung
const STORAGE_ACTIVE_KEY = "todos_active_v1";
const STORAGE_ARCHIVE_KEY = "todos_archive_v1";
const STORAGE_ARCHIVE_OPEN_KEY = "archive_open_v1"; // bleibt gleich (zustand des details-tags)
const archiveDetails = document.querySelector("section.stack details");

// neue aufgabe hinzufügen
function addTodo() {
  const text = inputFeld.value.trim();
  if (!text) return;

  const li = createTodoItem(text);
  todoList.appendChild(li);

  inputFeld.value = "";
  inputFeld.focus();
  updateCounts();
  save(); // alles sichern (speichert jetzt getrennt)
}

addButton.addEventListener("click", addTodo);
inputFeld.addEventListener("keydown", (e) => {
  if (e.key === "Enter") addTodo();
});

// erzeugt ein neues li-element für eine aufgabe
function createTodoItem(text) {
  const li = document.createElement("li");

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

// zählt die elemente in beiden listen
function updateCounts() {
  countActive.textContent  = todoList.children.length;
  countArchive.textContent = archiveList.children.length;
}

// klick-ereignisse innerhalb der listen
function onListClick(e, list) {
  if (e.target.matches('input[type="checkbox"]')) {
    const li = e.target.closest("li");
    if (!li || !list.contains(li)) return;
    // checkbox ändert optisch den status, hat aber keine auswirkung auf speicherung außer "done"
    li.classList.toggle("done", e.target.checked);
    save();
    return;
  }

  const btn = e.target.closest("button");
  if (!btn) return;
  const li = btn.closest("li");
  if (!li || !list.contains(li)) return;

  if (btn.classList.contains("btn-archive")) {
    // wenn im aktiven bereich → ins archiv verschieben
    if (list === todoList) {
      archiveList.appendChild(li);
      btn.textContent = "Aktivieren";
    } else {
      // wenn im archiv → wieder aktiv machen
      todoList.appendChild(li);
      btn.textContent = "Archiv";
    }
  } else if (btn.classList.contains("btn-delete")) {
    li.remove();
  }

  updateCounts();
  save(); // nach jeder änderung speichern
}

todoList.addEventListener("click", (e) => onListClick(e, todoList));
archiveList.addEventListener("click", (e) => onListClick(e, archiveList));

// speichert, ob das archiv aufgeklappt ist
if (archiveDetails) {
  archiveDetails.addEventListener("toggle", () => {
    try {
      localStorage.setItem(STORAGE_ARCHIVE_OPEN_KEY, archiveDetails.open ? "1" : "0");
    } catch (_) {}
  });
}

// hier beginne ich jetzt mit der neuen logik für getrennte speicherung

// die daten aus einer liste (DOM) in ein array umwandeln
function serializeList(listEl) {
  const items = [];
  Array.from(listEl.children).forEach(li => {
    const textEl = li.querySelector('.text');
    const chkEl  = li.querySelector('input[type="checkbox"]');
    items.push({
      text: textEl ? textEl.textContent : "",
      done: li.classList.contains("done"),
      checked: chkEl ? chkEl.checked : false
    });
  });
  return items;
}

// speichert beide listen separat
function save() {
  try {
    const activeItems = serializeList(todoList);
    const archiveItems = serializeList(archiveList);
    localStorage.setItem(STORAGE_ACTIVE_KEY, JSON.stringify(activeItems));
    localStorage.setItem(STORAGE_ARCHIVE_KEY, JSON.stringify(archiveItems));

    if (archiveDetails) {
      localStorage.setItem(STORAGE_ARCHIVE_OPEN_KEY, archiveDetails.open ? "1" : "0");
    }
  } catch (err) {
    // hier ignoriere ich fehler bewusst, z. b. quota exceeded
  }
}

// lädt beide listen separat wieder ein
function load() {
  try {
    // archiv aufgeklappt-status laden
    const openRaw = localStorage.getItem(STORAGE_ARCHIVE_OPEN_KEY);
    if (archiveDetails && openRaw !== null) {
      archiveDetails.open = openRaw === "1";
    }

    // daten laden
    const rawActive  = localStorage.getItem(STORAGE_ACTIVE_KEY);
    const rawArchive = localStorage.getItem(STORAGE_ARCHIVE_KEY);
    const activeItems  = rawActive  ? JSON.parse(rawActive)  : [];
    const archiveItems = rawArchive ? JSON.parse(rawArchive) : [];

    // bestehende DOM-listen leeren
    todoList.innerHTML = "";
    archiveList.innerHTML = "";

    // aktive todos wieder einfügen
    activeItems.forEach(item => {
      const li = createTodoItem(item.text);
      const chk = li.querySelector('input[type="checkbox"]');
      if (item.done) li.classList.add("done");
      if (chk) chk.checked = !!item.done;
      todoList.appendChild(li);
    });

    // archivierte todos wieder einfügen
    archiveItems.forEach(item => {
      const li = createTodoItem(item.text);
      const chk = li.querySelector('input[type="checkbox"]');
      if (item.done) li.classList.add("done");
      if (chk) chk.checked = !!item.done;
      archiveList.appendChild(li);
      li.querySelector('.btn-archive').textContent = "Aktivieren";
    });

    updateCounts();
  } catch (err) {
    // wenn etwas kaputt ist → einfach mit leerem stand starten
  }
}

// beim laden der seite gleich laden und zählen
load();
updateCounts();