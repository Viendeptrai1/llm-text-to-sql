// ViSQL user mode: a chat per database, history kept in this browser.
// Each question runs the final execution feedback (PHTT) with column descriptions,
// the best configuration of the report; the developer page (/dev) exposes the rest.
const $ = (id) => document.getElementById(id);
const STORE = "visql.chats.v1";
const MODE = "full";
const PREVIEW_ROWS = 10;
const COMMANDS = [
  { name: "/sql", label: "Truy vấn dữ liệu", hint: "Buộc trả lời bằng cách truy vấn cơ sở dữ liệu" },
  { name: "/chat", label: "Chỉ trò chuyện", hint: "Trả lời từ cuộc trò chuyện, không truy vấn" },
  { name: "/evidence", label: "Thêm kiến thức ngoài", hint: "Gợi ý cho câu hỏi này, ví dụ: hướng đông là direction = 'east'" },
  { name: "/new", label: "Đoạn chat mới", hint: "Chọn cơ sở dữ liệu khác" },
];
const number = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 6 });

let settings = null;    // /api/config
let chats = load();     // [{id, db, title, created, messages}]
let current = null;     // id of the open chat
let busy = false;
let slashIndex = 0;
const schemas = new Map();

function load() {
  try { return JSON.parse(localStorage.getItem(STORE)) || []; } catch { return []; }
}
function save() {
  try { localStorage.setItem(STORE, JSON.stringify(chats)); } catch { /* storage full: keep in memory */ }
}
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
}
let version = null;  // of the page files when this tab loaded them
function checkVersion(response) {
  const current = response.headers.get("X-ViSQL-Version");
  if (!current) return;
  if (version === null) version = current;
  else if (current !== version) $("update-banner").hidden = false;
}
async function api(path, init) {
  const response = await fetch(path, init);
  checkVersion(response);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Yêu cầu chưa xử lý được.");
  return data;
}
const post = (path, body) => api(path, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});
const database = (id) => settings?.databases.find((db) => db.id === id);
const chat = () => chats.find((item) => item.id === current);

// Sidebar history ---------------------------------------------------------------------
function dayGroup(time) {
  const days = Math.floor((Date.now() - time) / 864e5);
  return days < 1 ? "Hôm nay" : days < 7 ? "7 ngày qua" : "Cũ hơn";
}
function renderHistory() {
  const nodes = [];
  let group = null;
  for (const item of [...chats].sort((a, b) => b.updated - a.updated)) {
    const name = dayGroup(item.updated);
    if (name !== group) nodes.push(el("p", (group = name), "history-group"));
    const row = el("div", null, "history-item" + (item.id === current ? " active" : ""));
    const open = el("button", null, "open");
    open.type = "button";
    open.append(el("span", item.title, "title"), el("span", database(item.db)?.label || item.db, "db"));
    open.addEventListener("click", () => openChat(item.id));
    const remove = el("button", "×", "icon-button delete");
    remove.type = "button";
    remove.setAttribute("aria-label", `Xóa đoạn chat ${item.title}`);
    remove.addEventListener("click", () => deleteChat(item.id));
    row.append(open, remove);
    nodes.push(row);
  }
  $("history").replaceChildren(...nodes);
}
function deleteChat(id) {
  chats = chats.filter((item) => item.id !== id);
  save();
  if (id === current) showPicker(); else renderHistory();
}

// Database picker (new chat) -----------------------------------------------------------
function showPicker() {
  current = null;
  closeSchema();
  $("picker").hidden = false;
  $("conversation").hidden = true;
  $("composer").hidden = true;
  $("schema-button").hidden = true;
  $("chat-title").textContent = "Đoạn chat mới";
  $("chat-database").textContent = "";
  $("database-search").value = "";
  renderDatabases();
  renderHistory();
  $("database-search").focus();
}
function renderDatabases() {
  const query = $("database-search").value.trim().toLowerCase();
  const nodes = [];
  let group = null;
  for (const db of settings?.databases || []) {
    const text = `${db.label} ${db.id} ${db.description}`.toLowerCase();
    if (query && !text.includes(query)) continue;
    if (db.group !== group) nodes.push(el("p", (group = db.group), "database-group"));
    const card = el("button", null, "database-card");
    card.type = "button";
    card.append(el("strong", db.label), el("span", db.description));
    card.addEventListener("click", () => newChat(db.id));
    nodes.push(card);
  }
  if (!nodes.length) nodes.push(el("p", "Không tìm thấy cơ sở dữ liệu phù hợp.", "muted"));
  $("database-list").replaceChildren(...nodes);
}
function newChat(db) {
  const item = { id: crypto.randomUUID(), db, title: "Đoạn chat mới", created: Date.now(), updated: Date.now(), messages: [] };
  chats.push(item);
  save();
  openChat(item.id);
}

