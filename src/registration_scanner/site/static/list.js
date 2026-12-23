"use strict";

(() => {
  const PAGE_SIZE = 50;
  const INTERVENTIONAL = "interventional";
  const ORDER_UNDETERMINED = "order_undetermined";
  const NOT_STATED = "not_stated"; // study type null, in the URL and the form
  const byId = (id) => document.getElementById(id);
  const form = byId("list-filters");
  const controls = form.elements; // a control's name is also its key in the URL query
  const number = (n) => n.toLocaleString("en");

  let data;
  let field; // field name -> position in a row
  let sections;

  // A lag in the unit it was compared in, never converted to days.
  function lagText(row) {
    const lag = row[field.lag];
    if (lag === null) return "not known";
    if (data.registration_orders[row[field.registration_order]] === ORDER_UNDETERMINED) {
      return "Order Undetermined";
    }
    const unit = data.precisions[row[field.lag_precision]];
    return `${lag} ${unit}${Math.abs(lag) === 1 ? "" : "s"}`;
  }

  // A date is ISO text, null if not stated, or an object if published but unreadable.
  const dateText = (date) => date?.unreadable ?? date ?? "not stated";

  function startText(row) {
    const start = dateText(row[field.start_date]);
    return row[field.start_date_inferred] ? `${start} (inferred)` : start;
  }

  function flagCell(row) {
    const rules = row[field.rules];
    if (!rules.length) return element("td", "none");
    const list = element("ul");
    for (const rule of rules) list.append(element("li", data.rules[rule].name));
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
      element("td", data.study_types[row[field.study_type]] ?? "not stated"),
      flagCell(row),
      element("td", dateText(row[field.registration_date])),
      element("td", startText(row)),
      element("td", lagText(row)),
    );
    return tr;
  }

  // One section of the list: its rows, and the page of them on show.
  function listSection(name, all) {
    const root = byId(`list-${name}`);
    const heading = root.querySelector("h2");
    const status = root.querySelector(".status");
    const body = root.querySelector("tbody");
    const previous = root.querySelector(".previous");
    const next = root.querySelector(".next");
    const jump = element("a");
    jump.href = `#list-${name}`;
    const item = element("li");
    item.append(jump);
    byId("list-jump").append(item);
    let rows = [];
    let page = 0;

    function render() {
      const start = page * PAGE_SIZE;
      const shown = rows.slice(start, start + PAGE_SIZE);
      body.replaceChildren(...shown.map(tableRow));
      const hidden = all.length - rows.length;
      const range = shown.length
        ? `Records ${number(start + 1)} to ${number(start + shown.length)} of ${number(rows.length)}`
        : "No records";
      status.textContent = range + (hidden ? `; ${number(hidden)} hidden by the filters.` : ".");
      root.querySelector(".scroll").hidden = !shown.length;
      root.querySelector(".pager").hidden = rows.length <= PAGE_SIZE;
      previous.disabled = page === 0;
      next.disabled = start + PAGE_SIZE >= rows.length;
      jump.textContent = `${heading.textContent}: ${number(rows.length)}`;
    }

    function turn(step) {
      page += step;
      render();
      heading.focus(); // back to the top of the section; its description says which records
    }

    previous.addEventListener("click", () => turn(-1));
    next.addEventListener("click", () => turn(1));
    root.hidden = false;

    return {
      all,
      show(selected) {
        rows = selected;
        page = 0;
        render();
      },
    };
  }

  // NaN, which is in no range, for a date that is not stated or not readable.
  const year = (date) => (typeof date === "string" ? Number(date.slice(0, 4)) : NaN);

  // The tests a row must pass, one per filter in use. The study type checkbox is separate.
  function activeFilters() {
    const tests = [];
    const { rule, registry, type, lag } = controls;
    if (rule.value) {
      const wanted = data.rules.findIndex((r) => r.rule === rule.value);
      tests.push((row) => row[field.rules].includes(wanted));
    }
    if (registry.value) {
      const wanted = data.registries.findIndex((r) => r.registry === registry.value);
      tests.push((row) => row[field.registry] === wanted);
    }
    if (type.value) {
      const wanted = data.study_types.indexOf(type.value === NOT_STATED ? null : type.value);
      tests.push((row) => row[field.study_type] === wanted);
    }
    if (lag.value) {
      // The rule stated beside the filter: the smallest lag in days the published dates
      // allow. It is above 0 exactly when the lag at the shared precision is, so "more
      // than 0" holds every Retrospective Registration.
      const days = Number(lag.value);
      tests.push((row) => row[field.lag_min_days] !== null && row[field.lag_min_days] > days);
    }
    for (const [name, position] of [
      ["start", field.start_date],
      ["registered", field.registration_date],
    ]) {
      const from = controls[`${name}_from`].value;
      const to = controls[`${name}_to`].value;
      if (from) tests.push((row) => year(row[position]) >= Number(from));
      if (to) tests.push((row) => year(row[position]) <= Number(to));
    }
    return tests;
  }

  // Rows arrive ordered by registry and ID, and sorting is stable, so that order breaks ties.
  function sorter() {
    const lag = field.lag_min_days;
    const byLag = (sign) => (a, b) => {
      if (a[lag] === null || b[lag] === null) return (a[lag] === null) - (b[lag] === null);
      return sign * (a[lag] - b[lag]);
    };
    return {
      lag_longest: byLag(-1),
      lag_shortest: byLag(1),
      flags: (a, b) => b[field.rules].length - a[field.rules].length,
    }[controls.sort.value];
  }

  function apply() {
    const tests = activeFilters();
    const compare = sorter();
    const interventional = data.study_types.indexOf(INTERVENTIONAL);
    const allTypes = controls.all_types.checked;
    let listed = 0;
    let hiddenByType = 0; // pass every filter but the checkbox
    for (const section of sections) {
      const rows = [];
      for (const row of section.all) {
        if (!tests.every((test) => test(row))) continue;
        if (allTypes || row[field.study_type] === interventional) rows.push(row);
        else hiddenByType += 1;
      }
      if (compare) rows.sort(compare);
      section.show(rows);
      listed += rows.length;
    }
    const total = data.rows.length;
    const hidden = total - listed;
    let text = `${number(listed)} of ${number(total)} records listed`;
    if (hidden) text += `, ${number(hidden)} hidden by the filters`;
    if (hiddenByType) {
      text += `. Of those hidden, ${number(hiddenByType)} would be listed with the study type box ticked`;
    }
    byId("list-summary").textContent = `${text}.`;
  }

  // Asking for a study type the checkbox hides is asking for the checkbox too.
  function includeChosenType() {
    if (controls.type.value && controls.type.value !== INTERVENTIONAL) controls.all_types.checked = true;
  }

  const named = () => [...controls].filter((control) => control.name);

  // Returns the filters in the URL that this page cannot apply, as written.
  function readUrl() {
    const query = new URLSearchParams(location.search);
    const ignored = [];
    for (const control of named()) {
      const wanted = query.get(control.name);
      if (!wanted) continue;
      if (control.type === "checkbox") control.checked = wanted === control.value;
      else control.value = wanted;
      const applied = control.type === "checkbox" ? control.checked : control.value === wanted;
      if (applied && control.checkValidity()) continue;
      if (control.type !== "checkbox") control.value = "";
      ignored.push(`${control.name}=${wanted}`);
    }
    includeChosenType();
    return ignored;
  }

  function writeUrl() {
    const query = new URLSearchParams();
    for (const control of named()) {
      const value = control.type === "checkbox" && !control.checked ? "" : control.value;
      if (value) query.set(control.name, value);
    }
    const text = query.toString();
    history.replaceState(null, "", (text ? `?${text}` : location.pathname) + location.hash);
  }

  function addOptions(select, options) {
    for (const [value, name] of options) select.append(new Option(name, value));
  }

  function changed() {
    byId("list-message").textContent = "";
    writeUrl();
    apply();
  }

  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("change", (event) => {
    if (!event.target.reportValidity()) return;
    if (event.target === controls.type) includeChosenType();
    if (event.target === controls.all_types && !controls.all_types.checked) {
      if (controls.type.value !== INTERVENTIONAL) controls.type.value = "";
    }
    changed();
  });
  byId("list-clear").addEventListener("click", () => {
    form.reset();
    changed();
  });

  function start(loaded) {
    data = loaded;
    field = Object.fromEntries(data.fields.map((name, i) => [name, i]));
    addOptions(controls.rule, data.rules.map((r) => [r.rule, r.name]));
    addOptions(controls.registry, data.registries.map((r) => [r.registry, r.name]));
    addOptions(controls.type, data.study_types.map((t) => [t ?? NOT_STATED, t ?? "not stated"]));
    form.reset(); // drop values the browser kept from an earlier visit: the URL decides
    const ignored = readUrl();
    sections = data.sections.map((name, i) =>
      listSection(name, data.rows.filter((row) => row[field.section] === i)),
    );
    apply();
    form.hidden = false;
    byId("list-jump").hidden = false;
    byId("list-message").textContent = ignored.length
      ? `This link has filters that do not fit this snapshot, so they are not applied: ${ignored.join(", ")}.`
      : "";
    // The target of a link such as #list-pre_mandate was hidden until now.
    if (/^#list-\w+$/.test(location.hash)) byId(location.hash.slice(1))?.scrollIntoView();
  }

  byId("list-message").textContent = "Loading the list.";
  fetchJson("data/list.json").then(start).catch(() => {
    byId("list-message").textContent = "The list could not be loaded. Reload the page to try again.";
  });
})();
