/* All presentation workflows share the same conflict choices and file actions. */
globalThis.createExports = function createExports() {
  const base = "/api/slides/exports";
  const el = id => document.getElementById(id);
  const history = el("history-dialog"), list = el("history-list"), more = el("history-more");
  const query = el("history-query"), day = el("history-day"), count = el("history-count");
  const conflict = el("export-conflict"), copy = el("export-copy"), name = el("copy-name");
  const node = (tag, text, cls = "") => {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = cls;
    return element;
  };
  let revision = 0, timer;
  async function request(url, data, download = false) {
    let response;
    try {
      response = await fetch(url, data === undefined ? {} : {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data),
      });
    } catch {
      throw new Error("Connection lost. Check Service history before trying again.");
    }
    if (download && response.ok) return response.blob();
    const result = await response.json().catch(() => null);
    if (!response.ok || !result) {
      throw new Error(typeof result?.detail === "string" ? result.detail :
        "Check the connection and Service history before trying again.");
    }
    return result;
  }
  async function save(url, payload) {
    // Freeze the selection while the operator decides. Closing the dialog sends nothing.
    const snapshot = structuredClone(payload);
    const result = await request(url, {...snapshot, on_conflict:"ask"});
    if (!result.conflict) return result;
    const {filenames, confirmation} = result.conflict;
    el("conflict-files").replaceChildren(...filenames.map(file => node("li", file)));
    el("conflict-replace").hidden = !confirmation;
    el("conflict-warning").textContent = confirmation
      ? "Replace overwrites the listed files, including any edits made in PowerPoint. This cannot be undone."
      : "To replace files, use the booth PC and close any open presentations first.";
    conflict.returnValue = "cancel";
    conflict.showModal();
    el("conflict-files").scrollTop = 0;
    await new Promise(resolve => conflict.addEventListener("close", resolve, {once:true}));
    const choice = conflict.returnValue;
    if (choice !== "version" && choice !== "replace") return null;
    return request(url, {...snapshot, on_conflict:choice, confirmation});
  }

  function saveAs(file, message) {
    const form = el("copy-form");
    name.value = file.filename.slice(0,-5);
    el("copy-error").textContent = "";
    copy.showModal();
    name.select();
    form.onsubmit = async event => {
      event.preventDefault();
      if (form.inert) return;
      form.inert = true;
      el("copy-error").textContent = "";
      try {
        const result = await save(base + "/" + file.id + "/copy", {name:name.value.trim()});
        if (!result) return;
        copy.close();
        message.textContent = "Saved “" + result.files[0].filename + "” in Service history.";
        if (history.open) {
          query.value = day.value = "";
          await refresh();
          list.querySelector("button")?.focus();
        }
      } catch (error) {
        el("copy-error").textContent = error.message;
      } finally {
        form.inert = false;
        if (copy.open) name.focus();
      }
    };
  }
  el("copy-cancel").onclick = () => copy.close();
  copy.oncancel = event => { if (el("copy-form").inert) event.preventDefault(); };

  function row(file, desktop) {
    const url = base + "/" + file.id;
    const item = node("div", "", "export-row");
    const actions = node("div", "", "export-actions");
    const message = node("span", "");
    message.setAttribute("role","status");
    const info = [];
    if (file.day) info.push(new Date(file.day+"T12:00:00").toLocaleDateString("en-GB",
      {day:"numeric", month:"short", year:"numeric"}));
    if (file.service) info.push(file.service);
    const version = / \((\d+)\)\.pptx$/i.exec(file.filename);
    const stem = file.filename.replace(/( \(\d+\))?\.pptx$/i, "");
    const passage = /_KJV_\d+_(.+)$/.exec(stem);
    const label = passage ? "KJV · " + passage[1] :
      stem.endsWith("_KJV_Scriptures") ? "KJV scriptures" :
      stem.endsWith("_Prayer_Points") ? "Prayer points" :
      stem.endsWith("_Confessions") ? "Confessions" :
      stem.endsWith("_Bulletin") ? "Bulletin" :
      stem.endsWith("_Sermon") ? "Sermon" :
      stem.endsWith("_Slides") ? "Service slides" : "";
    const heading = node("div","","export-heading");
    if (label) heading.append(node("span",label,"export-kind"));
    heading.append(node("strong",label && file.theme ? file.theme : stem.replaceAll("_"," ")));
    if (version) heading.append(node("span","Version " + version[1],"export-version"));
    if (!label && file.theme && file.theme !== stem) info.push(file.theme);
    if (file.slide_count) info.push(file.slide_count + (file.slide_count === 1 ? " slide" : " slides"));
    if (file.size) info.push(Math.ceil(file.size / 1024).toLocaleString() + " KB");
    item.append(heading, node("span",info.join(" · "),"export-meta"),
      node("span",file.filename,"export-name"), actions, message);
    const action = (label, task) => {
      const button = node("button",label,"btn btn-sm btn-secondary");
      button.type = "button";
      button.setAttribute("aria-label", label + " · " + file.filename);
      button.onclick = async () => {
        message.textContent = "";
        message.className = "";
        button.disabled = true;
        try { await task(); }
        catch (error) { message.className = "export-error"; message.textContent = error.message; }
        finally { button.disabled = false; }
      };
      actions.append(button);
    };
    if (desktop) {
      action("Open PowerPoint", () => request(url + "/open?target=powerpoint", {}));
      action("Open folder", () => request(url + "/open?target=folder", {}));
    }
    action("Download", async () => {
      const blob = await request(url + "/download", undefined, true);
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = file.filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    });
    action("Save As", () => saveAs(file, message));
    return item;
  }
  function render(box, result, label = "") {
    const n = result.files.length;
    const heading = (label ? label + " · " : "") + n + (n === 1 ? " presentation saved" : " presentations saved");
    box.replaceChildren(node("strong",heading), ...result.files.map(file => row(file,result.desktop)));
    for (const warning of result.warnings) box.append(node("div",warning,"has-warnings"));
  }
  async function refresh(append = false) {
    clearTimeout(timer);
    const version = ++revision;
    const offset = append ? list.childElementCount : 0;
    more.hidden = true;
    count.textContent = "Finding presentations…";
    if (!append) {
      list.replaceChildren();
      el("history-scroll").scrollTop = 0;
    }
    const params = new URLSearchParams({q:query.value.trim(), day:day.value, offset:String(offset)});
    try {
      const result = await request(base + "?" + params);
      if (version !== revision) return;
      const total = result.total;
      count.textContent = total ? total + (total === 1 ? " presentation" : " presentations") + " · Newest first"
        : query.value || day.value ? "No matches. Try a different date or clear the search." :
          "No presentations yet. Build a PowerPoint to see it here.";
      list.append(...result.files.map(file => row(file,result.desktop)));
      more.hidden = list.childElementCount >= total || !result.files.length;
      if (append) list.children[offset]?.querySelector("button")?.focus();
    } catch (error) {
      if (version === revision) count.textContent = error.message;
    }
  }
  query.oninput = () => {
    revision++;
    clearTimeout(timer);
    more.hidden = true;
    timer = setTimeout(refresh, 180);
  };
  day.onchange = () => refresh();
  more.onclick = () => refresh(true);
  el("history-refresh").onclick = () => refresh();
  el("history-clear").onclick = () => {
    query.value = day.value = "";
    query.focus();
    refresh();
  };
  el("history-open").onclick = () => { history.showModal(); refresh(); };
  history.onclose = () => { revision++; clearTimeout(timer); };
  return {save, render};
};