// Conversation -------------------------------------------------------------------------
function openChat(id) {
  current = id;
  const item = chat();
  const db = database(item.db);
  $("picker").hidden = true;
  $("conversation").hidden = false;
  $("composer").hidden = false;
  $("schema-button").hidden = false;
  $("chat-title").textContent = item.title;
  $("chat-database").textContent = db ? `Cơ sở dữ liệu: ${db.label}` : `Không còn cơ sở dữ liệu ${item.db} trên máy này`;
  $("sidebar").classList.remove("open");
  renderMessages();
  renderHistory();
  $("question").focus();
}
function renderMessages() {
  const item = chat();
  $("messages").replaceChildren(...item.messages.map(renderMessage));
  const db = database(item.db);
  const showSuggestions = !item.messages.length && db?.samples.length;
  $("suggestions").replaceChildren(...(showSuggestions ? db.samples.map((sample) => {
    const button = el("button", sample.question);
    button.type = "button";
    button.addEventListener("click", () => {
      $("question").value = sample.question;
      setEvidence(sample.evidence);
      autosize();
      updateSend();
      $("question").focus();
    });
    return button;
  }) : []));
  scrollDown();
}
function scrollDown() {
  const box = $("conversation");
  box.scrollTop = box.scrollHeight;
}
function renderMessage(message) {
  if (message.role === "user") {
    const node = el("div", null, "message user");
    node.append(el("div", message.text, "bubble"));
    if (message.evidence) node.append(el("p", `Kiến thức ngoài: ${message.evidence}`, "note"));
    return node;
  }
  const node = el("div", null, "message bot");
  if (message.pending) {
    node.append(el("p", "Đang tìm câu trả lời", "thinking"));
    return node;
  }
  if (message.error) {
    node.append(el("p", message.error, "answer failed"));
    return node;
  }
  if (message.kind === "chat") {
    node.append(rich(message.text));
    if (message.ask) {
      const again = el("button", "Truy vấn dữ liệu cho câu này", "ghost-button more");
      again.type = "button";
      again.addEventListener("click", () => send(null, { text: message.ask, force: "sql" }));
      node.append(again);
    }
    node.append(el("p", message.model, "meta"));
    return node;
  }
  const result = message.result;
  if (result.standalone) node.append(el("p", `Đã hiểu là: ${result.standalone}`, "meta understood"));
  const single = result.rows.length === 1 && result.columns.length === 1;
  if (result.answer) {
    node.append(rich(result.answer));
    if (result.status === "ok" && !single) {
      const data = el("details", null, "data");
      data.append(el("summary", `Xem bảng kết quả (${number.format(result.rows.length)}${result.truncated ? "+" : ""} dòng)`), ...table(result));
      node.append(data);
    }
  } else {
    node.append(answer(result));
    if (result.status === "ok" && !single) node.append(...table(result));
  }
  for (const warning of result.warnings) node.append(el("p", warning, "warning"));
  const meta = [];
  if (result.repairs) meta.push(`Đã tự sửa truy vấn ${result.repairs} lần sau khi chạy thử`);
  meta.push(`${number.format(result.seconds)} giây`);
  meta.push(result.model);
  node.append(el("p", meta.join(" · "), "meta"));
  const details = el("details", null, "sql");
  details.append(el("summary", "Xem câu SQL"), el("pre", result.sql || "(không có)"));
  node.append(details);
  return node;
}
// Minimal Markdown for model replies (bold, inline code, bullet and numbered lists),
// built as DOM nodes so nothing the model writes is ever parsed as HTML.
function inline(text) {
  const nodes = [];
  for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (!part) continue;
    if (part.startsWith("**") && part.endsWith("**")) {
      const strong = el("strong");
      strong.append(...inline(part.slice(2, -2)));  // bold may wrap `code`
      nodes.push(strong);
    }
    else if (part.startsWith("`") && part.endsWith("`")) nodes.push(el("code", part.slice(1, -1)));
    else nodes.push(document.createTextNode(part));
  }
  return nodes;
}
function rich(text, className = "answer-text") {
  const box = el("div", null, `${className} rich`);
  let list = null;
  for (const line of text.split("\n")) {
    const item = line.match(/^\s*(?:[-*•]|\d+[.)])\s+(.*)$/);
    if (item) {
      if (!list) box.append((list = el("ul")));
      const li = el("li");
      li.append(...inline(item[1]));
      list.append(li);
      continue;
    }
    list = null;
    if (!line.trim()) continue;
    const heading = line.match(/^#{1,4}\s+(.*)$/);
    const p = el("p");
    p.append(...inline(heading ? `**${heading[1]}**` : line));
    box.append(p);
  }
  return box;
}
function cell(value) {
  if (value === null) return "NULL";
  return typeof value === "number" ? number.format(value) : String(value);
}
function answer(result) {
  if (result.status === "error" || result.status === "timeout") {
    return el("p", `Chưa viết được truy vấn chạy được cho câu hỏi này. SQLite báo: ${result.error || "quá thời gian"}`, "answer failed");
  }
  if (result.status === "empty") return el("p", "Không có dòng dữ liệu nào khớp câu hỏi.", "answer");
  if (result.status === "null") return el("p", "Kết quả chỉ có giá trị rỗng (NULL).", "answer");
  if (result.rows.length === 1 && result.columns.length === 1) {
    const node = el("p", null, "answer");
    // An expression as column name (COUNT(*), AVG(x)…) says nothing to the user.
    const name = /[()*]/.test(result.columns[0]) ? "Kết quả" : result.columns[0];
    node.append(`${name}: `, el("span", cell(result.rows[0][0]), "value"));
    return node;
  }
  const count = `${number.format(result.rows.length)}${result.truncated ? "+" : ""}`;
  return el("p", `Tìm thấy ${count} dòng.`, "answer");
}
function table(result) {
  const wrap = el("div", null, "result-table");
  const tbl = el("table");
  const head = el("tr");
  for (const name of result.columns) head.append(el("th", name));
  tbl.append(el("thead"), el("tbody"));
  tbl.tHead.append(head);
  const fill = (limit) => {
    tbl.tBodies[0].replaceChildren(...result.rows.slice(0, limit).map((row) => {
      const tr = el("tr");
      for (const value of row) tr.append(el("td", cell(value), typeof value === "number" ? "num" : ""));
      return tr;
    }));
  };
  fill(PREVIEW_ROWS);
  wrap.append(tbl);
  if (result.rows.length <= PREVIEW_ROWS) return [wrap];
  const more = el("button", `Xem tất cả ${result.rows.length} dòng`, "ghost-button more");
  more.type = "button";
  more.addEventListener("click", () => { fill(result.rows.length); more.remove(); });
  return [wrap, more];
}

