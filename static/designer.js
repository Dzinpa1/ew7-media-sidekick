/* The server supplies template shapes in points. Changes stay local until Apply or Export. */
globalThis.createSlideDesigner = function createSlideDesigner(toast) {
  const id = suffix => document.getElementById("ds-" + suffix);
  const studio = id("studio"), picker = id("pick"), stage = id("stage");
  const strip = id("strip"), tools = id("tools"), naming = id("naming");
  const route = "/api/slides/designer/";
  const emphasis = ["bold", "italic", "underline"];
  const fonts = ["Tahoma", "Arial", "Calibri", "Aptos", "Georgia", "Verdana",
    "Segoe UI", "Times New Roman", "Trebuchet MS"];
  const builtins = [
    {name:"Original template", design:{}},
    {name:"Midnight", design:{color:"#ffffff", background:"#102344", font:"Segoe UI", bold:true}},
    {name:"Warm paper", design:{color:"#281f1d", background:"#fff4d9", font:"Georgia"}},
    {name:"High contrast", design:{color:"#ffffff", background:"#000000", font:"Arial", bold:true}},
  ];
  let presets = [], pages, labels, width, height, styles, initial, current, global;
  let undo, redo, busy, generation = 0, applied, scriptures, choices, selection, source;
  let pictures, fit = [], fileKind;
  const node = (tag, text = "", cls = "") => {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    return el;
  };
  const px = n => n + "px";
  const clean = style => Object.fromEntries(Object.entries(style || {}).filter(([,v]) => v != null));
  const pressed = (el, on) => el.setAttribute("aria-pressed", String(on));
  const endpoint = async (url, data) => {
    const body = data instanceof FormData ? {method:"POST", body:data} : data === undefined ? {} :
      {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)};
    let response;
    try { response = await fetch(route + url, body); }
    catch { throw new Error("Check the connection to the booth PC and try again."); }
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Check your selection and try again.");
    return result;
  };
  function status(text = "", warning = false) {
    id("status").textContent = text;
    id("status").classList.toggle("warn", warning);
  }
  function setBusy(value) {
    busy = value;
    tools.inert = value;
    id("finish").disabled = value || !pages;
    id("undo").disabled = value || !undo.length;
    id("redo").disabled = value || !redo.length;
  }

  // Each distinct image decodes once per session. Only local raster content is painted.
  function picture(key, kind) {
    if (!pictures.has(key)) {
      pictures.set(key, (async () => {
        const response = await fetch(route + "images/" + kind + "/" + key);
        if (!response.ok) throw new Error("An image is missing. Choose it again or restore the template.");
        return createImageBitmap(await response.blob());
      })());
    }
    return pictures.get(key);
  }
  function paint(container, key, kind, bounds, mini) {
    const [x,y,w,h] = bounds;
    const canvas = node("canvas");
    canvas.width = Math.max(1, Math.min(mini ? 240 : 2000, Math.ceil(w * (mini ? .17 : 1.55))));
    canvas.height = Math.max(1, Math.min(mini ? 180 : 1400, Math.ceil(h * (mini ? .17 : 1.55))));
    Object.assign(canvas.style,{left:px(x),top:px(y),width:px(w),height:px(h)});
    container.append(canvas);
    picture(key, kind).then(image => {
      if (canvas.isConnected) canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    }).catch(error => { if (canvas.isConnected) status(error.message, true); });
  }
  function draw(host, index, mini) {
    const page = pages[index], d = styles[index];
    const paper = node("div", "", "ds-page");
    Object.assign(paper.style, {width:px(width), height:px(height)});
    const background = d.background || page.background;
    if (background.startsWith("#")) paper.style.backgroundColor = background;
    else {
      const [l,t,r,b] = d.background ? [0,0,0,0] : page.crop;
      paint(paper, background, "background", [l*width,t*height,(1-l-r)*width,(1-t-b)*height], mini);
    }
    for (const box of page.boxes) {
      const el = node("div", "", "ds-box");
      Object.assign(el.style,{left:px(box.x),top:px(box.y),width:px(box.w),height:px(box.h)});
      if (box.fill) el.style.background = box.fill;
      else {
        el.style.padding = box.insets.map(px).join(" ");
        if (box.stroke) el.style.outline = "0.75px solid " + box.stroke;
        if (box.center) el.style.justifyContent = "center";
        for (const original of box.lines) {
          const line = {...original,...d};
          const p = node("div", line.text);
          Object.assign(p.style, {
            fontFamily:'"' + line.font.replace(/[^a-z0-9 -]/gi, "") + '", Arial, sans-serif',
            fontSize:px(line.size), color:line.color, fontWeight:line.bold ? "700" : "400",
            fontStyle:line.italic ? "italic" : "normal", textDecoration:line.underline ? "underline" : "none",
            textAlign:line.align, lineHeight:String(line.spacing * 1.12),
            paddingTop:px(line.before), paddingBottom:px(line.after),
          });
          el.append(p);
        }
      }
      paper.append(el);
    }
    if (d.logo) {
      const edge = height*(d.scale || 10)/100, pad = height*.025;
      const corner = d.corner || "top-right";
      paint(paper, d.logo, "logo", [corner.endsWith("left") ? pad : width-pad-edge,
        corner.startsWith("top") ? pad : height-pad-edge, edge, edge], mini);
    }
    host.replaceChildren(paper);
    resize(host);
  }
  function resize(host) {
    const paper = host.firstElementChild;
    if (!paper) return;
    const ratio = Math.min(host.clientWidth / width, host.clientHeight / height);
    const x = (host.clientWidth-width*ratio)/2, y = (host.clientHeight-height*ratio)/2;
    paper.style.transform = "translate(" + px(x) + "," + px(y) + ") scale(" + ratio + ")";
  }
  new ResizeObserver(() => {
    if (!pages || !studio.open) return;
    resize(id("paper"));
    strip.querySelectorAll(".ds-mini").forEach(resize);
  }).observe(id("frame"));

  function assess(host, index) {
    const reasons = new Set();
    const logo = styles[index].logo && host.querySelector("canvas:last-child");
    const bounds = logo?.getBoundingClientRect();
    for (const box of host.querySelectorAll(".ds-box")) {
      if (!box.childElementCount) continue;
      let total = 0;
      for (const line of box.children) {
        total += line.offsetHeight;
        if (bounds) {
          const range = document.createRange();
          range.selectNodeContents(line);
          for (const rect of range.getClientRects()) {
            if (rect.right > bounds.left && rect.left < bounds.right && rect.top < bounds.bottom && rect.bottom > bounds.top)
              reasons.add("Logo overlaps text");
          }
        }
      }
      if (total > box.clientHeight + 3 || box.scrollWidth > box.clientWidth + 2 ||
          box.offsetTop + box.offsetHeight > height + 2) reasons.add("Text may overflow");
    }
    const d = styles[index];
    if (d.background?.startsWith("#")) {
      const lum = hex => hex.slice(1).match(/../g).map(n => parseInt(n,16)/255)
        .map(v => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4)
        .reduce((v,n,i) => v + n*[.2126,.7152,.0722][i], .05);
      const bg = lum(d.background);
      for (const box of pages[index].boxes) for (const l of box.lines || []) {
        const fg = lum(d.color || l.color);
        if (Math.max(fg,bg) / Math.min(fg,bg) < 3) reasons.add("Low contrast");
      }
    }
    return [...reasons].join(" · ");
  }
  function checkFit() {
    fit = [...strip.children].map((button, i) => assess(button, i));
    strip.querySelectorAll("button").forEach((button, i) => {
      button.classList.toggle("warn", !!fit[i]);
      button.lastElementChild.textContent = String(i + 1) + (fit[i] ? " !" : "");
      button.querySelector(".ds-accessible").textContent = "Slide "+(i+1)+" · "+labels[i]+(fit[i] ? " · "+fit[i] : "");
      button.title = labels[i] + (fit[i] ? " · " + fit[i] : "");
    });
    const count = fit.filter(Boolean).length;
    id("fit").textContent = fit[current] || "Preview · " + (Math.abs(width/height - 16/9) < .01 ? "16:9" : "Custom size");
    id("fit").classList.toggle("warn", !!fit[current]);
    id("jump").hidden = !count;
    id("jump").textContent = "Check " + count + (count === 1 ? " slide" : " slides");
  }
  function render(all = false) {
    const main = pages[current].boxes.flatMap(b => b.lines || []).sort((a,b) => b.size-a.size)[0] || {};
    const appearance = {...main,...styles[current]};
    for (const key of emphasis) pressed(id(key), !!appearance[key]);
    for (const el of id("align").children) pressed(el, el.dataset.align === appearance.align);
    id("font").value = styles[current].font || "";
    id("size").value = styles[current].size || "";
    id("size").placeholder = String(Math.round(main.size || 0));
    id("color").value = appearance.color || "#ffffff";
    id("bg").value = appearance.background?.startsWith("#") ? appearance.background : "#101623";
    id("spacing").value = [...id("spacing").options].find(o => +o.value === appearance.spacing && styles[current].spacing)?.value || "";
    id("placement").hidden = id("no-logo").hidden = !appearance.logo;
    id("add-logo").textContent = appearance.logo ? "Change logo" : "Add logo";
    id("corner").value = appearance.corner || "top-right";
    id("scale").value = appearance.scale || 10;
    id("prev").disabled = current === 0;
    id("next").disabled = current === pages.length-1;
    id("num").textContent = (current+1) + " / " + pages.length;
    id("label").textContent = labels[current];
    draw(id("paper"), current, false);
    [...strip.children].forEach((button,i) => {
      pressed(button, current === i);
      if (all || current === i) draw(button.firstElementChild, i, true);
    });
    if (!stage.classList.contains("expanded")) checkFit();
    setBusy(busy);
    if (stage.classList.contains("expanded")) tools.inert = true;
  }
  function goto(index) {
    if (!pages || index < 0 || index >= pages.length) return;
    current = index;
    render();
    const button = strip.children[current];
    strip.scrollLeft = button.offsetLeft - strip.firstElementChild.offsetLeft - (strip.clientWidth-button.offsetWidth)/2;
  }
  function scope(all) {
    global = all;
    pressed(id("global"), all);
    pressed(id("local"), !all);
  }
  function change(patch, replace = false) {
    if (!pages || busy) return;
    const next = styles.map((s,i) => i !== current && !global ? s : clean(replace ? patch : {...s,...patch}));
    if (JSON.stringify(styles) === JSON.stringify(next)) { status(); return; }
    undo.push({styles,current});
    if (undo.length > 60) undo.shift();
    redo = [];
    styles = next;
    status(global ? "Applied to all slides." : "Applied to slide " + (current+1) + ".");
    render(global);
  }
  function history(from, to) {
    if (!from.length || busy) return;
    to.push({styles,current});
    const last = from.pop();
    styles = last.styles;
    current = last.current;
    status();
    render(true);
    goto(current);
  }
  id("global").onclick = () => scope(true);
  id("local").onclick = () => scope(false);
  id("prev").onclick = () => goto(current-1);
  id("next").onclick = () => goto(current+1);
  id("jump").onclick = () => {
    for (let n=1; n<=fit.length; n++) {
      const i=(current+n)%fit.length;
      if (fit[i]) { goto(i); break; }
    }
  };
  id("undo").onclick = () => history(undo,redo);
  id("redo").onclick = () => history(redo,undo);
  id("restore").onclick = () => change({}, true);
  id("no-logo").onclick = () => change({logo:null,corner:null,scale:null});
  id("no-photo").onclick = () => change({background:null});
  for (const key of emphasis) id(key).onclick = () => change({[key]:id(key).getAttribute("aria-pressed") !== "true"});
  for (const align of ["left","center","right","justify"]) {
    const button = node("button");
    button.dataset.align = align;
    button.title = "Align " + align;
    button.setAttribute("aria-label",button.title);
    const icon = document.createElementNS("http://www.w3.org/2000/svg","svg");
    icon.setAttribute("viewBox","0 0 24 24");
    const path = document.createElementNS(icon.namespaceURI,"path");
    const short = {left:"3",center:"6",right:"9",justify:"3"}[align];
    const len = align === "justify" ? 18 : 12;
    path.setAttribute("d","M3 4h18M"+short+" 9h"+len+"M3 14h18M"+short+" 19h"+len);
    icon.append(path);
    button.append(icon);
    button.onclick = () => change({align});
    id("align").append(button);
  }
  id("font").add(new Option("Template font",""));
  for (const font of fonts) id("font").add(new Option(font,font));
  for (const key of ["font","corner","spacing","scale","size","color","bg"]) {
    const field = id(key);
    field.onchange = () => {
      if (!field.checkValidity()) { field.reportValidity(); return; }
      const value = field.value ? (["spacing","scale","size"].includes(key) ? +field.value : field.value) : null;
      change({[key === "bg" ? "background" : key]:value});
    };
  }
  id("photo").onclick = () => { fileKind = "background"; id("file").click(); };
  id("add-logo").onclick = () => { fileKind = "logo"; id("file").click(); };
  id("file").onchange = async () => {
    const version = generation;
    const file = id("file").files[0];
    if (!file) return;
    id("file").value = "";
    if (file.size > 8*1024*1024) { status("Choose an image up to 8 MB.",true); return; }
    const form = new FormData();
    form.append("file",file);
    setBusy(true);
    status("Preparing image…");
    try {
      const {key} = await endpoint("images/"+fileKind,form);
      if (version === generation) {
        setBusy(false);
        change({[fileKind]: key});
      }
    } catch (error) {
      if (version === generation) { status(error.message,true); setBusy(false); }
    }
  };
  function setPresets(saved) {
    presets = [...builtins, ...saved];
    id("preset").replaceChildren(new Option("Apply preset…",""));
    presets.forEach((p,i) => id("preset").add(new Option(p.name,String(i))));
  }
  id("preset").onchange = () => {
    const value = id("preset").value;
    if (value !== "") change(presets[+value].design, true);
    id("preset").value = "";
  };
  id("save").onclick = () => {
    id("name-error").textContent = "";
    id("name").value = "";
    naming.showModal();
    id("name").focus();
  };
  id("back").onclick = () => naming.close();
  id("form").onsubmit = async event => {
    event.preventDefault();
    const version = generation;
    const name = id("name").value.trim();
    if (!name) return;
    id("form").inert = true;
    try {
      const saved = await endpoint("presets",{name,design:styles[current]});
      if (version !== generation) return;
      setPresets(saved);
      naming.close();
      status("Saved preset “" + name + "”.");
    } catch (error) { id("name-error").textContent = error.message; }
    finally { id("form").inert = false; }
  };

  function fullscreen(on) {
    stage.classList.toggle("expanded",on);
    id("expand").setAttribute("aria-label", on ? "Exit full screen" : "Full-screen preview");
    id("expand").title = id("expand").getAttribute("aria-label");
    tools.inert = on || busy;
    if (!on && pages) requestAnimationFrame(() => {
      if (studio.open && pages) { strip.querySelectorAll(".ds-mini").forEach(resize); checkFit(); }
    });
    if (on && stage.requestFullscreen) stage.requestFullscreen().catch(() => {});
    if (!on && document.fullscreenElement === stage) document.exitFullscreen().catch(() => {});
    id("expand").focus();
  }
  document.addEventListener("fullscreenchange", () => {
    if (!document.fullscreenElement && stage.classList.contains("expanded")) fullscreen(false);
  });
  id("expand").onclick = () => fullscreen(!stage.classList.contains("expanded"));
  document.addEventListener("keydown", event => {
    if (!studio.open || naming.open || busy || event.target.matches("select,input") || !pages) return;
    if (event.ctrlKey || event.metaKey) {
      if (["y","z"].includes(event.key.toLowerCase())) {
        event.preventDefault();
        id(event.key.toLowerCase()==="y" || event.shiftKey ? "redo" : "undo").click();
      }
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      goto(current+(event.key === "ArrowLeft" ? -1 : 1));
    }
  });
  function close() {
    generation++;
    studio.close();
    pages = null;
    strip.replaceChildren();
    id("paper").replaceChildren();
    for (const p of pictures.values()) p.then(i => i.close()).catch(() => {});
    pictures.clear();
    applied = scriptures = initial = styles = null;
    undo = redo = [];
  }
  function cancel() {
    if (stage.classList.contains("expanded")) { fullscreen(false); return; }
    if (busy && pages) return;
    if (!pages || JSON.stringify(initial) === JSON.stringify(styles) || globalThis.confirm("Discard unapplied design changes?")) close();
  }
  id("close").onclick = cancel;
  studio.oncancel = event => { event.preventDefault(); cancel(); };
  id("finish").onclick = async () => {
    if (busy || !pages || !id("size").reportValidity()) return;
    if (fit.some(Boolean) && !globalThis.confirm("Some slides need a visual check. Continue with these settings?")) return;
    if (!scriptures) {
      applied(styles,fit);
      close();
      return;
    }
    setBusy(true);
    status("Saving editable KJV slides…");
    try {
      const result = await endpoint("scriptures",{...scriptures,designs:styles});
      const files = result.files;
      const box = document.getElementById("kjv-results");
      box.replaceChildren(node("strong", "Saved KJV presentations · " + files.length));
      for (const file of files) box.append(node("div",file.slide_count+(file.slide_count===1 ? " slide · " : " slides · ")+file.path));
      for (const warning of result.warnings) box.append(node("div",warning));
      box.hidden = false;
      close();
      picker.close();
      box.scrollIntoView({block:"center"});
      toast("KJV PowerPoint saved.", "ok");
    } catch (error) { status(error.message,true); setBusy(false); }
  };
  async function open(items, template, apply, request = null) {
    const version = ++generation;
    current = 0;
    applied = apply;
    scriptures = request;
    pictures = new Map();
    undo = []; redo = [];
    pages = null;
    scope(true);
    status();
    id("work").hidden = true;
    id("wait").hidden = false;
    id("wait").textContent = "Preparing slide preview…";
    id("finish").textContent = request ? "Save PowerPoint" : "Apply design";
    id("info").textContent = request ? "Scripture · KJV" : "Service slides";
    setBusy(true);
    studio.showModal();
    try {
      const [layout,saved] = await Promise.all([
        request ? endpoint("scriptures",{...request,mode:"preview"}) : endpoint("layout",{slides:items,template_path:template}),
        endpoint("presets").catch(e => { if (generation === version) status(e.message,true); return []; }),
      ]);
      if (generation !== version) return;
      setPresets(saved);
      for (const [key,encoded] of Object.entries(layout.pictures)) {
        const bytes = Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
        pictures.set(key,createImageBitmap(new Blob([bytes],{type:"image/jpeg"})));
      }
      width = layout.width;
      height = layout.height;
      pages = layout.pages;
      labels = layout.labels || items.map(s => ({title:"Sermon title", heading_points:"Prayer points",
        heading_confessions:"Confessions",point:"Prayer point "+s.n, confession:"Confession",
        reading:s.title, passage:s.ref})[s.type]);
      styles = pages.map((_,i) => clean(items[i]?.design));
      initial = styles;
      id("wait").hidden = true;
      id("work").hidden = false;
      id("info").textContent = pages.length+(pages.length===1 ? " slide · " : " slides · ")+(request
        ? "KJV · " + (request.mode === "combined" ? "Combined" : "Separate passages") : "Service presentation");
      pages.forEach((_,i) => {
        const button = node("button");
        const annotation = node("span","Slide "+(i+1)+" · "+labels[i],"ds-accessible");
        const mini = node("span","","ds-mini");
        mini.style.aspectRatio = width+"/"+height;
        mini.setAttribute("aria-hidden","true");
        const number = node("small",String(i+1));
        number.setAttribute("aria-hidden","true");
        button.append(mini,annotation,number);
        button.onclick = () => goto(i);
        strip.append(button);
      });
      setBusy(false);
      render(true);
      id("global").focus({preventScroll:true});
    } catch (error) {
      if (generation !== version) return;
      pages = null;
      id("work").hidden = true;
      id("wait").hidden = false;
      id("wait").textContent = error.message;
      setBusy(false);
    }
  }
  function tally() {
    const n = selection.size;
    const verses = [...selection].reduce((sum,i)=>sum+source.sheet.entries[i].count,0);
    id("tally").textContent = n+" selected · "+verses+(verses===1 ? " verse" : " verses") + (n>40 || verses>250 ? " · Limit 40 passages / 250 verses" : "");
    id("start").disabled = !n || n>40 || verses>250;
  }
  function fillChoices() {
    const box = id("choices");
    box.replaceChildren();
    choices.forEach((i,j) => {
      const row = node("div","","ds-row");
      const entry = source.sheet.entries[i];
      const label = node("label");
      const input = node("input");
      input.type = "checkbox";
      input.checked = selection.has(i);
      input.disabled = !entry.valid;
      input.onchange = () => {
        if (input.checked) selection.add(i);
        else selection.delete(i);
        tally();
      };
      const text = node("span",entry.reference);
      text.append(node("small",entry.source+" · "+(entry.note || entry.count+(entry.count===1 ? " verse" : " verses"))));
      label.append(input,text);
      row.append(label);
      for (const dir of [-1,1]) {
        const move = node("button",dir<0 ? "↑" : "↓","ds-icon");
        move.setAttribute("aria-label","Move "+entry.reference+(dir<0 ? " up" : " down"));
        move.disabled = choices[j+dir] === undefined;
        move.onclick = () => {
          [choices[j],choices[j+dir]] = [choices[j+dir],choices[j]];
          fillChoices();
          box.children[j+dir].querySelector("input").focus();
        };
        row.append(move);
      }
      box.append(row);
    });
    tally();
  }
  id("all").onclick = () => {
    selection = new Set(choices.filter(i=>source.sheet.entries[i].valid));
    fillChoices();
  };
  id("none").onclick = () => { selection.clear(); fillChoices(); };
  id("cancel").onclick = () => picker.close();
  picker.onclose = () => { source = null; id("choices").replaceChildren(); };
  id("start").onclick = () => {
    if (!id("date").reportValidity()) return;
    if ([...selection].some(i=>!source.sheet.entries[i].reference.includes(":")) &&
        !globalThis.confirm("This selection includes a whole chapter. Include every verse?")) return;
    const spec = {raw_text:source.raw, revision:source.sheet.revision, indices:choices.filter(i=>selection.has(i)),
      service_date:id("date").value, service_name:id("service").value, mode:id("mode").value,
      template_path:source.template};
    open([],source.template,null,spec);
  };
  return {
    slides:open,
    scriptures(data,template,date,service) {
      source = {...data,template};
      choices = [...data.rows];
      selection = new Set(source.sheet.entries[data.active].valid ? [data.active] : []);
      id("date").value = date;
    id("date").onchange = () => {
      const day = id("date").valueAsDate;
      id("day").textContent = day ? day.toLocaleDateString("en-GB",
        {weekday:"long",day:"numeric",month:"long",year:"numeric",timeZone:"UTC"}) : "Check the date against the bulletin.";
    };
    id("date").onchange();
      id("service").value = service || "Service";
      id("mode").value = "combined";
      fillChoices();
      picker.showModal();
    },
  };
};
