const get = (id) => document.getElementById(id);
const form = get("review-form");
const note = get("note");
const task = new URLSearchParams(location.search).get("task") === "translation" ? "translation" : "errors";
const intros = {
  errors: "100 câu SQL chạy ra dữ liệu nhưng bị chấm sai, kèm nhãn Claude gán lần đầu.",
  translation: "Câu hỏi tiếng Việt đặt cạnh bản gốc tiếng Anh, rút từ ViSpider dev, ViSpider test và ViBIRD dev. Trang không cho biết mô hình làm đúng hay sai câu nào, để nhãn không bị ảnh hưởng.",
};
const legends = { errors: "Nhãn chính", translation: "Chất lượng bản dịch" };
const datasetName = {
  "vispider/dev": "ViSpider dev", "vispider/test": "ViSpider test", "vibird/dev": "ViBIRD dev",
  vispider: "ViSpider test", vibird: "ViBIRD dev",
};
const modelName = { "qwen2.5-coder-7b": "Qwen2.5-Coder-7B", "gemma-4-e4b": "Gemma 4 E4B" };
let data;
let index = 0;
let saving = false;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, init) {
  const response = await fetch(path, init);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Yêu cầu chưa xử lý được.");
  return body;
}

const items = () => data.items;
const current = () => items()[index];
const reviewOf = (item) => data.reviews[item.key];
const flagNames = () => Object.keys(data.flags);

// Blind items hide Claude's label until the reviewer's own label is saved.
const claudeVisible = (item) => !item.blind_subset || Boolean(reviewOf(item));

function differs(item) {
  const review = reviewOf(item);
  return Boolean(review) && review.label !== item.claude.label;
}

function visible(item) {
  const filter = get("filter").value;
  if (filter === "todo") return !reviewOf(item);
  if (filter === "blind") return item.blind_subset;
  if (filter === "changed") return differs(item);
  return true;
}

function resultTable(result) {
  if (result.error) return [element("p", result.error, "error-note result-note")];
  if (!result.rows.length) return [element("p", "Kết quả rỗng.", "context result-note")];
  const table = element("table", undefined, "data-table");
  const head = table.createTHead().insertRow();
  for (const name of result.columns) {
    const th = element("th", name);
    th.scope = "col";
    head.append(th);
  }
  const body = table.createTBody();
  for (const cells of result.rows) {
    const row = body.insertRow();
    for (const value of cells) row.insertCell().textContent = value;
  }
  const scroll = element("div", undefined, "data-scroll");
  scroll.append(table);
  const nodes = [scroll];
  if (result.truncated) nodes.push(element("p", "Chỉ hiện 5 dòng đầu.", "context result-note"));
  return nodes;
}

function labelSummary(label) {
  const box = element("div", undefined, "label-summary");
  const head = element("p");
  head.append(element("code", label.label), ` — ${data.choices[label.label]}`);
  box.append(head);
  const flags = flagNames().filter((flag) => label[flag]).map((flag) => data.flags[flag]);
  if (label.count_zero) flags.push("COUNT trả về 0 (phản hồi không kích hoạt)");
  box.append(element("p", flags.length ? flags.join(" · ") : "Không có cờ.", "context"));
  if (label.note) box.append(element("p", label.note));
  return box;
}

function badge(text, variant = "") {
  return element("span", text, `badge ${variant}`);
}

function setName(item) {
  return datasetName[item.split ? `${item.dataset}/${item.split}` : item.dataset] || item.dataset;
}

function renderErrorItem(item) {
  get("q-vi").textContent = item.question_vi;
  get("q-en").textContent = item.question_en;
  get("evidence-row").hidden = !item.evidence_vi;
  get("evidence").textContent = item.evidence_vi;
  get("gold-sql").textContent = item.gold_sql;
  get("pred-sql").textContent = item.pred_sql;
  get("gold-result").replaceChildren(...resultTable(item.gold_result));
  get("pred-result").replaceChildren(...resultTable(item.pred_result));
}