// Sending a question -------------------------------------------------------------------
function summarize(data) {
  const final = data.final;
  return {
    sql: final.sql,
    status: final.status,
    error: final.error,
    columns: final.columns,
    rows: final.rows,
    truncated: final.truncated,
    warnings: data.warnings.map((w) => w.message),
    repairs: data.attempts.filter((a) => a.triggered).length,
    seconds: data.seconds,
    model: settings.model,
    answer: data.answer || null,
    standalone: null,
  };
}
// What the server needs to follow the conversation: short texts, the SQL and a few rows.
function historyFor(item) {
  const turns = [];
  for (const message of item.messages) {
    if (message.pending || message.error) continue;
    if (message.role === "user") {
      turns.push({ role: "user", text: message.text.slice(0, 2000) });
    } else if (message.kind === "chat") {
      turns.push({ role: "assistant", text: message.text.slice(0, 2000) });
    } else if (message.result) {
      const r = message.result;
      const rows = r.rows.slice(0, 5).map((row) => row.map(cell).join(" | "));
      const preview = r.status === "ok" ? [r.columns.join(" | "), ...rows].join("\n") : r.status;
      const text = r.answer || (r.status === "ok" ? `Tìm thấy ${r.rows.length} dòng.` : "Không có dữ liệu phù hợp.");
      turns.push({ role: "assistant", text: text.slice(0, 2000), sql: (r.sql || "").slice(0, 2000), preview: preview.slice(0, 1500) });
    }
  }
  return turns.slice(-12);
}
async function send(event, preset) {
  event?.preventDefault();
  const item = chat();
  let text = (preset?.text ?? $("question").value).trim();
  let force = preset?.force || null;
  if (busy || !item || !text) return;
  const lead = text.match(/^\/(sql|chat)(?:\s+([\s\S]*))?$/i);
  if (lead) {
    force = lead[1].toLowerCase();
    text = (lead[2] || "").trim();
    if (!text) { showError(`Hãy gõ câu hỏi sau /${force}.`); return; }
  } else if (text.startsWith("/")) { runCommand(text); return; }
  let evidence = preset ? "" : ($("evidence-chip").hidden ? "" : $("evidence-input").value.trim());
  // "câu hỏi /evidence gợi ý" typed in one go: split the hint off the question.
  const inline = text.match(/^(.*?)\s+\/evidence(?:\s+([\s\S]*))?$/);
  if (inline) {
    text = inline[1].trim();
    evidence = [evidence, (inline[2] || "").trim()].filter(Boolean).join("; ");
  }
  const history = historyFor(item);
  if (item.title === "Đoạn chat mới") item.title = text.length > 60 ? `${text.slice(0, 57)}…` : text;
  item.messages.push({ role: "user", text, evidence });
  const reply = { role: "bot", pending: true };
  item.messages.push(reply);
  item.updated = Date.now();
  if (!preset) {
    $("question").value = "";
    setEvidence("");
    autosize();
  }
  setBusy(true);
  $("chat-title").textContent = item.title;
  renderMessages();
  renderHistory();
  try {
    const data = await post("/api/chat", { database: item.db, message: text, evidence, history, force });
    if (data.intent === "chat") {
      Object.assign(reply, { kind: "chat", text: data.reply, ask: force === "chat" ? null : text, model: settings.model });
    } else {
      reply.result = summarize(data);
      if (data.standalone && data.standalone.trim() !== text) reply.result.standalone = data.standalone;
    }
  } catch (error) {
    reply.error = error.message;
  }
  delete reply.pending;
  save();
  setBusy(false);
  if (current === item.id) renderMessages();
}
function setBusy(value) {
  busy = value;
  updateSend();
  $("model-button").disabled = value;
}
function updateSend() {
  $("send").disabled = busy || !$("question").value.trim();
}
function autosize() {
  const box = $("question");
  box.style.height = "auto";
  box.style.height = `${Math.min(box.scrollHeight, 180)}px`;
}

