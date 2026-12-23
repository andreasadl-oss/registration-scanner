"use strict";

// The page of a record, relative to the site root. Same rule as paths.py.
function recordPath(registry, id) {
  const slug = (text) =>
    text.replace(/[^A-Za-z0-9_-]/gu, (c) => `~${c.codePointAt(0).toString(16)}~`);
  return `records/${slug(registry)}/${slug(id)}.html`;
}

// The EudraCT and NCT numbers in free text, in canonical form. Same rules as
// referenced_ids in linker.py: a CTIS number (one more "-NN") is not a EudraCT number.
function referencedIds(text) {
  const plain = text.replace(/[\u2010-\u2015\u2212]/g, "-");
  const eudract = plain.match(/(?<![\d-])(?:19|20)\d{2}-\d{6}-\d{2}(?!-?\d)/g) ?? [];
  const nct = plain.match(/\bNCT\d{8}\b/gi) ?? [];
  return [...new Set([...eudract, ...nct.map((id) => id.toUpperCase())])];
}

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

// Registry text is untrusted: only ever set as text, never as HTML.
function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function recordLink(registry, id) {
  const link = element("a", id);
  link.href = recordPath(registry, id);
  return link;
}
