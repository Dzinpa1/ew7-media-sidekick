/* The list follows the bulletin. Slide selection and slide edits never feed it. */
globalThis.createScripturePrep = function createScripturePrep(copyText) {
  const id = name => document.getElementById("prep-" + name);
  const card = document.getElementById("scripture-prep");
  const live = id("live-view");
  const editor = id("editor");
  const filter = id("filter");
  const unique = id("unique");
  const list = id("list");
  const reader = id("reader");
  const cache = new Map();
  let raw = "";
  let sheet = null;
  let rows = [];
  let active = 0;
  let generation = 0;
  let passageVersion = 0;
  let adding = false;
  let saving = false;

  const selected = () => sheet?.entries[active];
  const describe = item => item.source + (item.page ? " · Page " + item.page : "");
  const plural = (n, label) => n + " " + label + (n === 1 ? "" : "s");
  function node(tag, text, className) {
    const n = document.createElement(tag);
    n.textContent = text;
    if (className) n.className = className;
    return n;
  }

  async function request(body, suffix = "") {
    let response;
    try {
      response = await fetch("/api/slides/scriptures" + suffix, {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body),
      });
    } catch {
      throw new Error("Cannot reach the booth PC. Check the connection and refresh.");
    }
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the reference and try again.");
    return data;
  }

  function expand(open) {
    id("toggle").setAttribute("aria-expanded", String(open));
    id("toggle").textContent = open ? "Hide list" : "Prepare";
    id("work").hidden = !open;
    if (open && sheet) render();
  }

  function clear() {
    generation++;
    passageVersion++;
    if (editor.open) editor.close();
    if (live.open) live.close();
    liveDock();
    saving = false;
    sheet = null;
    raw = "";
    rows = [];
    active = 0;
    card.hidden = true;
    document.getElementById("kjv-results").hidden = true;
    expand(false);
    id("error").hidden = true;
    list.replaceChildren();
    id("verses").replaceChildren();
    unique.checked = false;
    filter.replaceChildren();
    id("status").textContent = "";
    cache.clear();
  }

  function fail(message) {
    id("error").hidden = false;
    id("error").textContent = message;
    if (live.open) id("status").textContent = message;
    if (editor.open) id("edit-error").textContent = message;
  }

  async function scan(text, open = false) {
    clear();
    const version = generation;
    raw = text;
    card.hidden = false;
    id("total").textContent = "Finding references…";
    id("live").disabled = id("toggle").disabled = true;
    id("progress").value = 0;
    try {
      const result = await request({raw_text:text});
      if (version !== generation) return;
      sheet = result;
      id("toggle").disabled = false;
      expand(open);
      if (!open) render();
    } catch (error) {
      if (version === generation) {
        id("total").textContent = "Choose Find scriptures to try again.";
        fail(error.message);
      }
    }
  }

  async function save(action, extra = {}) {
    if (saving || !sheet) return;
    const version = generation;
    saving = true;
    id("error").hidden = true;
    id("edit-error").textContent = "";
    const index = active;
    const old = sheet;
    try {
      const data = await request({raw_text:raw, action, revision:old.revision, index, ...extra});
      if (version !== generation) return;
      if (editor.open) editor.close();
      sheet = data;
      if (action === "add") {
        filter.value = "";
        unique.checked = false;
        active = sheet.entries.length - 1;
      } else if (action === "edit") {
        active = index;
        unique.checked = false;
      }
      render();
      if (action === "mark" && extra.prepared && active === index) {
        const after = rows.indexOf(index) + 1;
        const next = rows.slice(after).concat(rows.slice(0, after)).find(i => !sheet.entries[i].prepared);
        if (next !== undefined) select(next);
      }
      id("status").textContent = action === "mark" && extra.prepared
        ? old.entries[index].reference + " marked prepared." : "Checklist saved.";
    } catch (error) {
      if (version === generation) fail(error.message);
    } finally {
      if (version === generation) saving = false;
    }
  }

  async function copy(item) {
    const version = passageVersion;
    const ok = await copyText(item.reference);
    if (version !== passageVersion) return;
    const status = id("status");
    status.replaceChildren();
    if (ok) {
      status.textContent = "Copied " + item.reference + ". Paste into EasyWorship.";
    } else {
      const field = node("input", "", "input");
      field.readOnly = true;
      field.value = item.reference;
      field.setAttribute("aria-label", "Reference to copy");
      status.append("Copy the selected reference manually.", field);
      field.select();
    }
  }

  async function preview(item, version) {
    const verses = id("verses");
    verses.scrollTop = 0;
    verses.textContent = item.valid ? "Opening KJV…" : "Edit this reference to check the passage.";
    if (!item.valid) return;
    try {
      const ref = item.reference;
      const result = cache.get(ref) || await request({reference:ref}, "/lookup");
      if (version !== passageVersion) return;
      if (!result.valid) throw new Error(result.note);
      cache.set(ref, result);
      verses.replaceChildren();
      for (const [number, text] of result.verses) {
        const p = document.createElement("p");
        p.append(node("strong", number), " ", text);
        verses.append(p);
      }
    } catch (error) {
      if (version === passageVersion) verses.textContent = error.message;
    }
  }

  function select(index) {
    if (!rows.includes(index)) return;
    active = index;
    const item = selected();
    const pos = rows.indexOf(index);
    const version = ++passageVersion;
    id("position").textContent = "Passage " + (pos + 1) + " of " + rows.length;
    id("prev").disabled = !pos;
    id("next").disabled = pos === rows.length - 1;
    id("jump").value = String(index);
    id("reference").textContent = item.reference;
    id("origin").textContent = [describe(item), item.valid && plural(item.count, "verse"),
      item.repeats > 1 && "Appears " + item.repeats + " times",
      item.original && item.original !== item.reference && "Edited from " + item.original].filter(Boolean).join(" · ");
    id("note").hidden = !item.note;
    id("note").textContent = item.note;
    id("mark").textContent = item.prepared ? "Undo prepared" : "Mark prepared";
    id("mark").disabled = id("copy").disabled = !item.valid;
    id("status").textContent = "";
    for (const button of list.querySelectorAll("[data-index]")) {
      const current = button.dataset.index === String(index);
      button.setAttribute("aria-pressed", String(current));
      if (current && !live.open) {
        const bounds = list.getBoundingClientRect();
        const rect = button.getBoundingClientRect();
        if (rect.top < bounds.top || rect.bottom > bounds.bottom) {
          list.scrollTop += rect.top - bounds.top - 36;
        }
      }
    }
    void preview(item, version);
  }

  function render() {
    const entries = sheet.entries;
    const previous = filter.value;
    const sources = Array.from(new Set(entries.map(e => e.source)));
    filter.replaceChildren(new Option("All sources", ""));
    for (const source of sources) filter.add(new Option(source, source));
    if (sources.includes(previous)) filter.value = previous;
    rows = [];
    const seen = new Set();
    entries.forEach((item, i) => {
      if (filter.value && item.source !== filter.value) return;
      if (unique.checked && seen.has(item.reference)) return;
      rows.push(i);
      seen.add(item.reference);
    });
    id("live").disabled = !rows.length;
    id("reset").disabled = !sheet.prepared;
    id("progress").max = Math.max(1, sheet.unique);
    id("progress").value = sheet.prepared;
    id("total").textContent = plural(entries.length, "reference") + " · " + sheet.unique +
      " unique · " + sheet.prepared + " prepared";
    if (id("work").hidden && !live.open) return;
    const count = rows.reduce((n, i) => n + entries[i].count, 0);
    id("count").textContent = rows.length ? plural(rows.length, "passage") + " · " + plural(count, "verse") +
      (unique.checked ? " · First occurrence shown" : " · Bulletin order") : "No references found. Add a passage to begin.";
    reader.hidden = !rows.length;
    list.replaceChildren();
    id("jump").replaceChildren();
    let source = "";
    for (const [position, i] of rows.entries()) {
      const item = entries[i];
      if (source !== item.source) {
        source = item.source;
        list.append(node("h4", source));
      }
      const row = node("div", "", "prep-row");
      const button = node("button", "");
      button.type = "button";
      button.dataset.index = String(i);
      const mark = node("span", item.prepared ? "" : item.note ? "!" : String(position + 1),
        item.prepared ? "ready" : item.note ? "attention" : "");
      mark.setAttribute("aria-hidden", "true");
      button.append(mark, item.reference);
      button.setAttribute("aria-description", [item.prepared ? "Prepared" : "Pending", item.note].join(" "));
      if (item.repeats > 1) button.append(node("small", "×" + item.repeats));
      button.onclick = () => select(i);
      const quick = node("button", "Copy", "prep-quick");
      quick.type = "button";
      quick.disabled = !item.valid;
      quick.setAttribute("aria-label", "Copy " + item.reference);
      quick.onclick = () => { select(i); void copy(item); };
      row.append(button, quick);
      list.append(row);
      id("jump").add(new Option(item.reference + " · " + item.source, String(i)));
    }
    if (rows.length) select(rows.includes(active) ? active : rows[0]);
    else passageVersion++;
  }

  function editNew(isNew) {
    adding = isNew;
    id("editor-heading").textContent = adding ? "Add reference" : "Edit reference";
    id("input").value = adding ? "" : selected().reference;
    id("edit-error").textContent = "";
    id("remove").hidden = adding;
    editor.showModal();
    id("input").select();
  }

  function liveDock() {
    id("dock").append(reader);
    id("jump").hidden = true;
    id("edit").hidden = false;
  }

  id("toggle").onclick = () => expand(id("work").hidden);
  filter.onchange = unique.onchange = render;
  id("prev").onclick = () => select(rows[rows.indexOf(active)-1]);
  id("next").onclick = () => select(rows[rows.indexOf(active)+1]);
  id("jump").onchange = () => select(Number(id("jump").value));
  id("copy").onclick = () => copy(selected());
  id("mark").onclick = () => save("mark", {prepared:!selected().prepared});
  id("add").onclick = () => editNew(true);
  id("edit").onclick = () => editNew(false);
  id("cancel").onclick = () => editor.close();
  id("remove").onclick = () => {
    if (globalThis.confirm("Remove this occurrence from the saved checklist?")) void save("remove");
  };
  id("form").onsubmit = event => {
    event.preventDefault();
    void save(adding ? "add" : "edit", {reference:id("input").value.trim()});
  };
  id("refresh").onclick = () => scan(raw, true);
  id("reset").onclick = () => {
    if (globalThis.confirm("Clear all prepared marks for this bulletin? Reference edits stay saved.")) void save("reset");
  };
  id("live").onclick = () => {
    id("jump").hidden = false;
    id("edit").hidden = true;
    document.getElementById("live-content").append(reader);
    live.showModal();
    render();
    id("copy").focus();
  };
  id("close").onclick = () => live.close();
  live.onclose = liveDock;
  live.onkeydown = event => {
    if (event.target.matches("select,input") || event.ctrlKey || event.altKey || event.metaKey) return;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      id(event.key === "ArrowLeft" ? "prev" : "next").click();
    }
  };

  return {card, scan, clear, selection() {
    return sheet && !saving && rows.length ? {raw, sheet, rows:[...rows], active} : null;
  }, sourceChanged(text) { if (text !== raw) clear(); }};
};