// Evidence chip and slash commands -----------------------------------------------------
function setEvidence(text, focus = false) {
  $("evidence-chip").hidden = !text && !focus;
  $("evidence-input").value = text || "";
  if (focus) $("evidence-input").focus();
}
function runCommand(text) {
  const [name, ...rest] = text.split(/\s+/);
  const arg = text.slice(name.length).trim();
  hideSlash();
  $("question").value = "";
  autosize();
  updateSend();
  if (name === "/evidence") setEvidence(arg, !arg);
  else if (name === "/new") showPicker();
  else showError(`Không có lệnh ${name}. Gõ / để xem các lệnh.`);
  void rest;
}
// The "/word" being typed right before the caret, at the start or after a space.
function slashToken() {
  const box = $("question");
  const before = box.value.slice(0, box.selectionStart);
  const match = before.match(/(^|\s)(\/[^\s/]*)$/);
  return match ? { text: match[2], start: before.length - match[2].length } : null;
}
function matchingCommands() {
  const token = slashToken();
  if (!token) return [];
  return COMMANDS.filter((command) => command.name.startsWith(token.text.toLowerCase()));
}
function renderSlash() {
  const found = matchingCommands();
  if (!found.length) { hideSlash(); return; }
  slashIndex = Math.min(slashIndex, found.length - 1);
  $("slash-menu").replaceChildren(...found.map((command, index) => {
    const button = el("button", null, index === slashIndex ? "selected" : "");
    button.type = "button";
    button.setAttribute("role", "option");
    button.setAttribute("aria-selected", String(index === slashIndex));
    const title = el("span");
    title.append(el("strong", command.name), ` · ${command.label}`);
    button.append(title, el("small", command.hint));
    button.addEventListener("click", () => chooseCommand(command));
    return button;
  }));
  $("slash-menu").hidden = false;
}
function hideSlash() { $("slash-menu").hidden = true; slashIndex = 0; }
function chooseCommand(command) {
  // Drop the "/word" from the question and keep whatever was typed around it.
  const box = $("question");
  const token = slashToken();
  if (token) {
    box.value = (box.value.slice(0, token.start) + box.value.slice(box.selectionStart)).replace(/\s+$/, "");
  }
  hideSlash();
  autosize();
  updateSend();
  if (command.name === "/evidence") setEvidence($("evidence-input").value, true);
  else if (command.name === "/new") showPicker();
  else {
    box.value = `${command.name} ${box.value.trim()}`.trimEnd() + " ";
    box.focus();
    box.setSelectionRange(box.value.length, box.value.length);
    autosize();
    updateSend();
  }
}

