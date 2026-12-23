"use strict";

(() => {
  const form = document.getElementById("lookup");
  const result = document.getElementById("lookup-result");

  // Same normalisation and hash as lookup.py.
  const normalise = (id) =>
    id.replace(/\s+/g, "").replace(/[\u2010-\u2015\u2212]/g, "-").toUpperCase();

  function shard(normalised) {
    let h = 0x811c9dc5;
    for (const byte of new TextEncoder().encode(normalised)) h = Math.imul(h ^ byte, 0x01000193);
    return (h & 0xff).toString(16).padStart(2, "0");
  }

  async function lookUp(typed) {
    const wanted = normalise(typed);
    if (!wanted) return;
    const registries = await fetchJson(`lookup/${shard(wanted)}.json`);
    const pages = [];
    let inSnapshot = false;
    for (const [registry, ids] of Object.entries(registries)) {
      const matches = (id) => normalise(id) === wanted;
      for (const id of ids.page.filter(matches)) pages.push([registry, id]);
      inSnapshot ||= ids.no_flag.some(matches);
    }
    if (pages.length === 1) {
      result.textContent = `Opening ${wanted}.`;
      location.assign(recordPath(...pages[0]));
    } else if (pages.length) {
      result.replaceChildren("Found in more than one registry:");
      for (const page of pages) result.append(" ", recordLink(...page));
    } else if (inSnapshot) {
      result.textContent = `${wanted} is in this snapshot. No Flag was raised on it.`;
    } else {
      result.textContent = `${wanted} is not in this snapshot, so it was not checked.`;
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    lookUp(form.elements.id.value).catch(() => {
      result.textContent = "The lookup index could not be loaded. Try again.";
    });
  });
})();
