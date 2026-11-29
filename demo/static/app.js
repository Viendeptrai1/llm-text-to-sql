const get = (id) => document.getElementById(id);
const form = get("query-form");
const database = get("database");
const schemaTable = get("schema-table");
const question = get("question");
const evidence = get("evidence");
const mode = get("mode");
const descriptions = get("descriptions");
const run = get("run-query");
const tabs = [...document.querySelectorAll("[data-tab]")];
const rowNumber = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 6 });
const statuses = {
  ok: ["Đã thực thi", "ok"],
  empty: ["0 dòng", "empty-result"],
  null: ["Kết quả chỉ có NULL", "null"],
  error: ["SQL gặp lỗi", "error"],
  timeout: ["Hết thời gian", "timeout"],
};
const stopReasons = {
  accepted: "Hoàn tất thực thi",
  unchanged: "Mô hình trả lại cùng SQL",
  repeated: "Mô hình quay lại SQL đã thử",
  max_rounds: "Đã dùng số vòng sửa cho phép",
};
let settings;
let schema;
let running = false;
let schemaVersion = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, init) {
  const response = await fetch(path, init);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Yêu cầu chưa xử lý được.");
  return data;
}

function updateControls() {
  database.disabled = running || !settings?.databases.length;
  schemaTable.disabled = !schema;
  question.readOnly = running;
  evidence.readOnly = running;
  mode.disabled = running || !settings?.modes.length;
  descriptions.disabled = running || !settings?.descriptions_available;
  run.disabled = running || !schema;
  get("model-button").disabled = running || !settings;
  run.textContent = running ? "Đang chạy…" : "Chạy truy vấn";
  for (const sample of get("samples").querySelectorAll("button")) sample.disabled = running;
}

function showTab(name, focus = false) {
  for (const tab of tabs) {
    const selected = tab.dataset.tab === name;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    get(tab.getAttribute("aria-controls")).hidden = !selected;
    if (selected && focus) tab.focus();
  }
}

for (const tab of tabs) {
  tab.addEventListener("click", () => showTab(tab.dataset.tab));
  tab.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    const visible = tabs.filter((item) => !item.disabled);
    const index = visible.indexOf(tab);
    const move = event.key === "ArrowLeft" ? -1 : 1;
    const order = { Home: 0, End: visible.length - 1 };
    const next = order[event.key] ?? (index + move + visible.length) % visible.length;
    showTab(visible[next].dataset.tab, true);
    event.preventDefault();
  });
}

function clearRun(message) {
  get("query-error").hidden = true;
  get("run-meta").textContent = "";
  get("result-content").replaceChildren();
  get("view-compare").replaceChildren();
  get("view-trace").replaceChildren();
  get("tab-compare").disabled = true;
  get("tab-trace").disabled = true;
  get("run-state").hidden = false;
  get("run-state").textContent = message;
  showTab("result");
}

function errorMessage(message) {
  get("query-error").textContent = message;
  get("query-error").hidden = false;
}

function makeOptions(select, values) {
  select.replaceChildren(...values.map(([id, label]) => new Option(label, id)));
}

function renderSamples(records) {
  get("samples").replaceChildren(...records.map((sample) => {
    const button = element("button", sample.question);
    button.type = "button";
    button.dataset.evidence = sample.evidence;
    button.title = sample.evidence ? `Kiến thức ngoài: ${sample.evidence}` : "Không có kiến thức ngoài";
    button.setAttribute("aria-pressed", String(question.value === sample.question));
    button.addEventListener("click", () => {
      question.value = sample.question;
      evidence.value = sample.evidence;
      evidence.dispatchEvent(new Event("input"));
      question.dispatchEvent(new Event("input"));
      question.focus();
    });
    return button;
  }));
}

function dataTable(headers, rows) {
  const table = element("table", undefined, "data-table");
  const header = table.createTHead().insertRow();
  for (const text of headers) {
    const th = element("th", text);
    th.scope = "col";
    header.append(th);
  }
  const body = table.createTBody();
  for (const cells of rows) {
    const row = body.insertRow();
    for (const value of cells) {
      const cell = row.insertCell();
      if (value instanceof Node) cell.append(value);
      else if (typeof value === "number") {
        cell.textContent = rowNumber.format(value);
        cell.className = "number";
      } else {
        cell.textContent = value ?? "NULL";
        if (value === null) cell.className = "null-value";
      }
    }
  }
  return table;
}