// Menus: + and model picker ------------------------------------------------------------
function toggleMenu(button, menu, open) {
  const show = open ?? menu.hidden;
  for (const [b, m] of [[$("plus-button"), $("plus-menu")], [$("model-button"), $("model-menu")]]) {
    m.hidden = true;
    b.setAttribute("aria-expanded", "false");
  }
  menu.hidden = !show;
  button.setAttribute("aria-expanded", String(show));
}
$("plus-button").addEventListener("click", () => toggleMenu($("plus-button"), $("plus-menu")));
$("plus-menu").addEventListener("click", (event) => {
  const action = event.target.closest("[data-action]")?.dataset.action;
  if (!action) return;
  toggleMenu($("plus-button"), $("plus-menu"), false);
  if (action === "connect") openApiDialog();
  if (action === "evidence") setEvidence($("evidence-input").value, true);
  if (action === "schema") openSchema();
});
$("model-button").addEventListener("click", async () => {
  if (!$("model-menu").hidden) { toggleMenu($("model-button"), $("model-menu"), false); return; }
  try {
    renderModelMenu(await api("/api/models"));
    toggleMenu($("model-button"), $("model-menu"), true);
  } catch (error) {
    showError(error.message);
  }
});
function renderModelMenu(models) {
  const nodes = [el("p", "Chạy trên máy", "menu-heading")];
  for (const local of models.local) {
    const button = el("button");
    button.type = "button";
    button.disabled = !local.available;
    const title = el("span", local.label);
    if (models.active === local.id) title.append(" ", el("span", "✓", "check"));
    button.append(title, el("small", local.available ? local.repo : "Chưa tải về máy"));
    button.addEventListener("click", () => switchModel({ source: local.id }));
    nodes.push(button);
  }
  nodes.push(el("p", "Qua API", "menu-heading"));
  if (models.api.url) {
    const button = el("button");
    button.type = "button";
    const title = el("span", models.api.label || models.api.name);
    if (models.active === "api") title.append(" ", el("span", "✓", "check"));
    button.append(title, el("small", models.api.url));
    button.addEventListener("click", () => switchModel({ source: "api", ...models.api, key: "" }));
    nodes.push(button);
  }
  const connect = el("button");
  connect.type = "button";
  connect.append(el("span", "Kết nối endpoint mới…"), el("small", "Nhập URL, tên mô hình và API key"));
  connect.addEventListener("click", () => { toggleMenu($("model-button"), $("model-menu"), false); openApiDialog(); });
  nodes.push(connect);
  $("model-menu").replaceChildren(...nodes);
}
async function switchModel(body) {
  toggleMenu($("model-button"), $("model-menu"), false);
  $("model-label").textContent = "Đang đổi mô hình…";
  setBusy(true);
  try {
    const models = await post("/api/model", body);
    settings.model = models.label;
  } catch (error) {
    showError(error.message);
  }
  $("model-label").textContent = settings.model;
  setBusy(false);
}

