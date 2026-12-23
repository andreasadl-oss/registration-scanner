"use strict";

(() => {
  const PAGE_SIZE = 50;
  const byId = (id) => document.getElementById(id);
  const status = byId("list-status");
  const body = byId("list-table").tBodies[0];
  const previous = byId("list-previous");
  const next = byId("list-next");

  let data;
  let field; // field name -> position in a row
  let rows = []; // the rows being listed
  let page = 0;

  // A lag in the unit it was compared in, never converted to days.
  function lagText(row) {
    const lag = row[field.lag];
    if (lag === null) return "not known";
    const unit = data.precisions[row[field.lag_precision]];
    if (lag === 0 && unit !== "day") return "Order Undetermined";
    return `${lag} ${unit}${Math.abs(lag) === 1 ? "" : "s"}`;
  }

  function startText(row) {
    const start = row[field.start_date];
    if (start === null) return "not stated";
    return row[field.start_date_inferred] ? `${start} (inferred)` : start;
  }

  function flagCell(row) {
    const list = element("ul");
    for (const rule of row[field.rules]) list.append(element("li", data.rules[rule].name));
    const cell = element("td");
    cell.append(list);
    return cell;
  }

  function tableRow(row) {
    const registry = data.registries[row[field.registry]];
    const heading = element("th");
    heading.scope = "row";
    heading.append(recordLink(registry.registry, row[field.id]));
    const tr = element("tr");
    tr.append(
      heading,
      element("td", registry.name),
      flagCell(row),
      element("td", row[field.registration_date] ?? "not stated"),
      element("td", startText(row)),
      element("td", lagText(row)),
    );
    return tr;
  }

  function render() {
    const start = page * PAGE_SIZE;
    const shown = rows.slice(start, start + PAGE_SIZE);
    body.replaceChildren(...shown.map(tableRow));
    status.textContent = shown.length
      ? `Records ${start + 1} to ${start + shown.length} of ${rows.length}, ordered by registry and ID`
      : "No flagged records";
    previous.disabled = page === 0;
    next.disabled = start + PAGE_SIZE >= rows.length;
  }

  function turn(step) {
    page += step;
    render();
    byId("list").scrollIntoView();
  }

  previous.addEventListener("click", () => turn(-1));
  next.addEventListener("click", () => turn(1));

  status.textContent = "Loading the list.";
  fetchJson("data/list.json").then(
    (loaded) => {
      data = loaded;
      field = Object.fromEntries(data.fields.map((name, i) => [name, i]));
      rows = data.rows;
      byId("list-table").hidden = false;
      byId("list-pager").hidden = false;
      render();
    },
    () => {
      status.textContent = "The list could not be loaded. Reload the page to try again.";
    },
  );
})();
