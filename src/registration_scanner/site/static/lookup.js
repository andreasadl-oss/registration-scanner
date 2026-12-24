"use strict";

(() => {
  const form = document.getElementById("lookup");
  const result = document.getElementById("lookup-result");

  // Same normalisation and hash as lookup.py.
  const normalise = (id) =>
    withoutCtisVersion(id.replace(/\s+/g, "").replace(/[\u2010-\u2015\u2212]/g, "-").toUpperCase());

  function shard(normalised) {
    let h = 0x811c9dc5;
    for (const byte of new TextEncoder().encode(normalised)) h = Math.imul(h ^ byte, 0x01000193);
    return (h & 0xff).toString(16).padStart(2, "0");
  }

  // Where the snapshot has the ID: records with a page, and whether any is without a Flag.
  async function find(id) {
    const wanted = normalise(id);
    const registries = await fetchJson(`lookup/${shard(wanted)}.json`);
    const matches = (listed) => normalise(listed) === wanted;
    const pages = [];
    let noFlag = false;
    for (const [registry, ids] of Object.entries(registries)) {
      for (const match of ids.page.filter(matches)) pages.push([registry, match]);
      noFlag ||= ids.no_flag.some(matches);
    }
    return { id: wanted, pages, noFlag };
  }

  function answer({ id, pages, noFlag }, recognised) {
    const line = element("span");
    if (pages.length) {
      line.append("Found: ");
      for (const page of pages) line.append(recordLink(...page), " ");
    } else if (noFlag) {
      line.append(`${id} is in this snapshot. This site shows no Flag on it. `);
    } else if (recognised) {
      line.append(`${id} is not in this snapshot, so it was not checked. `);
    } else {
      // It may still name a record in a form this page does not read, so don't say it was not checked.
      line.append(
        `No record in this snapshot has the ID “${id}”. Enter an ID in the form its registry uses, such as NCT01234567 or 2016-000001-11. `,
      );
    }
    return line;
  }

  async function lookUp(typed) {
    if (!typed.trim()) return;
    // IDs typed with stray spaces inside, and IDs in a form not read here, are compared whole.
    let ids = referencedIds(typed);
    if (!ids.length) ids = referencedIds(normalise(typed));
    const recognised = ids.length > 0;
    const found = await Promise.all((recognised ? ids : [typed]).map(find));
    if (found.length === 1 && found[0].pages.length === 1) {
      result.textContent = `Opening ${found[0].id}.`;
      location.assign(recordPath(...found[0].pages[0]));
    } else {
      result.replaceChildren(...found.map((one) => answer(one, recognised)));
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    lookUp(form.elements.id.value).catch(() => {
      result.textContent = "The lookup index could not be loaded. Try again.";
    });
  });
})();