function renderSchema() {
  const table = schema?.tables.find((item) => item.name === schemaTable.value);
  if (!table) {
    get("schema-info").replaceChildren();
    return;
  }
  const fkCols = new Set(table.foreign_keys.map((key) => key.column));
  const columns = table.columns.map((col) => {
    const name = element("div");
    const flags = [
      col.pk && "PK",
      fkCols.has(col.name) && "FK",
      col.not_null && "NOT NULL",
    ].filter(Boolean);
    name.append(element("code", col.name));
    if (flags.length) name.append(element("small", flags.join(" · ")));
    return [name, element("code", col.type || "—")];
  });
  const columnTable = dataTable(["Cột", "Kiểu"], columns);
  columnTable.classList.add("schema-table");
  const keys = element("div", undefined, "foreign-keys");
  keys.append(element("strong", "Khóa ngoại"));
  if (!table.foreign_keys.length) keys.append(element("p", "Bảng này không khai báo khóa ngoại."));
  for (const key of table.foreign_keys) {
    const line = element("p");
    const target = key.target_column ? `${key.table}.${key.target_column}` : key.table;
    line.append(element("code", key.column), " → ", element("code", target));
    keys.append(line);
  }
  get("schema-info").replaceChildren(columnTable, keys);
}

async function selectDatabase() {
  const version = ++schemaVersion;
  const current = settings.databases.find((item) => item.id === database.value);
  schema = undefined;
  clearRun("Kết quả sẽ hiển thị sau khi chạy truy vấn.");
  schemaTable.replaceChildren();
  renderSchema();
  updateControls();
  get("query-context").textContent = `Schema sẽ được đọc từ ${current.label}.`;
  get("database-description").textContent = current.description;
  get("input-user").textContent = "DDL của database và câu hỏi tiếng Việt";
  renderSamples(current.samples);
  try {
    const result = await api(`/api/schema/${encodeURIComponent(current.id)}`);
    if (version !== schemaVersion) return;
    schema = result;
    makeOptions(schemaTable, schema.tables.map((table) => [table.name, table.name]));
    if (schema.tables.some((table) => table.name === "Customer_Orders")) {
      schemaTable.value = "Customer_Orders";
    }
    get("database-description").textContent = `${schema.description} ${schema.tables.length} bảng.`;
    get("input-user").textContent = `${schema.tables.length} bảng dạng CREATE TABLE và câu hỏi tiếng Việt`;
    renderSchema();
  } catch (error) {
    if (version === schemaVersion) errorMessage(error.message);
  } finally {
    if (version === schemaVersion) updateControls();
  }
}

function statusBadge(result) {
  const [label, variant] = statuses[result.status];
  return element("span", label, `badge ${variant}`);
}

function resultRows(result, limit = result.rows.length) {
  const nodes = [];
  if (result.columns.length && result.rows.length) {
    const scroll = element("div", undefined, "data-scroll");
    scroll.append(dataTable(result.columns, result.rows.slice(0, limit)));
    nodes.push(scroll);
  }
  if (result.error) {
    const message = result.status === "timeout" ? "SQLite đã dừng truy vấn quá thời gian." : result.error;
    nodes.push(element("p", message, "error-note result-note"));
  }
  if (result.status === "empty") {
    nodes.push(element("p", "Truy vấn chạy được nhưng trả về bảng rỗng.", "context result-note"));
  }
  if (limit < result.rows.length || result.truncated) {
    const shown = Math.min(result.rows.length, limit);
    nodes.push(element("p", `Đang hiển thị ${shown} dòng đầu.`, "context result-note"));
  }
  return nodes;
}

function sqlBlock(text, marker, variant) {
  const pre = element("pre");
  const code = element("code");
  if (marker && marker[0] < marker[1]) {
    const [start, end] = marker;
    code.append(text.slice(0, start), element("mark", text.slice(start, end), variant), text.slice(end));
  } else {
    code.textContent = text || "Không tách được câu SQL.";
  }
  pre.append(code);
  return pre;
}

function changedRange(before, after) {
  let start = 0;
  let tail = 0;
  const length = Math.min(before.length, after.length);
  while (start < length && before[start] === after[start]) start += 1;
  while (tail < length - start && before.at(-1 - tail) === after.at(-1 - tail)) tail += 1;
  return [[start, before.length - tail], [start, after.length - tail]];
}

