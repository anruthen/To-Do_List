// elemente holen
const inputFeld    = document.getElementById("todoInput");
const addButton    = document.getElementById("addButton");
const todoList     = document.getElementById("todoList");
const archiveList  = document.getElementById("archiveList");
const countActive  = document.getElementById("countActive");
const countArchive = document.getElementById("countArchive");

// mein kleiner fetch-wrapper (ich will fehler zentral abfangen)
async function api(url, options) {
  const res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  // bei 204 gäbe es kein json – hier liefern meine endpunkte aber immer json
  return res.json();
}

// eine aktiv-<li>-zeile bauen (mit checkbox + "Archiv"-button)
function renderActiveItem(it) {
  const li = document.createElement("li");
  
  // .done-Klasse je nach Status setzen
  li.classList.toggle("done", !!it.done);

  const chk = document.createElement("input");
  chk.type = "checkbox";
  chk.checked = !!it.done;
  chk.addEventListener("change", async () => {
    await api(`/api/active/${it.id}`, { method: "PATCH" });
    await loadAll(); // nach änderung neu laden
  });

  const span = document.createElement("span");
  span.className = "text";
  span.textContent = it.text;
  if (it.done) span.style.textDecoration = "line-through";

  const btnArchive = document.createElement("button");
  btnArchive.type = "button";
  btnArchive.textContent = "Archiv";
  btnArchive.addEventListener("click", async () => {
    await api(`/api/active/${it.id}/archive`, { method: "POST" });
    await loadAll();
  });

  const btnDelete = document.createElement("button");
  btnDelete.type = "button";
  btnDelete.textContent = "Löschen";
  btnDelete.addEventListener("click", async () => {
  await api(`/api/active/${it.id}`, { method: "DELETE" });
  await loadAll();
  });

  li.append(chk, span, btnArchive, btnDelete);
  return li;

}

// eine archiv-<li>-zeile bauen (checkbox bleibt passiv + "Aktivieren"-button)
function renderArchiveItem(it) {
  const li = document.createElement("li");

  // .done-Klasse je nach Status setzen
  li.classList.toggle("done", !!it.done);

  const chk = document.createElement("input");
  chk.type = "checkbox";
  chk.checked = !!it.done;
  chk.disabled = true; // im archiv will ich nicht toggeln

  const span = document.createElement("span");
  span.className = "text";
  span.textContent = it.text;
  if (it.done) span.style.textDecoration = "line-through";

  const btnActivate = document.createElement("button");
  btnActivate.type = "button";
  btnActivate.textContent = "Aktivieren";
  btnActivate.addEventListener("click", async () => {
    await api(`/api/archive/${it.id}/activate`, { method: "POST" });
    await loadAll();
  });

  const btnDelete = document.createElement("button");
btnDelete.type = "button";
btnDelete.textContent = "Löschen";
btnDelete.addEventListener("click", async () => {
  await api(`/api/archive/${it.id}`, { method: "DELETE" });
  await loadAll();
});

li.append(chk, span, btnActivate, btnDelete);
return li;
}

// beide listen vom server laden und ins DOM schreiben
async function loadAll() {
  // aktiv
  const dataActive = await api("/api/active");
  todoList.innerHTML = "";
  for (const it of dataActive.items) {
    todoList.appendChild(renderActiveItem(it));
  }
  countActive.textContent = todoList.children.length;

  // archiv
  const dataArchive = await api("/api/archive");
  archiveList.innerHTML = "";
  for (const it of dataArchive.items) {
    archiveList.appendChild(renderArchiveItem(it));
  }
  countArchive.textContent = archiveList.children.length;
}

// neue aufgabe anlegen
async function addTodo() {
  const text = (inputFeld.value || "").trim();
  if (!text) return; // ich verhindere leere einträge
  await api("/api/active", { method: "POST", body: JSON.stringify({ text }) });
  inputFeld.value = "";
  inputFeld.focus();
  await loadAll();
}

// events
addButton?.addEventListener("click", addTodo);
inputFeld?.addEventListener("keydown", (e) => { if (e.key === "Enter") addTodo(); });

// initial laden
loadAll().catch(err => console.error("loadAll fail:", err));
