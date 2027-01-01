document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("[data-busy-label]");
    if (button) {
      button.disabled = true;
      button.textContent = button.dataset.busyLabel;
    }
  });
});

const element = (tag, text) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
};

const displayValue = (value) => value === null || value === undefined ? ""
  : typeof value === "object" ? JSON.stringify(value) : String(value);

// Every value is written with textContent; data is never interpreted as HTML.
function renderValue(value) {
  if (value === null || typeof value !== "object") return element("span", displayValue(value));
  if (Array.isArray(value)) {
    const list = element("ul");
    value.forEach((item) => {
      const entry = element("li");
      entry.append(renderValue(item));
      list.append(entry);
    });
    return list;
  }
  return renderRecord(value);
}

function renderRecord(record) {
  const list = element("dl");
  list.className = "record-fields";
  Object.entries(record).forEach(([name, value]) => {
    const detail = element("dd");
    detail.append(renderValue(value));
    list.append(element("dt", name), detail);
  });
  return list;
}

function renderTable(dataset, sort, descending, onSort, onView) {
  const table = element("table");
  table.append(element("caption", dataset.name));
  const head = element("thead");
  const heading = element("tr");
  dataset.columns.forEach((column) => {
    const cell = element("th");
    cell.scope = "col";
    const button = element("button", sort === column ? `${column} ${descending ? "▼" : "▲"}` : column);
    button.type = "button";
    button.className = "sort-button";
    button.addEventListener("click", () => onSort(column));
    cell.setAttribute("aria-sort", sort === column ? (descending ? "descending" : "ascending") : "none");
    cell.append(button);
    heading.append(cell);
  });
  const actions = element("th", "Record");
  actions.scope = "col";
  heading.append(actions);
  head.append(heading);
  const body = element("tbody");
  dataset.data.rows.forEach((row) => {
    const line = element("tr");
    dataset.columns.forEach((column) => {
      const value = Object.hasOwn(row.values, column) ? row.values[column] : null;
      const cell = element("td", displayValue(value));
      if (typeof value === "number") cell.classList.add("numeric");
      if (column.toLocaleLowerCase() === "status" && typeof value === "string") {
        const badge = element("fluent-badge", value);
        badge.setAttribute("appearance", "tint");
        badge.setAttribute("color", "brand");
        cell.replaceChildren(badge);
      }
      line.append(cell);
    });
    const viewCell = element("td");
    const view = element("button", "View");
    view.type = "button";
    view.className = "view-button";
    view.setAttribute("aria-label", `View record ${row.key}`);
    view.addEventListener("click", () => onView(row.key));
    viewCell.append(view);
    line.append(viewCell);
    body.append(line);
  });
  table.append(head, body);
  return table;
}

function renderPager(data, onPage) {
  const buttons = [["First", 1], ["Previous", data.page - 1], ["Next", data.page + 1], ["Last", data.pages]]
    .map(([label, page]) => {
      const button = element("button", label);
      button.type = "button";
      button.disabled = page < 1 || page > data.pages || page === data.page;
      button.addEventListener("click", () => onPage(page));
      return button;
    });
  buttons.splice(2, 0, element("span", `Page ${data.page} of ${data.pages}`));
  return buttons;
}

async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (response.status === 404) return null;
  if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) {
    throw new Error("The server did not return scenario data.");
  }
  return response.json();
}

