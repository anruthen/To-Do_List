// --- minimale Frontend-Logik für die Demo (nur aktive Liste) ---
const inputFeld   = document.getElementById("todoInput");
const addButton   = document.getElementById("addButton");
const todoList    = document.getElementById("todoList");
const countActive = document.getElementById("countActive");

// kleine Hilfsfunktion, damit ich Fehler sehe
async function api(url, options) {
  const res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// liste neu laden und in mein DOM schreiben
async function loadActive() {
  const data = await api("/api/active");
  todoList.innerHTML = "";
  for (const it of data.items) {
    const li = document.createElement("li");

    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = !!it.done;
    chk.addEventListener("change", async () => {
      // ich togg­le den status serverseitig und lade danach die liste neu
      await api(`/api/active/${it.id}/toggle_done`, { method: "POST" });
      await loadActive();
    });

    const span = document.createElement("span");
    span.className = "text";
    span.textContent = it.text;
    if (it.done) span.style.textDecoration = "line-through";

    li.append(chk, span);
    todoList.appendChild(li);
  }
  countActive.textContent = todoList.children.length;
}

// neue aufgabe anlegen
async function addTodo() {
  const text = (inputFeld.value || "").trim();
  if (!text) return; // ich verhindere leere einträge
  await api("/api/active", { method: "POST", body: JSON.stringify({ text }) });
  inputFeld.value = "";
  inputFeld.focus();
  await loadActive();
}

// events
addButton?.addEventListener("click", addTodo);
inputFeld?.addEventListener("keydown", (e) => { if (e.key === "Enter") addTodo(); });

// beim seitenstart sofort laden
loadActive().catch(err => console.error("loadActive fail:", err));
