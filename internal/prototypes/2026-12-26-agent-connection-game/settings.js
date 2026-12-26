// The settings and the tray menu, signed off in VD4: the settings are in the camera window (look.flip). The rules follow App.fill_menu, WatcherDialog, OwnModel and DetectorInstaller in bambu_cam.py.
// The VD4 page still shows two rejected directions with this file; only they have a right-click menu.
// A look supplies: items(r, tray), the rows of a menu; and panel(h), the markup of its settings or watcher window.
import { SetupDesktop, defaults as first } from "./setup.js";

export const MACHINES = { P1S: "P1S", A1: "A1" };
export const UPDATES = { none: "No update", available: "Update found", waiting: "Waits for the print", loading: "Downloading", installing: "Installing" };
export const DOWNLOADS = { good: "Works", fails: "Stops one time", none: "Not for this system" };
export const MODELS = { good: "A good answer", silent: "No connection", missing: "Model not found", words: "A wrong answer" };
export const world = { ...first, visit: "none", machine: "P1S", ffmpeg: true, update: "none", download: "good", own: "good" };

const EVERY = [[10, "10 seconds"], [20, "20 seconds"], [30, "30 seconds"], [60, "1 minute"], [120, "2 minutes"], [180, "3 minutes"], [300, "5 minutes"]];
const every = (n) => `every ${EVERY.find(([k]) => k === n)[1].replace(/^1 /, "")}`;
export const TIMELAPSE = [["off", "Off"], ["same", "Same length"], ["longer", "Longer for longer prints"]];
export const STEADY = [["off", "Off"], ["pick", "Pick frames"], ["move", "Move frames"]];
export const SIZES = [[320, "Small"], [480, "Medium"], [960, "Large"]];
const name = (list, key) => list.find(([k]) => k === key)[1];
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt()};`);
export const VERSION = "1.11.0", NEW = "1.12.0", SIZE = 246;   // MB: the model and its runtime

/** Every setting of the app that is not of the printer, and what the watcher setup does now. */
export const blank = { timelapse: "off", steady: "pick", clip: "", alerts: true, watching: false, source: "", address: "", model: "", key: "", every: { detector: 30, own: 120 }, hosts: [], installed: false,
  login: false, auto: true, agent: false, pictures: false, checked: "", view: "main", page: "window", draft: null, phase: "idle", percent: 0, error: null };

export class Prefs {
  constructor(w, saved, change = () => {}) { Object.assign(this, { world: w, change, p: { ...structuredClone(blank), ...saved } }); }
  set(change) { Object.assign(this.p, change); this.change(); }
  ready() { const p = this.p; return p.source === "own" ? Boolean(p.address && p.model) : p.source === "detector" && p.installed; }
  watcherText() {
    const p = this.p;
    if (!this.ready()) return "Off. Set it up first.";
    return `${p.watching ? "On" : "Off"}. ${p.source === "own" ? `${p.model} on ${host(p.address)}` : "Obico detector"}, ${every(p.every[p.source])}.`;
  }
  /** An open video keeps its mode; Off ends it. */
  print(active) { const p = this.p; if (!active || p.timelapse === "off") p.clip = ""; else p.clip ||= p.timelapse; }
  watch(on) { if (on && !this.ready()) return this.openWatcher(); this.set({ watching: on }); }
  check() { this.set({ checked: "busy" }); clearTimeout(this.checking); this.checking = setTimeout(() => { this.set({ checked: this.world.check === "fails" ? "failed" : this.world.update === "none" ? "latest" : "new" }); }, 900); }

  // --- the setup of the watcher ---
  openWatcher() {
    const p = this.p, none = this.world.download === "none";
    this.back = p.view; this.failed = false;
    this.focus = "h2";
    this.set({ view: "watcher", phase: "idle", error: null, percent: 0, draft: { source: p.source || (none ? "own" : "detector"), address: p.address, model: p.model, key: p.key, every: { ...p.every } } });
  }
  leaveWatcher() { this.end(); this.focus = "[data-act=setup]"; this.set({ view: "main", phase: "idle", error: null, draft: null }); this.left?.(); }
  accept() {
    const p = this.p; Object.assign(p, p.draft, { watching: true }); if (p.source === "detector") p.installed = true;
    this.leaveWatcher();
  }
  remove() { const p = this.p; this.focus = ".go"; this.set({ installed: false, ...(p.source === "detector" ? { watching: false } : {}) }); }
  fail(title, text, focus) { this.focus = focus || ".go"; this.set({ phase: "idle", error: { title, text } }); }
  go() {
    const p = this.p, d = p.draft;
    if (p.phase !== "idle") return;
    if (d.source === "own") {
      for (const k of ["address", "model", "key"]) d[k] = d[k].trim();
      if (!d.address || !d.model) return this.fail("Enter the address and the name of the model.", "", d.address ? "[name=model]" : "[name=address]");
      const at = host(d.address);
      if (!at) return this.fail("The address is not valid.", "It looks like this: http://localhost:11434", "[name=address]");
      if (!home(at) && !/^https:/i.test(d.address)) return this.fail(`${at} is on the internet, so the address must start with https://.`, "", "[name=address]");
      this.focus = ".cancel";
      this.set({ phase: "testing", error: null });
      this.timer = setTimeout(() => {
        if (!home(at) && !p.hosts.includes(at)) { this.focus = "[data-act=refuse]"; return this.set({ phase: "ask" }); }
        const kind = this.failed ? "good" : this.world.own; this.failed = true;
        if (kind === "good") return this.accept();
        this.fail("The test failed.", { silent: `No connection to ${at} (Connection refused). Check that the server runs.`, missing: `${at} says: model “${d.model}” not found. Check its name on the server.`, words: "It did not answer with one of the three expected words. Try a different model." }[kind], { missing: "[name=model]", words: "[name=model]" }[kind]);
      }, 2200);
    } else if (p.installed) this.accept();
    else {
      if (this.world.download === "none") return;
      this.focus = ".cancel";
      this.set({ phase: "loading", percent: 0, error: null });
      this.timer = setInterval(() => {
        if (p.percent >= 62 && this.world.download === "fails" && !this.failed) { this.end(); this.failed = true; return this.fail("The detector is not installed.", "The download stopped (Connection reset by peer). Try again."); }
        if (p.percent >= 100) { this.end(); return this.accept(); }
        this.set({ percent: Math.min(100, p.percent + 2) });
      }, 70);
    }
  }
  allow() { const at = host(this.p.draft.address); this.p.hosts = [...this.p.hosts, at]; this.p.phase = "idle"; this.go(); }
  refuse() { this.focus = "[name=address]"; this.set({ phase: "idle" }); }
  end() { clearTimeout(this.timer); clearInterval(this.timer); }
}
const host = (a) => { try { const u = new URL(/:\/\//.test(a) ? a : `http://${a}`); return /^https?:$/.test(u.protocol) && !u.search && !u.username ? u.hostname : ""; } catch { return ""; } };
const home = (h) => h === "localhost" || !h.includes(".") || /\.(local|lan|home)$/.test(h) || /^(127|10|192\.168|169\.254|172\.(1[6-9]|2\d|3[01]))\./.test(h);

// ---------- the markup ----------

let serial = 0;
/** The parts of the settings. Each one is the same function in every look; the look puts them in their places. */
export const parts = (app, n, shot) => {
  const p = app.p, w = app.world, d = p.draft, busy = ["loading", "testing"].includes(p.phase), off = (on) => (on ? "disabled" : "");
  const check = (key, label, text, extra = "") => `<div class="check"><label><input type="checkbox" data-set="${key}" ${p[key] ? "checked" : ""} aria-describedby="${key}-${n}"><span>${label}</span></label>${extra}<p class="small" id="${key}-${n}">${text}</p></div>`;
  const choice = (key, title, list, text, value = p[key], on = true) => `<fieldset class="choice" data-legend="${key}" ${off(!on)}><legend>${title}</legend><div class="seg">${list.map(([k, l]) => `<label><input type="radio" name="${key}-${n}" data-set="${key}" value="${k}" ${k === value ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>${text ? `<p class="small">${text}</p>` : ""}</fieldset>`;
  const act = (what, label, cls = "side") => `<button type="button" class="${cls}" data-act="${what}">${label}</button>`;
  const field = (key, label, hint) => `<div class="line"><label for="${key}-${n}">${label}</label><div class="well"><input id="${key}-${n}" name="${key}" ${key === "key" ? 'type="password"' : ""} value="${esc(d[key])}" placeholder="${hint}" autocomplete="off" spellcheck="false" ${off(busy)}></div></div>`;
  const kept = p.clip && p.timelapse !== p.clip;
  const mode = !w.ffmpeg ? "Install ffmpeg to use a timelapse." : kept ? `The video of this print stays “${name(TIMELAPSE, p.clip)}”. The change starts with the next print.`
    : { off: "No videos.", same: "About 30 seconds for each print.", longer: "12 seconds for each hour of printing." }[p.timelapse] + (p.timelapse === "off" ? "" : " Saved in Videos, Bambu Cam. Keep the chamber light on.");
  const own = d?.source === "own", at = d && host(d.address), blocked = d && !own && w.download === "none", same = d && p.watching && p.source === d.source;
  const h = {
    p, w, n, shot, check, choice, act, own, busy,
    title: (t) => `<h2 id="panel-${n}" tabindex="-1">${t}</h2>`,
    sizes: (value) => choice("width", "Size", SIZES, "", value),
    top: (on) => `<div class="check"><label><input type="checkbox" data-set="pin" ${on ? "checked" : ""}><span>Keep on top of other windows</span></label></div>`,
    timelapse: () => choice("timelapse", "Timelapse", TIMELAPSE, mode, w.ffmpeg ? p.timelapse : "off", w.ffmpeg),
    steady: () => (w.machine !== "A1" ? "" : choice("steady", "Steady bed", STEADY, { off: "Each frame as the camera saw it.", pick: "Uses only frames with the bed in about the same place.", move: "As Pick frames, and lines up the bed. The video loses a small strip at the edges." }[p.steady], p.steady, w.ffmpeg)),
    alerts: () => check("alerts", "Print alerts", "A notification when a print finishes, fails or pauses, or when the printer goes silent."),
    watch: () => check("watching", "Print watcher (experimental)", `Looks for a failed print in the camera picture. It can miss failures and give false alarms.<br><span class="is">${app.watcherText()}</span>`, act("setup", app.ready() ? "Change…" : "Set up…")),
    login: () => check("login", "Start at login", "Bambu Cam opens when you log in to this computer."),
    updates: () => check("auto", "Check for updates automatically", { "": `This is version ${w.version ?? VERSION}.`, busy: "Checking…", latest: `You have the latest version (${w.version ?? VERSION}).`, failed: "Could not check for updates. Try again later.", new: `Bambu Cam ${NEW} is available. ${act("update", `Update to ${NEW}…`, "text")}` }[p.checked], act("check", "Check now")),
    // the watcher setup
    about: "It looks at the camera picture during a print, and tells you about a possible failure. It can miss failures and give false alarms.",
    source: () => `<fieldset class="cards" ${off(busy)}><legend class="vh">What looks at the picture</legend>${[["detector", "Obico detector", "Finds spaghetti.", w.download === "none" ? "Does not run on this system." : "On this computer. Sends no pictures."], ["own", "My own model", "Finds spaghetti and detached parts.", "On a server that you choose."]].map(([k, l, a, b]) => `<label><input type="radio" name="source-${n}" data-draft="source" value="${k}" ${k === d.source ? "checked" : ""}><b>${l}</b><span>${a}</span><span>${b}</span></label>`).join("")}</fieldset>`,
    detector: () => (own ? "" : `<div class="facts">${p.installed ? `<p>The detector is on this computer (${SIZE} MB).</p>${busy ? "" : act("remove", "Remove")}` : w.download === "none" ? "<p>Use the Bambu Cam package for Windows or Debian, or your own model.</p>" : `<p>The download is ${SIZE} MB. Made by Obico, licence AGPL-3.0.</p>`}</div>`),
    fields: () => (own ? `<div class="own">${field("address", "Address", "http://localhost:11434")}${field("model", "Model", "qwen3.5:4b")}${field("key", "Key", "Only if the server needs one")}</div>` : ""),
    help: () => (own ? '<p class="small help">The model must see pictures, and the server needs the OpenAI chat API. With Ollama, run “ollama pull qwen3.5:4b”, then use the address and model shown here.</p>' : ""),
    every: () => `<div class="line"><label for="every-${n}">Check every</label><select id="every-${n}" data-draft="every" ${off(busy)}><button type="button"><selectedcontent></selectedcontent></button>${EVERY.map(([k, l]) => `<option value="${k}" ${k === d.every[d.source] ? "selected" : ""}>${l}</option>`).join("")}</select></div>`,
    message: () => `<div class="say" role="status">${p.phase === "loading" ? `<p class="run"><i class="lamp"></i>Downloading… <span class="nums">${p.percent}%</span></p><div class="load"><b style="width:${Math.max(4, p.percent)}%"></b></div>` : p.phase === "testing" ? '<p class="run"><i class="lamp"></i>Testing the model. The first answer can take a minute or two.</p>' : p.error ? `<div class="err"><p class="red">${esc(p.error.title)}</p>${p.error.text ? `<p>${esc(p.error.text)}</p>` : ""}</div>` : ""}</div>`,
    buttons: () => `<div class="actions"><i></i><button type="button" class="cancel" data-act="cancel">Cancel</button><button type="submit" class="go" ${off(busy || blocked)}>${own ? (same ? "Test and save" : "Test and turn on") : same ? "Save" : p.installed ? "Turn on" : "Download and turn on"}</button></div>`,
    asking: p.phase === "ask",
    ask: () => `<div class="ask">${h.title("Send pictures to the internet?")}<div class="split"><div><p>Your model is on <b>${esc(at)}</b>. Bambu Cam will send it a camera picture ${every(d.every.own)} during each print.</p><p class="small">Without this, the model cannot check your prints.</p></div><figure><img alt="The camera picture now" src="${shot}"><figcaption>A picture like this one</figcaption></figure></div>
      <div class="actions"><i></i>${act("refuse", "Do not send", "edge")}${act("allow", "Send pictures", "edge")}</div></div>`,
  };
  h.watcher = (more = "") => (h.asking ? h.ask() : `<div class="setup-watch">${h.title('Print watcher <span class="exp">(experimental)</span>')}${more}${h.source()}<div class="body">${h.detector()}${h.fields()}${h.every()}${h.help()}</div>${h.message()}${h.buttons()}</div>`);
  return h;
};

/** Bring the live nodes in line with new markup, so that focus, caret and transitions stay. */
function morph(a, b) {
  for (const { name: k, value } of [...b.attributes]) if (a.getAttribute(k) !== value) a.setAttribute(k, value);
  for (const { name: k } of [...a.attributes]) if (!b.hasAttribute(k)) a.removeAttribute(k);
  if (a.matches("input")) { a.checked = b.hasAttribute("checked"); if (!/radio|checkbox/.test(a.type) && a.value !== b.value) a.value = b.value; return; }
  if (a.matches("select")) { [...a.options].forEach((o, i) => { o.selected = b.options[i].hasAttribute("selected"); }); return; }
  const x = [...a.childNodes], y = [...b.childNodes];
  y.forEach((m, i) => {
    const l = x[i];
    if (!l) a.append(m);
    else if (l.nodeType !== m.nodeType || l.nodeName !== m.nodeName || l.className !== m.className || (l.id && l.id !== m.id)) l.replaceWith(m);
    else if (l.nodeType === 3) { if (l.data !== m.data) l.data = m.data; } else morph(l, m);
  });
  x.slice(y.length).forEach((l) => l.remove());
}

/** One settings window. `on` has what the desktop does: close, set, act. */
export class Panel {
  constructor(el, look, app, { desk = {}, shot = "", on, still } = {}) {
    Object.assign(this, { el, look, app, desk, shot, on, n: ++serial });
    el.className = `panel panel-${look.settingsKey}`; el.noValidate = true; el.tabIndex = -1;
    el.setAttribute("role", "dialog"); el.setAttribute("aria-labelledby", `panel-${this.n}`);
    if (still) el.inert = true; else this.wire();
    this.render();
  }
  render() {
    const p = this.app.p, next = document.createElement("form");
    next.innerHTML = this.look.panel(parts(this.app, this.n, this.shot), this.desk);
    Object.assign(this.el.dataset, { view: p.view, phase: p.phase, page: p.page });
    const had = this.el.contains(document.activeElement);
    if (this.el.firstChild) { const box = this.el.cloneNode(false); box.append(...next.childNodes); morph(this.el, box); } else this.el.append(...next.childNodes);
    const to = this.app.focus; this.app.focus = null;
    if (to && !this.el.hidden) (this.el.querySelector(to) || this.el).focus({ preventScroll: true });
    else if (had && !this.el.contains(document.activeElement)) this.el.focus({ preventScroll: true });   // the control with the focus went away
  }
  wire() {
    const { el, app } = this;
    el.addEventListener("click", (e) => { const b = e.target.closest("[data-act]"); if (b) this.act(b.dataset.act, b); });
    el.addEventListener("submit", (e) => { e.preventDefault(); if (app.p.view === "watcher") app.go(); });
    el.addEventListener("change", ({ target: t }) => {
      const k = t.dataset.set, v = t.type === "checkbox" ? t.checked : t.value;
      if (k === "watching") { app.watch(v); if (!app.ready()) this.render(); } else if (k === "width" || k === "pin") this.on.set(k, k === "width" ? +v : v);
      else if (k) { app.p[k] = v; this.on.changed(); app.change(); }
      if (t.dataset.draft === "source") { app.p.draft.source = v; app.set({ error: null }); }
      if (t.dataset.draft === "every") { app.p.draft.every[app.p.draft.source] = +v; app.change(); }
    });
    el.addEventListener("input", ({ target: t }) => { if (t.name in { address: 1, model: 1, key: 1 }) { app.p.draft[t.name] = t.value; app.set({ error: null }); } });
    el.addEventListener("keydown", (e) => { if (e.key !== "Escape") return; e.preventDefault(); this.act("cancel"); });
  }
  act(what, b) {
    const app = this.app;
    if (what === "cancel") { if (app.p.phase === "ask") return app.refuse(); return app.p.view === "watcher" ? app.leaveWatcher() : this.on.close(); }
    if (what === "setup") return app.openWatcher();
    if (what === "page") { app.focus = null; app.end(); return app.set({ page: b.dataset.page, view: "main", phase: "idle", error: null, draft: null }); }
    if (what in { check: 1, remove: 1, allow: 1, refuse: 1 }) return app[what]();
    this.on.act(what);
  }
}

// ---------- the menus ----------

/** The rows that a menu can have. `s` is the state of the camera window. */
export const rows = (app, desk, s) => {
  const p = app.p, w = app.world, item = (id, label, run, more) => ({ id, label, run, ...more }), act = (what) => () => desk.act(what);
  const pick = (id, label, list, value, run, on = true) => item(id, label, null, { value: name(list, value) ?? "", sub: list.map(([k, l]) => ({ id: `${id}-${k}`, label: l, radio: k === value, off: !on && k !== "off", run: () => run(k) })) });
  const failure = ["suspected", "detached"].includes(s.status) && !s.dismissed, text = { available: `Update to ${NEW}…`, waiting: `Update to ${NEW} after this print…`, loading: `Downloading ${NEW}… ${w.percent ?? 34}%`, installing: `Installing ${NEW} when the video is saved…` }[w.update];
  const near = SIZES.find(([px]) => Math.abs(px - s.width) < 20);
  return {
    app, sep: { sep: true },
    /** What needs the user now. It is not there when there is nothing. */
    now: () => {
      const list = [failure && item("dismiss", "Not a failure", act("dismiss"), { alarm: s.status === "detached" ? "Possible detached part" : "Possible spaghetti" }),
        ["offline", "lost"].includes(s.status) && !desk.away?.() && item("retry", "Try again now", act("retry"), { value: "No connection" }),
        text && item("update", text, act("update"), { off: ["loading", "installing"].includes(w.update) })].filter(Boolean);
      return list.length ? [...list, { sep: true }] : [];
    },
    show: (tray) => (tray ? item("show", desk.away?.() ? "Show camera window" : "Hide camera window", act(desk.away?.() ? "show" : "close")) : item("close", "Hide to tray", act("close"), { keys: "Esc" })),
    pin: () => item("pin", "Keep on top", act("pin"), { check: s.pin }),
    size: () => ({ ...pick("size", "Size", [...SIZES, [0, `${s.width} px`]], near ? near[0] : 0, (px) => desk.resize(px, true)), sub: SIZES.map(([px, l]) => ({ id: `size-${px}`, label: l, value: `${px} px`, radio: near?.[0] === px, run: () => desk.resize(px, true) })) }),
    timelapse: () => { const t = pick("timelapse", "Timelapse", TIMELAPSE, w.ffmpeg ? p.timelapse : "off", (k) => desk.choose("timelapse", k), w.ffmpeg);
      if (!w.ffmpeg) t.sub.unshift({ id: "ffmpeg", label: "Install ffmpeg to use a timelapse", off: true });
      if (w.machine === "A1") t.sub.push({ sep: true }, { ...pick("steady", "Steady bed", STEADY, p.steady, (k) => desk.choose("steady", k)), off: !w.ffmpeg });
      return t; },
    alerts: () => item("alerts", "Print alerts", () => desk.choose("alerts", !p.alerts), { check: p.alerts }),
    watcher: () => item("watcher", "Print watcher (experimental)", () => (p.watching ? app.watch(false) : app.ready() ? app.watch(true) : desk.act("watcher")), { check: p.watching }),
    setup: () => item("setup", "Print watcher settings…", act("watcher")),
    program: () => item("program", "Bambu Cam", null, { sub: [item("login", "Start at login", () => desk.choose("login", !p.login), { check: p.login }), item("auto", "Check for updates automatically", () => desk.choose("auto", !p.auto), { check: p.auto }), item("check", "Check for updates now", act("checknow"))] }),
    settings: () => item("settings", "Settings…", act("options")),
    printer: () => item("printer", "Printer settings…", act("printer")),
    quit: () => item("quit", "Quit Bambu Cam", act("quit")),
  };
};

const ARROW = '<svg class="i next" viewBox="0 0 24 24" aria-hidden="true"><path d="m9.5 6 6 6-6 6"/></svg>', TICK = '<svg class="i tick" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>', DOT = '<i class="dot tick"></i>';
/** The markup of one level. A native menu has only text, marks and submenus: the desktop draws it. */
export function menuLevel(items, native, label) {
  const el = Object.assign(document.createElement("div"), { className: native ? "menu native" : "menu" });
  el.setAttribute("role", "menu"); el.setAttribute("aria-label", label); el.tabIndex = -1;
  for (const it of items) {
    if (it.sep) { el.append(Object.assign(document.createElement("hr"))); continue; }
    const b = Object.assign(document.createElement("button"), { type: "button" }), mark = it.check ?? it.radio;
    b.setAttribute("role", it.check !== undefined ? "menuitemcheckbox" : it.radio !== undefined ? "menuitemradio" : "menuitem");
    b.dataset.id = it.id; b.tabIndex = -1;
    if (mark !== undefined) b.setAttribute("aria-checked", mark);
    if (it.sub) { b.setAttribute("aria-haspopup", "menu"); b.setAttribute("aria-expanded", "false"); }
    if (it.off) b.setAttribute("aria-disabled", "true");
    const value = native ? "" : it.alarm ? `<span class="chip">${it.alarm}</span>` : it.value || it.keys ? `<span class="value">${it.value || it.keys}</span>` : "";
    b.innerHTML = `<span class="mark">${mark ? (it.radio ? DOT : TICK) : ""}</span><span class="label">${it.label}${native && it.sub && it.value ? `: ${it.value}` : ""}</span>${value}${it.sub ? ARROW : ""}`;
    b.item = it; el.append(b);
  }
  return el;
}

export class Menu {
  /** `at` is a point in the desktop, or the box of the tray icon. */
  constructor(host, items, at, { native, label, done, keyboard }) {
    Object.assign(this, { host, native, done, levels: [] });
    this.back = document.activeElement;
    this.away = (e) => { if (!e.target.closest?.(".menu")) this.close(); };
    this.add(items, label, (w, h, W, H) => (at.below ? [Math.min(at.x, W - w - 6), at.y] : [at.x + w > W ? Math.max(4, at.x - w) : at.x, at.y + h > H ? Math.max(4, at.y - h) : at.y]));
    addEventListener("pointerdown", this.away, true); addEventListener("blur", this.gone = () => this.close());
    if (keyboard) this.move(0, 1); else this.levels[0].focus({ preventScroll: true });
  }
  add(items, label, where) {
    const el = menuLevel(items, this.native, label), depth = this.levels.length;
    this.host.append(el); this.levels.push(el);
    const [x, y] = where(el.offsetWidth, el.offsetHeight, this.host.clientWidth, this.host.clientHeight);
    Object.assign(el.style, { left: `${x}px`, top: `${y}px` });
    el.addEventListener("contextmenu", (e) => e.preventDefault());
    el.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) this.pick(b, depth); });
    el.addEventListener("pointermove", (e) => {
      const b = e.target.closest("button"); if (!b || b === this.over) return;
      this.over = b; b.focus({ preventScroll: true }); clearTimeout(this.wait);
      this.wait = setTimeout(() => { if (b.item.sub && !b.item.off) this.open(b, depth); else this.cut(depth); }, 140);
    });
    el.addEventListener("keydown", (e) => this.key(e, depth));
    return el;
  }
  open(b, depth) {
    if (b.getAttribute("aria-expanded") === "true") return this.levels[depth + 1];
    this.cut(depth); b.setAttribute("aria-expanded", "true");
    const r = b.getBoundingClientRect(), o = this.host.getBoundingClientRect(), x = r.left - o.left, y = r.top - o.top - 5;
    return this.add(b.item.sub, b.item.label, (w, h, W, H) => [x + r.width + w > W ? x - w - 2 : x + r.width + 2, Math.max(4, Math.min(y, H - h - 4))]);
  }
  cut(depth) { while (this.levels.length > depth + 1) this.levels.pop().remove(); this.levels[depth].querySelectorAll("[aria-expanded]").forEach((b) => b.setAttribute("aria-expanded", "false")); }
  pick(b, depth) {
    if (b.item.off) return;
    if (b.item.sub) { this.open(b, depth); return; }
    this.close(); b.item.run?.();
  }
  move(depth, step, from) {
    const all = [...this.levels[depth].querySelectorAll("button")], i = all.indexOf(from ?? document.activeElement);
    all[i < 0 ? (step > 0 ? 0 : all.length - 1) : (i + step + all.length) % all.length].focus({ preventScroll: true });
  }
  key(e, depth) {
    const b = document.activeElement.closest(".menu button"), all = [...this.levels[depth].querySelectorAll("button")];
    e.stopPropagation(); this.over = null;
    if (e.key === "ArrowDown") this.move(depth, 1); else if (e.key === "ArrowUp") this.move(depth, -1);
    else if (e.key === "Home") all[0].focus(); else if (e.key === "End") all.at(-1).focus();
    else if ((e.key === "ArrowRight" || e.key === "Enter" || e.key === " ") && b?.item.sub) { if (!b.item.off) { this.open(b, depth); this.move(depth + 1, 1, null); } }
    else if (e.key === "Enter" || e.key === " ") { if (b) this.pick(b, depth); }
    else if ((e.key === "ArrowLeft" || e.key === "Escape") && depth) { const o = this.levels[depth - 1].querySelector("[aria-expanded=true]"); this.cut(depth - 1); o.focus(); }
    else if (e.key === "Escape") this.close(); else if (e.key === "Tab") this.close();
    else if (e.key.length === 1 && !e.ctrlKey) { const from = all.indexOf(b), next = [...all.slice(from + 1), ...all.slice(0, from + 1)].find((o) => o.item.label.toLowerCase().startsWith(e.key.toLowerCase())); next?.focus(); } else return;
    e.preventDefault();
  }
  close() {
    if (!this.levels.length) return;
    clearTimeout(this.wait); removeEventListener("pointerdown", this.away, true); removeEventListener("blur", this.gone);
    this.levels.splice(0).forEach((l) => l.remove());
    if (this.back?.isConnected) this.back.focus({ preventScroll: true });
    this.done?.();
  }
}

// ---------- the desktop with a tray ----------

const TRAY = '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M10 8h24a6 6 0 0 1 0 12H10a6 6 0 0 1 0-12ZM10 24h24a6 6 0 0 1 0 12H10a6 6 0 0 1 0-12ZM10 40h24a6 6 0 0 1 0 12H10a6 6 0 0 1 0-12ZM44 22l16-10v36L44 38Z"/></svg>';
export class MenuDesktop extends SetupDesktop {
  constructor(el, look, state, w, saved, onchange) {
    super(el, look, state, w, onchange);
    el.classList.add("menus");
    this.bar = el.appendChild(Object.assign(document.createElement("div"), { className: "shell", innerHTML: `<span>14:32</span><button type="button" class="tray" aria-haspopup="menu">${TRAY}</button>` }));
    this.tray = this.bar.querySelector("button");
    this.tray.addEventListener("click", () => this.act(this.away() ? "show" : "close"));
    this.tray.addEventListener("contextmenu", (e) => { e.preventDefault(); this.openMenu(true, e); });
    this.app = new Prefs(w, saved, () => this.refresh());
    this.app.left = () => { if (!look.settings) this.shutPanel(); };
    this.box = el.appendChild(document.createElement("form")); this.box.hidden = true;
    this.panel = new Panel(this.box, look, this.app, { shot: this.picture(), on: {
      close: () => this.shutPanel(), act: (what) => this.act(what), changed: () => this.follow(),
      set: (k, v) => (k === "width" ? this.resize(v, false) : this.set({ [k]: v })) } });
    this.dragPanel();
    this.bar.hidden = Boolean(this.fresh);
    this.refresh();
  }
  away() { return this.cam.hidden && this.form.hidden && !(this.look.flip && !this.box.hidden); }
  picture() { return this.cam.querySelector("img").src; }
  /** An open video follows the print. */
  follow() { this.app.print(["printing", "suspected", "detached", "paused"].includes(this.words().status)); }
  render() { super.render(); if (this.panel) this.refresh(); }
  refresh() {
    if (!this.panel) return;
    this.follow();
    const s = this.state;
    this.panel.shot = this.picture(); this.panel.desk = { state: { ...s, status: this.words().status }, now: rows(this.app, this, s).now().filter((i) => !i.sep) };
    this.panel.render();
    this.tray.setAttribute("aria-label", `Bambu Cam${this.app.p.clip ? ", timelapse is running" : ""}`); this.tray.title = this.tray.getAttribute("aria-label");
    this.tray.classList.toggle("clip", Boolean(this.app.p.clip));
  }
  choose(key, value) { this.app.p[key] = value; this.app.change(); }

  context(e) {
    if (this.look.flip) return this.act("options");
    this.openMenu(false, e);
  }
  openMenu(tray, e) {
    this.shown?.close();
    const o = this.el.getBoundingClientRect(), cam = this.cam.getBoundingClientRect(), t = this.tray.getBoundingClientRect();
    const keyboard = e.button !== 2;   // the Menu key or Shift+F10
    const at = tray ? { x: t.right - o.left - 40, y: t.bottom - o.top + 5, below: true } : keyboard ? { x: cam.left - o.left + 10, y: cam.top - o.top + 38 } : { x: e.clientX - o.left, y: e.clientY - o.top };
    this.shown = new Menu(this.el, this.look.items(rows(this.app, this, this.state), tray), at, { native: tray, label: "Bambu Cam", keyboard, done: () => { this.shown = null; } });
  }
  act(what, b) {
    if (!this.app) return super.act(what, b);
    if (["options", "watcher", "printer", "settings", "close", "show"].includes(what) && !this.form.hidden) return this.form.querySelector("input").focus();
    if (what === "close") { if (this.look.flip) this.shutPanel(false); this.cam.hidden = true; this.onchange(this.state); return this.tray.focus({ preventScroll: true }); }
    if (what === "show") {
      if (this.fresh) return this.begin("first");
      if (this.bar.hidden) { this.bar.hidden = false; this.start.hidden = true; }
      this.cam.hidden = false; this.onchange(this.state); return this.cam.focus({ preventScroll: true });
    }
    if (what === "options" || what === "watcher") return this.openPanel(what === "watcher");
    if (what === "printer" || what === "settings") { if (this.look.flip) this.shutPanel(false); this.cam.hidden = false; return super.act("settings"); }
    if (what === "retry") { this.shutPanel(); this.set({ status: "connecting" }); clearTimeout(this.trying); this.trying = setTimeout(() => { if (this.state.status === "connecting") this.set({ status: "printing" }); }, 1800); return; }
    if (what === "update") return this.note("The update questions come in VD5.");
    if (what === "checknow") return this.note(this.app.world.update === "none" ? "You have the latest version (1.11.0). This window comes in VD5." : "The update window opens here. It comes in VD5.");
    if (what === "quit") { this.shutPanel(false); this.setup.end(); this.form.hidden = true; this.cam.hidden = this.bar.hidden = true; this.start.textContent = "Start Bambu Cam"; this.start.hidden = false; return this.start.focus({ preventScroll: true }); }
    super.act(what, b);
  }
  /** At the first start, the app has no tray icon until the printer is set. */
  begin(visit) {
    if (this.box) this.shutPanel(false);
    this.fresh = visit === "first"; if (this.bar) this.bar.hidden = this.fresh;
    super.begin(visit);
  }
  leave() { super.leave(); this.menu.hidden = true; this.fresh = false; if (this.bar) this.bar.hidden = false; }

  // --- the settings window: beside the camera window, or in its place ---
  openPanel(watcher) {
    const open = !this.box.hidden;
    this.panel.shot = this.picture();
    if (!open) {
      this.hid = this.cam.hidden; this.app.p.view = "main"; this.app.p.checked = ""; this.app.p.page = "window";
      const b = this.box; b.hidden = false;
      const W = this.el.clientWidth, H = this.el.clientHeight;
      if (this.look.flip) {
        const { w, h } = this.size(), at = this.pos, pw = 480, ph = b.offsetHeight;
        const x = at.x + w / 2 > W / 2 ? at.x + w - pw : at.x, y = at.y + h / 2 > H / 2 ? at.y + h - ph : at.y;
        this.spotted = { x: Math.max(0, Math.min(W - pw, x)), y: Math.max(0, Math.min(H - ph, y)) };
        const from = this.cam.getBoundingClientRect();
        this.cam.hidden = true; this.putPanel();
        const t = b.querySelector(".thumb"), r = t.getBoundingClientRect(), slow = matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (!this.hid && !slow) {   // the picture goes to its small place
          t.animate([{ transformOrigin: "0 0", transform: `translate(${from.left - r.left}px, ${from.top - r.top}px) scale(${from.width / r.width}, ${from.height / r.height})` }, { transformOrigin: "0 0", transform: "none" }], { duration: 200, easing: "cubic-bezier(.2,.7,.2,1)" });
          b.querySelectorAll(".rail > :not(.thumb), .page").forEach((n) => n.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200 }));
        }
      } else { this.spotted ??= { x: Math.max(20, (W - b.offsetWidth) * 0.36), y: Math.max(44, (H - 470) * 0.42) }; this.putPanel(); }
      this.refresh();
    }
    if (watcher) this.app.openWatcher(); else this.box.focus({ preventScroll: true });
    this.onchange(this.state);
  }
  putPanel() { Object.assign(this.box.style, { left: `${this.spotted.x}px`, top: `${this.spotted.y}px` }); }
  shutPanel(focus = true) {
    if (!this.box || this.box.hidden) return;
    this.app.end(); Object.assign(this.app.p, { view: "main", phase: "idle", error: null, draft: null });
    this.box.hidden = true;
    if (this.look.flip) this.cam.hidden = this.hid;
    if (focus) (this.cam.hidden ? this.tray : this.cam).focus({ preventScroll: true });
    this.onchange(this.state);
  }
  dragPanel() {
    let from = null; const f = this.box;
    f.addEventListener("contextmenu", (e) => e.preventDefault());
    f.addEventListener("pointerdown", (e) => { if (e.button || e.target.closest("button, input, select, label")) return; from = { x: e.clientX, y: e.clientY, at: { ...this.spotted }, cam: { ...this.pos } }; f.setPointerCapture(e.pointerId); });
    f.addEventListener("pointermove", (e) => {
      if (!from) return;
      const dx = e.clientX - from.x, dy = e.clientY - from.y;
      this.spotted = { x: from.at.x + dx, y: from.at.y + dy }; this.putPanel();
      if (this.look.flip) { this.pos = { x: from.cam.x + dx, y: from.cam.y + dy }; this.keepIn(); this.place(); }
    });
    for (const t of ["pointerup", "pointercancel"]) f.addEventListener(t, () => { from = null; });
  }
  end() { super.end(); this.shown?.close(); this.app.end(); clearTimeout(this.app.checking); clearTimeout(this.trying); }
}
