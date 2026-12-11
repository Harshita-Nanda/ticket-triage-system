// main.js — single ticket form, CSV upload, and the results table.

const singleForm = document.getElementById("single-form");
const csvForm = document.getElementById("csv-form");
const categoryFilter = document.getElementById("filter-category");
const priorityFilter = document.getElementById("filter-priority");

// ---------- Small helpers ----------

// Prevents ticket text from being treated as HTML (safety against XSS).
function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function showMessage(text, type) {
  const box = document.getElementById("message");
  box.textContent = text;
  box.className = "message " + type;
  box.hidden = false;
}

function setLoading(button, isLoading, loadingText, normalText) {
  button.disabled = isLoading;
  button.textContent = isLoading ? loadingText : normalText;
}

// ---------- Filters ----------

async function loadFilterOptions() {
  const response = await fetch("/api/options");
  const options = await response.json();

  options.categories.forEach((c) => categoryFilter.add(new Option(c, c)));
  options.priorities.forEach((p) => priorityFilter.add(new Option(p, p)));
}

categoryFilter.addEventListener("change", loadTickets);
priorityFilter.addEventListener("change", loadTickets);

// ---------- Results table ----------

async function loadTickets() {
  const params = new URLSearchParams({
    category: categoryFilter.value,
    priority: priorityFilter.value,
  });
  const response = await fetch("/api/tickets?" + params);
  const tickets = await response.json();

  const body = document.getElementById("tickets-body");
  body.innerHTML = tickets.map(ticketRow).join("");

  document.getElementById("ticket-count").textContent = "(" + tickets.length + ")";
  document.getElementById("empty-state").hidden = tickets.length > 0;
}

function ticketRow(t) {
  const p = t.priority.toLowerCase();
  return `
    <tr class="${p}">
      <td><span class="priority ${p}">${escapeHtml(t.priority)}</span></td>
      <td class="ticket-text">${escapeHtml(t.ticket_text)}</td>
      <td>${escapeHtml(t.category)}</td>
      <td>${escapeHtml(t.sentiment)}</td>
      <td>${escapeHtml(t.assigned_team)}</td>
      <td>
        <details>
          <summary>Show reply</summary>
          <p>${escapeHtml(t.suggested_reply)}</p>
        </details>
      </td>
    </tr>`;
}

// ---------- Latest result card ----------

function showLatest(t) {
  const card = document.getElementById("latest");
  card.className = "panel latest " + t.priority.toLowerCase();
  card.innerHTML = `
    <h2>Latest result</h2>
    <dl class="latest-facts">
      <div><dt>Priority</dt><dd>${escapeHtml(t.priority)}</dd></div>
      <div><dt>Category</dt><dd>${escapeHtml(t.category)}</dd></div>
      <div><dt>Sentiment</dt><dd>${escapeHtml(t.sentiment)}</dd></div>
      <div><dt>Assigned team</dt><dd>${escapeHtml(t.assigned_team)}</dd></div>
    </dl>
    <label>Suggested reply</label>
    <div class="reply-box">${escapeHtml(t.suggested_reply)}</div>`;
  card.hidden = false;
}

// ---------- 1. Single ticket ----------

singleForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const textArea = document.getElementById("ticket-text");
  const button = document.getElementById("single-btn");
  const text = textArea.value.trim();

  if (!text) {
    showMessage("Type or paste a customer message first.", "error");
    return;
  }

  setLoading(button, true, "Classifying…", "Classify ticket");
  try {
    const response = await fetch("/api/classify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text }),
    });
    const data = await response.json();

    if (!response.ok) {
      showMessage(data.error, "error");
      return;
    }
    showMessage("Ticket classified and saved.", "success");
    showLatest(data);
    textArea.value = "";
    loadTickets();
  } catch (error) {
    showMessage("Could not reach the server. Is app.py running?", "error");
  } finally {
    setLoading(button, false, "", "Classify ticket");
  }
});

// ---------- 2. CSV upload ----------

csvForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const fileInput = document.getElementById("csv-file");
  const button = document.getElementById("csv-btn");

  if (fileInput.files.length === 0) {
    showMessage("Choose a CSV file first.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);

  setLoading(button, true, "Classifying… this can take a minute", "Classify all tickets");
  try {
    const response = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await response.json();

    if (!response.ok) {
      showMessage(data.error, "error");
      return;
    }

    let text = `Classified ${data.processed} tickets.`;
    if (data.failed > 0) {
      const rows = data.errors.map((e) => e.row).join(", ");
      text += ` ${data.failed} failed (rows ${rows}).`;
    }
    showMessage(text, data.failed > 0 ? "error" : "success");
    document.getElementById("latest").hidden = true;
    fileInput.value = "";
    loadTickets();
  } catch (error) {
    showMessage("Could not reach the server. Is app.py running?", "error");
  } finally {
    setLoading(button, false, "", "Classify all tickets");
  }
});

// ---------- Start ----------
loadFilterOptions();
loadTickets();