function comparePanel(title, result, marker, variant) {
  const panel = element("article", undefined, "compare-panel");
  const summary = element("div", undefined, "summary");
  summary.append(statusBadge(result));
  if (result.rows.length) summary.append(element("span", `${result.rows.length} dòng`, "context"));
  panel.append(element("h3", title), summary, sqlBlock(result.sql, marker, variant), ...resultRows(result, 5));
  return panel;
}

function renderCompare(result) {
  const { baseline, final } = result;
  const message = baseline.sql === final.sql
    ? "Hai nhánh kết thúc với cùng một câu SQL."
    : "Hai nhánh dùng chung SQL ban đầu. Nhánh có phản hồi tiếp tục chạy vòng sửa.";
  const [removed, added] = changedRange(baseline.sql, final.sql);
  const panels = element("div", undefined, "comparison");
  panels.append(
    comparePanel("Một lần sinh SQL", baseline, removed, "removed"),
    comparePanel(result.mode_label, final, added, "added"),
  );
  get("view-compare").replaceChildren(element("p", message, "context"), panels);
}

function detailsBlock(title, content, className = "code-details") {
  const details = element("details", undefined, className);
  details.append(element("summary", title), content);
  return details;
}

function tokens(value) {
  return value === null || value === undefined ? "—" : rowNumber.format(value);
}

function callLine(call) {
  if (!call) return null;
  return element(
    "p",
    `${tokens(call.prompt_tokens)} token vào · ${tokens(call.completion_tokens)} token ra · ${rowNumber.format(call.seconds ?? 0)} giây`,
    "context",
  );
}

function hintList(title, items) {
  const box = element("div", undefined, "hint-box");
  box.append(element("strong", title));
  const list = element("ul");
  const lines = items.flatMap((text) => text.split("\n"))
    .map((line) => line.replace(/^\s*-\s*/, "").trim())
    .filter(Boolean);
  for (const line of lines) list.append(element("li", line));
  box.append(list);
  return box;
}

function renderTrace(result) {
  const list = element("ol", undefined, "attempt-list");
  for (const [index, attempt] of result.attempts.entries()) {
    const step = element("li");
    const heading = element("div", undefined, "attempt-heading");
    const title = index ? `Lần thử ${index + 1} (sau vòng sửa ${index})` : "Lần thử đầu";
    heading.append(element("h3", title), statusBadge(attempt));
    if (attempt.rows.length) heading.append(element("span", `${attempt.rows.length} dòng`, "context"));
    if (index === result.chosen_attempt) heading.append(element("span", "Được nộp", "badge chosen"));
    step.append(heading);
    const line = callLine(attempt.call);
    if (line) step.append(line);
    step.append(sqlBlock(attempt.sql));
    if (attempt.error) step.append(element("p", attempt.error, "error-note result-note"));
    if (attempt.triggered) {
      step.append(element("p", `Kích hoạt vòng sửa vì ${attempt.reason}.`, "trigger-note"));
      if (attempt.value_hints.length) step.append(hintList("Gợi ý giá trị đã gửi", attempt.value_hints));
      if (attempt.schema_hints.length) step.append(hintList("Gợi ý lược đồ đã gửi", attempt.schema_hints));
      if (attempt.evidence?.length) step.append(hintList(`Chẩn đoán đã gửi (${attempt.diagnosis})`, attempt.evidence));
      step.append(detailsBlock("Toàn văn phản hồi thực thi đã gửi", element("pre", attempt.feedback)));
    } else if (result.repair) {
      step.append(element("p", "Không kích hoạt vòng sửa: truy vấn chạy được và có dữ liệu.", "context result-note"));
    }
    list.append(step);
  }
  const sections = [list];
  if (result.stop) sections.push(element("p", stopReasons[result.stop], "context result-note"));
  const requests = element("div");
  for (const [index, call] of result.calls.entries()) {
    const section = element("section", undefined, "request");
    const title = index ? `Vòng sửa ${index}` : "Lần sinh SQL đầu tiên";
    section.append(
      element("h3", title),
      element("p", `${call.messages.length} thông điệp · ${tokens(call.prompt_tokens)} token vào · ${tokens(call.completion_tokens)} token ra · ${rowNumber.format(call.seconds ?? 0)} giây`, "context"),
    );
    for (const message of call.messages) {
      section.append(detailsBlock(message.role, element("pre", message.content)));
    }
    section.append(detailsBlock("Phản hồi thô của mô hình", element("pre", call.raw)));
    requests.append(section);
  }
  sections.push(detailsBlock("Xem đầu vào và phản hồi của mô hình", requests, "request-details"));
  get("view-trace").replaceChildren(...sections);
}