// API dialog ---------------------------------------------------------------------------
async function openApiDialog() {
  $("api-error").hidden = true;
  try {
    const models = await api("/api/models");
    $("api-url").value = models.api.url;
    $("api-name").value = models.api.name;
    $("api-label").value = models.api.label;
    $("api-key").value = "";
    $("api-key").placeholder = models.api.has_key ? "Đã lưu, để trống để giữ" : "Để trống nếu endpoint không cần";
  } catch { /* the form still works with empty fields */ }
  $("api-dialog").showModal();
}
$("api-cancel").addEventListener("click", () => $("api-dialog").close());
$("api-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("api-apply").disabled = true;
  $("api-apply").textContent = "Đang kết nối…";
  $("api-error").hidden = true;
  try {
    const models = await post("/api/model", {
      source: "api", url: $("api-url").value, name: $("api-name").value,
      key: $("api-key").value, label: $("api-label").value,
    });
    settings.model = models.label;
    $("model-label").textContent = settings.model;
    $("api-dialog").close();
  } catch (error) {
    $("api-error").textContent = error.message;
    $("api-error").hidden = false;
  }
  $("api-apply").disabled = false;
  $("api-apply").textContent = "Kết nối";
});

// Schema diagram: tables as boxes, foreign keys as curves; pan, zoom and drag tables.
const SVG = "http://www.w3.org/2000/svg";
const BOX = { width: 240, head: 32, row: 22, gapX: 110, gapY: 56 };
const layouts = new Map();   // db -> {table: {x, y}} kept while the page is open
const view = { x: 40, y: 40, scale: 1 };
let diagram = null;          // {db, tables, boxes, root, edges}