function renderTranslationItem(item) {
  get("t-q-vi").textContent = item.question_vi;
  get("t-q-en").textContent = item.question_en;
  get("t-ev-vi").textContent = item.evidence_vi;
  get("t-ev-en").textContent = item.evidence_en;
  for (const row of document.querySelectorAll(".t-evidence")) row.hidden = !item.evidence_en;
  get("t-gold-sql").textContent = item.gold_sql;
}

function renderItem() {
  const item = current();
  const review = reviewOf(item);
  get("item-title").textContent = `Câu ${index + 1}/${items().length} · ${item.id}`;
  const badges = [];
  if (item.model) badges.push(badge(modelName[item.model] || item.model));
  badges.push(badge(setName(item)), badge(`db: ${item.db_id}`));
  if (item.blind_subset) badges.push(badge("Tập gán mù", "empty-result"));
  if (review) badges.push(badge("Đã rà", "ok"));
  get("item-badges").replaceChildren(...badges);
  if (task === "errors") renderErrorItem(item);
  else renderTranslationItem(item);

  const show = claudeVisible(item);
  get("claude-hidden").hidden = show;
  get("claude-label").replaceChildren(...(show ? [labelSummary(item.claude)] : []));
  if (show && review?.blind) {
    const blind = element("p", undefined, "context");
    const same = review.blind.label === item.claude.label;
    blind.append("Nhãn gán mù của bạn: ", element("code", review.blind.label), same ? " (trùng)" : " (khác)");
    get("claude-label").append(blind);
  }
  get("agree").hidden = !show;

  const label = review || (show ? item.claude : null);
  for (const input of form.querySelectorAll("input[name=choice]")) {
    input.checked = label?.label === input.value;
  }
  for (const flag of flagNames()) get(`flag-${flag}`).checked = Boolean(label?.[flag]);
  note.value = review?.note ?? "";
  get("save-state").textContent = review ? `Lưu lúc ${review.updated.slice(11, 16)}` : "Chưa rà";
  get("save-error").hidden = true;
  get("prev").disabled = index === 0;
  get("next").disabled = index === items().length - 1;
  renderList();
}

function renderList() {
  const list = items().map((item, i) => {
    if (!visible(item)) return null;
    const li = element("li");
    const button = element("button");
    button.type = "button";
    const marks = [reviewOf(item) ? "✓" : "·", item.blind_subset ? "mù" : ""].filter(Boolean);
    button.append(element("span", `${i + 1}. ${item.id}`), element("small", marks.join(" ")));
    if (differs(item)) button.classList.add("changed");
    if (i === index) button.setAttribute("aria-current", "true");
    button.addEventListener("click", () => {
      index = i;
      renderItem();
    });
    li.append(button);
    return li;
  }).filter(Boolean);
  const box = get("item-list");
  box.replaceChildren(...list);
  // Scroll the list itself, never the page, so the current item stays in view.
  const active = box.querySelector("[aria-current]");
  if (active) {
    const top = active.offsetTop;
    if (top < box.scrollTop || top + active.offsetHeight > box.scrollTop + box.clientHeight) {
      box.scrollTop = top - box.clientHeight / 3;
    }
  }
}

function renderSummary() {
  const s = data.summary;
  const rows = [
    ["Đã rà", `${s.reviewed}/${s.total}`],
    ["Gán mù", `${s.blind_done}/${s.blind_total}`],
    ["Trùng Claude (mù)", s.blind_done ? `${s.blind_agree}/${s.blind_done}` : "—"],
    ["Khác nhãn Claude", String(s.changed)],
  ];
  get("summary").replaceChildren(...rows.map(([term, value]) => {
    const div = element("div");
    div.append(element("dt", term), element("dd", value));
    return div;
  }));
  get("progress").textContent = `Đã rà ${s.reviewed}/${s.total}`;
}