function warningPanel(warnings) {
  const box = element("div", undefined, "warning-box");
  box.append(element("strong", "Cần kiểm tra lại: phản hồi thực thi không phát hiện được các trường hợp này"));
  const list = element("ul");
  for (const warning of warnings) list.append(element("li", warning.message));
  box.append(list);
  return box;
}

function costPanel(result) {
  const { cost } = result;
  const rows = result.calls.map((call, index) => [
    index ? `Vòng sửa ${index}` : "Lần sinh đầu",
    tokens(call.prompt_tokens),
    tokens(call.completion_tokens),
    `${rowNumber.format(call.seconds ?? 0)} giây`,
  ]);
  rows.push(["Tổng", tokens(cost.prompt_tokens), tokens(cost.completion_tokens), `${rowNumber.format(cost.llm_seconds)} giây`]);
  const table = dataTable(["Lượt gọi mô hình", "Token vào", "Token ra", "Thời gian"], rows);
  table.classList.add("cost-table");
  const scroll = element("div", undefined, "data-scroll");
  scroll.append(table);
  return detailsBlock(`Chi phí: ${cost.calls} lượt gọi · ${tokens(cost.prompt_tokens + cost.completion_tokens)} token`, scroll, "code-details query-code");
}

function renderResult(result) {
  const summary = element("div", undefined, "summary");
  summary.append(statusBadge(result.final));
  if (result.final.rows.length) {
    summary.append(element("span", `${result.final.rows.length}${result.final.truncated ? "+" : ""} dòng`, "context"));
  }
  summary.append(element("span", result.mode_label, "badge mode"));
  if (result.descriptions) summary.append(element("span", "Có mô tả cột", "badge mode"));
  if (result.evidence) summary.append(element("span", "Có kiến thức ngoài", "badge mode"));
  const nodes = [summary];
  if (result.warnings.length) nodes.push(warningPanel(result.warnings));
  nodes.push(...resultRows(result.final));
  nodes.push(detailsBlock("SQL đã nộp", sqlBlock(result.final.sql), "code-details query-code"), costPanel(result));
  get("run-state").hidden = true;
  get("result-content").replaceChildren(...nodes);
  get("run-meta").textContent = `${rowNumber.format(result.seconds)} giây · ${result.calls.length} lượt gọi · prompt đầu ${tokens(result.cost.first_prompt_tokens)} token`;
  get("tab-trace").disabled = false;
  get("tab-compare").disabled = !result.repair;
  if (result.repair) renderCompare(result);
  renderTrace(result);
}

function updateModeDescription() {
  const current = settings?.modes.find((item) => item.id === mode.value);
  get("mode-description").textContent = current ? current.description : "";
}

function updateInputFacts() {
  get("input-descriptions").textContent = descriptions.checked
    ? "Có: toàn bộ mô tả cột của database (đầu vào D)."
    : "Không gửi.";
  get("input-evidence").textContent = evidence.value.trim() ? "Có, theo ô kiến thức ngoài." : "Không gửi.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (running || !schema) return;
  const text = question.value.trim();
  if (!text) {
    errorMessage("Nhập câu hỏi hoặc chọn một câu mẫu.");
    question.focus();
    return;
  }
  const options = {
    database: database.value,
    question: text,
    evidence: evidence.value.trim(),
    mode: mode.value,
    descriptions: descriptions.checked,
  };
  running = true;
  clearRun(mode.value !== "zero_shot"
    ? "Đang sinh SQL, chạy SQLite và sửa nếu cần…"
    : "Đang sinh SQL và chạy SQLite…");
  updateControls();
  try {
    const result = await api("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(options),
    });
    renderResult(result);
  } catch (error) {
    clearRun("Lượt chạy chưa hoàn tất. Bạn có thể chạy lại.");
    errorMessage(error.message);
  } finally {
    running = false;
    updateControls();
  }
});

database.addEventListener("change", selectDatabase);
schemaTable.addEventListener("change", renderSchema);
mode.addEventListener("change", updateModeDescription);
descriptions.addEventListener("change", updateInputFacts);
evidence.addEventListener("input", updateInputFacts);
question.addEventListener("input", () => {
  get("query-error").hidden = true;
  if (get("result-content").childNodes.length) {
    clearRun("Kết quả sẽ hiển thị sau khi chạy truy vấn.");
  }
  for (const sample of get("samples").querySelectorAll("button")) {
    sample.setAttribute("aria-pressed", String(question.value === sample.textContent));
  }
});
question.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    if (!run.disabled) form.requestSubmit();
  }
});