function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}
function boxHeight(table) { return BOX.head + BOX.row * table.columns.length + 6; }
function placeTables(tables) {
  // Most-connected tables first, packed into the shortest of a few columns.
  const degree = new Map(tables.map((t) => [t.name, 0]));
  for (const t of tables) for (const fk of t.foreign_keys) {
    degree.set(t.name, degree.get(t.name) + 1);
    if (degree.has(fk.table)) degree.set(fk.table, degree.get(fk.table) + 1);
  }
  const order = [...tables].sort((a, b) => degree.get(b.name) - degree.get(a.name) || a.name.localeCompare(b.name));
  const columns = Math.max(1, Math.min(5, Math.ceil(Math.sqrt(tables.length))));
  const heights = Array(columns).fill(0);
  const spot = {};
  for (const t of order) {
    const col = heights.indexOf(Math.min(...heights));
    spot[t.name] = { x: col * (BOX.width + BOX.gapX), y: heights[col] };
    heights[col] += boxHeight(t) + BOX.gapY;
  }
  return spot;
}
function clip(text, max) { return text.length > max ? `${text.slice(0, max - 1)}…` : text; }
function drawTable(t, pos) {
  const g = svg("g", { class: "er-table", transform: `translate(${pos.x},${pos.y})` });
  const h = boxHeight(t);
  g.append(svg("rect", { class: "box", width: BOX.width, height: h, rx: 9 }));
  g.append(svg("path", { class: "head", d: `M0 ${BOX.head} V9 Q0 0 9 0 H${BOX.width - 9} Q${BOX.width} 0 ${BOX.width} 9 V${BOX.head} Z` }));
  g.append(svg("text", { class: "title", x: 12, y: 21 }, clip(t.name, 28)));
  const fks = new Set(t.foreign_keys.map((fk) => fk.column));
  t.columns.forEach((c, i) => {
    const y = BOX.head + i * BOX.row;
    if (i % 2) g.append(svg("rect", { class: "stripe", x: 1, y, width: BOX.width - 2, height: BOX.row }));
    const tag = c.pk ? "PK" : fks.has(c.name) ? "FK" : "";
    if (tag) g.append(svg("text", { class: `tag ${tag.toLowerCase()}`, x: 10, y: y + 15 }, tag));
    g.append(svg("text", { class: "col", x: 32, y: y + 15 }, clip(c.name, 20)));
    g.append(svg("text", { class: "type", x: BOX.width - 10, y: y + 15, "text-anchor": "end" }, clip((c.type || "").toLowerCase(), 10)));
  });
  const title = svg("title", {}, `${t.name}: ${t.columns.length} cột`);
  g.prepend(title);
  return g;
}
function anchor(name, column) {
  const t = diagram.tables.find((item) => item.name === name);
  const pos = diagram.layout[name];
  if (!t || !pos) return null;
  const i = t.columns.findIndex((c) => c.name === column);
  return { x: pos.x, y: pos.y + (i < 0 ? BOX.head / 2 : BOX.head + i * BOX.row + BOX.row / 2) };
}
function edgePath(a, b) {
  const right = a.x + BOX.width;
  if (Math.abs(a.x - b.x) < BOX.width / 2) {  // same column: loop out on the right
    const bend = right + 50;
    return `M${right} ${a.y} C${bend} ${a.y} ${bend} ${b.y} ${b.x + BOX.width} ${b.y}`;
  }
  const forward = a.x < b.x;
  const start = forward ? right : a.x;
  const end = forward ? b.x : b.x + BOX.width;
  const pull = Math.max(50, Math.abs(end - start) / 2) * (forward ? 1 : -1);
  return `M${start} ${a.y} C${start + pull} ${a.y} ${end - pull} ${b.y} ${end} ${b.y}`;
}
function drawEdges() {
  diagram.edges.replaceChildren();
  for (const t of diagram.tables) for (const fk of t.foreign_keys) {
    const a = anchor(t.name, fk.column);
    const b = anchor(fk.table, fk.target_column);
    if (!a || !b) continue;
    const path = svg("path", { class: "er-edge", d: edgePath(a, b), "data-from": t.name, "data-to": fk.table });
    path.append(svg("title", {}, `${t.name}.${fk.column} → ${fk.table}.${fk.target_column || "khóa chính"}`));
    diagram.edges.append(path);
  }
}
function applyView() {
  diagram?.root.setAttribute("transform", `translate(${view.x},${view.y}) scale(${view.scale})`);
}
function fitView() {
  if (!diagram) return;
  const canvas = $("er-canvas").getBoundingClientRect();
  let maxX = 0, maxY = 0;
  for (const t of diagram.tables) {
    const pos = diagram.layout[t.name];
    maxX = Math.max(maxX, pos.x + BOX.width + 60);
    maxY = Math.max(maxY, pos.y + boxHeight(t));
  }
  view.scale = Math.min(1.15, (canvas.width - 48) / maxX, (canvas.height - 48) / maxY);
  view.x = (canvas.width - maxX * view.scale) / 2;
  view.y = Math.max(24, (canvas.height - maxY * view.scale) / 2);
  applyView();
}
function zoomAt(factor, cx, cy) {
  const next = Math.min(2.5, Math.max(0.2, view.scale * factor));
  view.x = cx - (cx - view.x) * (next / view.scale);
  view.y = cy - (cy - view.y) * (next / view.scale);
  view.scale = next;
  applyView();
}
function renderDiagram(db, data) {
  if (!layouts.has(db)) layouts.set(db, placeTables(data.tables));
  const canvas = $("er-canvas");
  const root = svg("g");
  const edges = svg("g");
  const boxes = svg("g");
  root.append(edges, boxes);
  canvas.replaceChildren(root);
  diagram = { db, tables: data.tables, layout: layouts.get(db), root, edges };
  for (const t of data.tables) {
    const g = drawTable(t, diagram.layout[t.name]);
    g.dataset.table = t.name;
    boxes.append(g);
  }
  drawEdges();
  fitView();
}
async function openSchema() {
  const item = chat();
  if (!item) return;
  const db = database(item.db);
  $("er-title").textContent = `Lược đồ · ${db?.label || item.db}`;
  $("er-subtitle").textContent = "Đang đọc lược đồ…";
  $("er-overlay").hidden = false;
  $("schema-button").setAttribute("aria-expanded", "true");
  try {
    if (!schemas.has(item.db)) schemas.set(item.db, await api(`/api/schema/${encodeURIComponent(item.db)}`));
  } catch (error) {
    $("er-subtitle").textContent = error.message;
    return;
  }
  const data = schemas.get(item.db);
  const links = data.tables.reduce((n, t) => n + t.foreign_keys.length, 0);
  $("er-subtitle").textContent = `${data.tables.length} bảng · ${links} khóa ngoại · ${data.description}`;
  renderDiagram(item.db, data);
}
function closeSchema() {
  $("er-overlay").hidden = true;
  $("schema-button").setAttribute("aria-expanded", "false");
}
(function wireDiagram() {
  const canvas = $("er-canvas");
  let drag = null;  // {kind: "pan"|"table", ...}
  canvas.addEventListener("pointerdown", (event) => {
    const box = event.target.closest(".er-table");
    if (box && diagram) {
      const pos = diagram.layout[box.dataset.table];
      drag = { kind: "table", box, pos, x: event.clientX, y: event.clientY, px: pos.x, py: pos.y };
    } else {
      drag = { kind: "pan", x: event.clientX, y: event.clientY, vx: view.x, vy: view.y };
      canvas.classList.add("panning");
    }
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!drag) {
      const name = event.target.closest(".er-table")?.dataset.table;
      for (const path of diagram?.edges.children || []) {
        path.classList.toggle("hot", Boolean(name) && (path.dataset.from === name || path.dataset.to === name));
      }
      return;
    }
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (drag.kind === "pan") {
      view.x = drag.vx + dx;
      view.y = drag.vy + dy;
      applyView();
    } else {
      drag.pos.x = drag.px + dx / view.scale;
      drag.pos.y = drag.py + dy / view.scale;
      drag.box.setAttribute("transform", `translate(${drag.pos.x},${drag.pos.y})`);
      drawEdges();
    }
  });
  const stop = () => { drag = null; canvas.classList.remove("panning"); };
  canvas.addEventListener("pointerup", stop);
  canvas.addEventListener("pointercancel", stop);
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault();
    const rect = canvas.getBoundingClientRect();
    zoomAt(event.deltaY < 0 ? 1.12 : 1 / 1.12, event.clientX - rect.left, event.clientY - rect.top);
  }, { passive: false });
  const center = () => { const r = canvas.getBoundingClientRect(); return [r.width / 2, r.height / 2]; };
  $("er-zoom-in").addEventListener("click", () => zoomAt(1.25, ...center()));
  $("er-zoom-out").addEventListener("click", () => zoomAt(1 / 1.25, ...center()));
  $("er-fit").addEventListener("click", fitView);
  $("er-close").addEventListener("click", closeSchema);
  $("schema-button").addEventListener("click", openSchema);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !$("er-overlay").hidden) closeSchema();
  });
})();