function startWorkspace() {
  const byId = (id) => document.querySelector(`#${id}`);
  const output = byId("data-output");
  const status = byId("data-status");
  const pager = byId("pager");
  const detail = byId("record-detail");
  const picker = byId("dataset");
  const search = byId("record-search");
  const pageSize = byId("page-size");
  const lookup = byId("lookup-form");
  const state = { datasets: [], page: 1, sort: "", descending: false, request: 0 };

  const fail = (error) => {
    status.setAttribute("role", "alert");
    status.textContent = "Unable to load scenario data. Sign in again or ask the operator to check the logs.";
    console.error("Scenario data could not be loaded.", error);
  };

  async function showRecord(key) {
    const record = await fetchJson(
      `/api/datasets/${encodeURIComponent(picker.value)}/record?key=${encodeURIComponent(key)}`);
    detail.hidden = false;
    if (!record) {
      detail.replaceChildren(element("p", `No record "${key}" in this dataset.`));
      return;
    }
    const heading = element("h3", `Record ${record.key}`);
    const close = element("button", "Close record");
    close.type = "button";
    close.addEventListener("click", () => { detail.hidden = true; detail.replaceChildren(); });
    detail.replaceChildren(heading, renderRecord(record.values), close);
    detail.scrollIntoView?.({ block: "nearest" });
  }

  async function load() {
    const request = ++state.request;
    const query = new URLSearchParams({
      q: search.value, page: state.page, pageSize: pageSize.value, desc: state.descending,
    });
    if (state.sort) query.set("sort", state.sort);
    const dataset = await fetchJson(`/api/datasets/${encodeURIComponent(picker.value)}?${query}`);
    if (request !== state.request) return;
    status.setAttribute("role", "status");
    output.replaceChildren();
    pager.replaceChildren();
    pager.hidden = true;
    lookup.hidden = true;
    search.disabled = pageSize.disabled = !dataset || dataset.kind !== "table";
    byId("record-count").textContent = dataset?.data ? String(dataset.data.total) : "Not tabular";
    byId("ask-link").href = `/Agent?dataset=${encodeURIComponent(picker.value)}`;
    if (!dataset) {
      status.textContent = "That dataset is no longer available. Reload the page.";
    } else if (dataset.error) {
      status.setAttribute("role", "alert");
      status.textContent = `${dataset.source}: ${dataset.error}`;
    } else if (dataset.kind === "table") {
      const data = dataset.data;
      state.page = data.page;
      lookup.hidden = data.total === 0;
      byId("record-key-label").textContent = dataset.keyColumn
        ? `Look up a record by ${dataset.keyColumn}` : "Look up a record by row number";
      if (data.matching === 0) {
        status.textContent = data.total ? "No records match your search." : "No records available.";
        return;
      }
      output.append(renderTable(dataset, state.sort, state.descending, (column) => {
        state.descending = state.sort === column && !state.descending;
        state.sort = column;
        state.page = 1;
        load().catch(fail);
      }, (key) => showRecord(key).catch(fail)));
      pager.replaceChildren(...renderPager(data, (page) => { state.page = page; load().catch(fail); }));
      pager.hidden = data.pages <= 1;
      const first = (data.page - 1) * data.pageSize + 1;
      status.textContent = `Showing ${first}-${first + data.rows.length - 1} of ${data.matching}`
        + `${data.matching === data.total ? "" : ` matching (${data.total} total)`} records.`;
    } else if (dataset.kind === "document") {
      output.append(renderValue(dataset.document));
      status.textContent = `${dataset.name}: document loaded.`;
    } else if (dataset.kind === "text") {
      output.append(element("pre", dataset.text));
      status.textContent = `${dataset.name}: text loaded.`;
    } else {
      status.textContent = `${dataset.source} (${dataset.size} bytes) is stored but has no preview.`;
    }
  }

  const reset = () => {
    state.page = 1;
    state.sort = "";
    state.descending = false;
    search.value = "";
    byId("record-key").value = "";
    detail.hidden = true;
    load().catch(fail);
  };
  picker.addEventListener("change", reset);
  search.addEventListener("input", () => { state.page = 1; load().catch(fail); });
  pageSize.addEventListener("change", () => { state.page = 1; load().catch(fail); });
  lookup.addEventListener("submit", (event) => {
    event.preventDefault();
    showRecord(byId("record-key").value).catch(fail);
  });

  fetchJson("/api/datasets").then((datasets) => {
    state.datasets = datasets ?? [];
    byId("dataset-count").textContent = String(state.datasets.length);
    if (!state.datasets.length) {
      status.textContent = "No data files are available yet. Upload files to the scenario data container.";
      byId("record-count").textContent = "0";
      return undefined;
    }
    state.datasets.forEach((set) => {
      const option = element("option", set.kind === "table" ? `${set.name} (${set.count})` : set.name);
      option.value = set.id;
      picker.append(option);
    });
    picker.disabled = false;
    picker.value = (state.datasets.find((set) => set.kind === "table") ?? state.datasets[0]).id;
    return load();
  }).catch(fail);
}

if (document.querySelector("#scenario-data")) startWorkspace();