async function start() {
  if (matchMedia("(max-width: 640px)").matches) get("schema").open = false;
  try {
    settings = await api("/api/config");
    get("model-name").textContent = settings.model;
    get("model-button").disabled = false;
    get("system-prompt").textContent = settings.system;
    question.maxLength = settings.max_question;
    evidence.maxLength = settings.max_evidence;
    makeOptions(mode, settings.modes.map((item) => [item.id, item.label]));
    mode.value = settings.default_mode;
    updateModeDescription();
    if (!settings.descriptions_available) {
      get("descriptions-note").textContent = "Chưa có file mô tả cột (đặt VISQL_DESCRIPTIONS).";
    }
    updateInputFacts();
    get("input-samples").textContent = `${settings.sample_rows} dòng mẫu mỗi bảng. Phản hồi thực thi tối đa ${settings.rounds} vòng.`;
    if (!settings.databases.length) {
      errorMessage("Chưa có SQLite cho demo. Kiểm tra thư mục dữ liệu của repo.");
      return;
    }
    const groups = new Map();
    for (const item of settings.databases) {
      if (!groups.has(item.group)) groups.set(item.group, []);
      groups.get(item.group).push(item);
    }
    database.replaceChildren(...[...groups].map(([group, items]) => {
      const optgroup = document.createElement("optgroup");
      optgroup.label = `${group} (${items.length})`;
      optgroup.append(...items.map((item) => new Option(item.label, item.id)));
      return optgroup;
    }));
    await selectDatabase();
  } catch (error) {
    get("model-name").textContent = "Chưa tải được cấu hình";
    errorMessage(error.message);
  }
}

// Model settings: local MLX checkpoints or an OpenAI-compatible endpoint.
const modelDialog = get("model-dialog");
const modelForm = get("model-form");
const apiInputs = ["api-url", "api-name", "api-key", "api-label"].map(get);

function selectedSource() {
  return modelForm.querySelector("input[name=source]:checked")?.value;
}

function updateApiFields() {
  const api = selectedSource() === "api";
  for (const input of apiInputs) input.disabled = !api;
}

function renderModels(models) {
  get("local-models").replaceChildren(...models.local.map((item) => {
    const label = element("label", undefined, "option");
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "source";
    input.value = item.id;
    input.disabled = !item.available;
    const text = element("span", item.label);
    text.append(element("small", item.available ? item.repo : `Chưa có trong cache: ${item.repo}`));
    label.append(input, text);
    return label;
  }));
  get("api-url").value = models.api.url;
  get("api-name").value = models.api.name;
  get("api-label").value = models.api.label;
  get("api-key").value = "";
  get("api-key").placeholder = models.api.has_key ? "Đã lưu, để trống để giữ" : "Để trống nếu endpoint không cần";
  const active = modelForm.querySelector(`input[name=source][value="${models.active}"]`)
    || modelForm.querySelector("input[name=source][value=api]");
  active.checked = true;
  updateApiFields();
}

function showModelError(message) {
  get("model-error").textContent = message;
  get("model-error").hidden = !message;
}

get("model-button").addEventListener("click", async () => {
  showModelError("");
  try {
    renderModels(await api("/api/models"));
    modelDialog.showModal();
  } catch (error) {
    errorMessage(error.message);
  }
});
get("model-cancel").addEventListener("click", () => modelDialog.close());
modelForm.addEventListener("change", updateApiFields);
modelForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const apply = get("model-apply");
  const source = selectedSource();
  showModelError("");
  apply.disabled = true;
  get("model-cancel").disabled = true;
  apply.textContent = source === "api" ? "Đang kiểm tra…" : "Đang mở mô hình…";
  try {
    const result = await api("/api/model", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source,
        url: get("api-url").value,
        name: get("api-name").value,
        key: get("api-key").value,
        label: get("api-label").value,
      }),
    });
    settings.model = result.label;
    get("model-name").textContent = result.label;
    clearRun("Đã đổi mô hình. Kết quả sẽ hiển thị sau khi chạy truy vấn.");
    modelDialog.close();
  } catch (error) {
    showModelError(error.message);
  } finally {
    apply.disabled = false;
    get("model-cancel").disabled = false;
    apply.textContent = "Áp dụng";
  }
});

start();