function buildForm() {
  get("choice-legend").textContent = legends[task];
  get("choices").replaceChildren(...Object.entries(data.choices).map(([value, text], i) => {
    const label = element("label", undefined, "option category");
    const input = element("input");
    input.type = "radio";
    input.name = "choice";
    input.value = value;
    input.required = true;
    const key = i < 9 ? String(i + 1) : "0";
    const span = element("span");
    span.append(element("strong", `${key} · ${value}`), element("small", text));
    label.append(input, span);
    return label;
  }));
  get("flags").replaceChildren(...Object.entries(data.flags).map(([flag, text]) => {
    const label = element("label", undefined, "option");
    const input = element("input");
    input.type = "checkbox";
    input.id = `flag-${flag}`;
    label.append(input, element("span", text));
    return label;
  }));
}

async function save(label) {
  if (saving) return;
  const item = current();
  const blind = item.blind_subset && !claudeVisible(item);
  saving = true;
  get("save").disabled = true;
  get("save-error").hidden = true;
  try {
    const result = await api("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task, key: item.key, ...label, note: note.value, blind }),
    });
    data.reviews[item.key] = result.review;
    data.summary = result.summary;
    renderSummary();
    // After a blind save, stay on the item: Claude's label is shown now and the
    // reviewer may revise the final label. Otherwise move on.
    if (!blind && index < items().length - 1) index += 1;
    renderItem();
    if (blind) get("save-state").textContent = "Đã lưu nhãn gán mù. Xem nhãn Claude, sửa nếu cần, rồi sang câu sau.";
  } catch (error) {
    get("save-error").textContent = error.message;
    get("save-error").hidden = false;
  } finally {
    saving = false;
    get("save").disabled = false;
  }
}

function formLabel() {
  const checked = form.querySelector("input[name=choice]:checked");
  const label = { label: checked?.value };
  for (const flag of flagNames()) label[flag] = get(`flag-${flag}`).checked;
  return label;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const label = formLabel();
  if (!label.label) {
    get("save-error").textContent = "Chọn một nhãn.";
    get("save-error").hidden = false;
    return;
  }
  save(label);
});

get("agree").addEventListener("click", () => {
  const { claude } = current();
  const label = { label: claude.label };
  for (const flag of flagNames()) label[flag] = claude[flag];
  save(label);
});

get("prev").addEventListener("click", () => {
  index = Math.max(0, index - 1);
  renderItem();
});
get("next").addEventListener("click", () => {
  index = Math.min(items().length - 1, index + 1);
  renderItem();
});
get("filter").addEventListener("change", renderList);

document.addEventListener("keydown", (event) => {
  if (!data || event.target.closest("textarea, select") || event.metaKey || event.ctrlKey) return;
  if (event.key === "ArrowLeft" && index > 0) {
    index -= 1;
    renderItem();
  } else if (event.key === "ArrowRight" && index < items().length - 1) {
    index += 1;
    renderItem();
  } else if (/^[0-9]$/.test(event.key)) {
    const position = event.key === "0" ? 9 : Number(event.key) - 1;
    const input = form.querySelectorAll("input[name=choice]")[position];
    if (input) input.checked = true;
  } else {
    return;
  }
  event.preventDefault();
});

async function start() {
  for (const link of document.querySelectorAll(".subtabs a")) {
    if (link.dataset.task === task) link.setAttribute("aria-current", "page");
  }
  get("task-intro").textContent = `${intros[task]} Câu thuộc tập gán mù ẩn nhãn của Claude cho tới khi bạn lưu nhãn của mình.`;
  get("error-question").hidden = task !== "errors";
  get("error-view").hidden = task !== "errors";
  get("translation-view").hidden = task !== "translation";
  get("translation-sql").hidden = task !== "translation";
  try {
    data = await api(`/api/review?task=${task}`);
    document.title = `ViSQL — Rà nhãn: ${data.title}`;
    buildForm();
    renderSummary();
    const firstTodo = items().findIndex((item) => !reviewOf(item));
    index = firstTodo === -1 ? 0 : firstTodo;
    renderItem();
  } catch (error) {
    get("progress").textContent = "Chưa tải được dữ liệu";
    get("load-error").textContent = error.message;
    get("load-error").hidden = false;
  }
}

start();
