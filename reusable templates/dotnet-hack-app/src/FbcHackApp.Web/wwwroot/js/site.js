document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("[data-busy-label]");
    if (button) {
      button.disabled = true;
      button.textContent = button.dataset.busyLabel;
    }
  });
});

function renderScenarioData(data, output, status, search = "") {
    const allRecords = Array.isArray(data) ? data : data?.records ?? data?.rows;
    output.replaceChildren();
    if (!Array.isArray(allRecords)) {
      const formatted = document.createElement("pre");
      formatted.textContent = JSON.stringify(data, null, 2);
      output.append(formatted);
      status.textContent = "JSON document loaded.";
      return null;
    }
    const query = search.trim().toLocaleLowerCase();
    const records = query ? allRecords.filter((record) =>
      JSON.stringify(record).toLocaleLowerCase().includes(query)) : allRecords;
    const counts = { total: allRecords.length, matching: records.length };
    if (records.length === 0) {
      status.textContent = allRecords.length ? "No records match your search." : "No records available.";
      return counts;
    }

    const rows = records.map((record) =>
      record !== null && typeof record === "object" && !Array.isArray(record) ? record : { value: record });
    const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))];
    const table = document.createElement("table");
    const caption = document.createElement("caption");
    caption.textContent = `${records.length} scenario records`;
    table.append(caption);
    const head = document.createElement("thead");
    const heading = document.createElement("tr");
    columns.forEach((column) => {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = column;
      heading.append(cell);
    });
    const detailHeading = document.createElement("th");
    detailHeading.scope = "col";
    detailHeading.textContent = "Details";
    heading.append(detailHeading);
    head.append(heading);
    table.append(head);
    const body = document.createElement("tbody");
    rows.forEach((row, index) => {
      const line = document.createElement("tr");
      columns.forEach((column) => {
        const cell = document.createElement("td");
        const value = Object.hasOwn(row, column) ? row[column] : null;
        cell.textContent = value === null ? "" : typeof value === "object"
          ? JSON.stringify(value) : String(value);
        if (typeof value === "number") cell.classList.add("numeric");
        if (column.toLocaleLowerCase() === "status" && typeof value === "string") {
          const badge = document.createElement("fluent-badge");
          badge.setAttribute("appearance", "tint");
          badge.setAttribute("color", "brand");
          badge.textContent = value;
          cell.replaceChildren(badge);
        }
        line.append(cell);
      });
      const detailCell = document.createElement("td");
      const detail = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Details";
      summary.setAttribute("aria-label", `View details for record ${index + 1}`);
      const formatted = document.createElement("pre");
      formatted.classList.add("record-detail");
      formatted.textContent = JSON.stringify(records[index], null, 2);
      detail.append(summary, formatted);
      detailCell.append(detail);
      line.append(detailCell);
      body.append(line);
    });
    table.append(body);
    output.append(table);
    status.textContent = query ? `${records.length} of ${allRecords.length} matching records.`
      : `${records.length} records loaded.`;
    return counts;
  }

  if (document.querySelector("#scenario-data")) {
    const output = document.querySelector("#data-output");
    const status = document.querySelector("#data-status");
    fetch("/scenario-data", { headers: { Accept: "application/json" } })
      .then((response) => {
        if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) {
          throw new Error("The server did not return scenario JSON.");
        }
        return response.json();
      })
      .then((data) => {
        const search = document.querySelector("#record-search");
        const clear = document.querySelector("#clear-search");
        const refresh = () => {
          const counts = renderScenarioData(data, output, status, search.value);
          document.querySelector("#record-count").textContent = counts?.total ?? "Document";
          document.querySelector("#match-count").textContent = counts?.matching ?? "Not tabular";
          search.disabled = counts === null;
          clear.toggleAttribute("disabled", counts === null);
        };
        search.addEventListener("input", refresh);
        clear.addEventListener("click", () => { search.value = ""; refresh(); search.focus(); });
        refresh();
      })
      .catch((error) => {
        status.setAttribute("role", "alert");
        status.textContent = "Unable to load scenario data. Sign in again or ask the operator to check the logs.";
        console.error("Scenario data could not be loaded.", error);
      });
  }