// Wiring -------------------------------------------------------------------------------
function showError(message) {
  $("composer-error").textContent = message;
  $("composer-error").hidden = !message;
  if (message) setTimeout(() => { $("composer-error").hidden = true; }, 6000);
}
$("composer").addEventListener("submit", send);
$("question").addEventListener("input", () => { autosize(); updateSend(); renderSlash(); });
$("question").addEventListener("keydown", (event) => {
  const found = $("slash-menu").hidden ? [] : matchingCommands();
  if (found.length && ["ArrowDown", "ArrowUp"].includes(event.key)) {
    slashIndex = (slashIndex + (event.key === "ArrowDown" ? 1 : found.length - 1)) % found.length;
    renderSlash();
    event.preventDefault();
  } else if (found.length && (event.key === "Enter" || event.key === "Tab")) {
    chooseCommand(found[slashIndex]);
    event.preventDefault();
  } else if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    send();
    event.preventDefault();
  } else if (event.key === "Escape") {
    hideSlash();
  }
});
$("evidence-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") { event.preventDefault(); $("question").focus(); }
});
$("evidence-remove").addEventListener("click", () => { setEvidence(""); $("question").focus(); });
$("new-chat").addEventListener("click", showPicker);
$("reload").addEventListener("click", () => location.reload());
$("database-search").addEventListener("input", renderDatabases);
$("open-sidebar").addEventListener("click", () => $("sidebar").classList.add("open"));
$("close-sidebar").addEventListener("click", () => $("sidebar").classList.remove("open"));
document.addEventListener("click", (event) => {
  if (!event.target.closest(".composer")) {
    toggleMenu($("plus-button"), $("plus-menu"), false);
    hideSlash();
  }
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") toggleMenu($("plus-button"), $("plus-menu"), false);
});

(async function start() {
  try {
    settings = await api("/api/config");
    $("model-label").textContent = settings.model;
  } catch (error) {
    $("model-label").textContent = "Chưa kết nối";
    showError(error.message);
    return;
  }
  // Replies cut off by a reload never finished: mark them instead of spinning forever.
  for (const item of chats) {
    for (const message of item.messages) {
      if (message.pending) { delete message.pending; message.error = "Câu trả lời bị gián đoạn khi tải lại trang."; }
    }
  }
  save();
  const last = [...chats].sort((a, b) => b.updated - a.updated)[0];
  if (last) openChat(last.id); else showPicker();
})();
