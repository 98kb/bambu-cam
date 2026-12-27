// The first run and the printer settings, signed off in VD3: they are in the camera window (look.window).
// It follows SetupDialog, Discovery and Probe in bambu_cam.py. A look supplies only the markup, setup(h).
// The VD3 page still shows two rejected directions with this file; only they use look.steps and look.asks.
import { icon } from "./desktop.js";
import { CameraDesktop } from "./camera.js";

export const VISITS = { first: "First start", later: "Later, from the menu", code: "Later, access code rejected", cert: "Later, certificate changed" };
export const FINDS = { one: "One printer, P1S", x1: "One printer, X1 Carbon", two: "Two printers", moved: "P1S at a new address", none: "No printer" };
export const TESTS = { picture: "A picture", code: "Access code rejected", answer: "Printer does not answer", camera: "Camera does not open (X1)", broke: "Connection stops", slow: "No picture in 20 s (4 s here)" };
export const defaults = { visit: "first", finds: "one", test: "picture", slicer: true };

// invented addresses and code
const CODE = "12345678", P1S = { name: "P1S", ip: "192.168.1.50" }, X1 = { name: "X1 Carbon", ip: "192.168.1.64" };
const MINI = { name: "A1 mini", ip: "192.168.1.61" }, MOVED = { name: "P1S", ip: "192.168.1.73" };
const NETWORK = { one: [P1S], x1: [X1], two: [P1S, MINI], moved: [MOVED], none: [] };
const PICTURE = new URL("pictures/entry-level.jpg", import.meta.url).href;
const shown = (d) => `${d.name} · ${d.ip}`;
const PATH = "On the printer screen: Settings → Network (WLAN) → Access Code.";

export const blank = { visit: "first", searching: false, found: [], text: "", picked: null, code: "", filled: false, phase: "idle", error: "", need: "", typing: false };
const known = { text: shown(P1S), picked: P1S, found: [P1S], code: CODE };
/** Each state, grouped by the surface that needs a verdict. */
export const STATES = [
  ["Printer search and choice", [
    ["Searching", { searching: true, view: "printer" }],
    ["One printer found", { ...known, filled: true, view: "printer" }],
    ["Two printers found", { ...known, filled: true, found: [P1S, MINI], view: "printer" }],
    ["No printer found", { view: "printer", typing: true }],
  ]],
  ["Access code and hints", [
    ["Code found in Bambu Studio", { ...known, filled: true, view: "code" }],
    ["No saved code", { ...known, code: "", view: "code" }],
    ["X1 printers", { text: shown(X1), picked: X1, found: [X1], view: "code" }],
    ["Connect without a code", { ...known, code: "", need: "code", view: "code" }],
  ]],
  ["Connection test and first picture", [
    ["Connecting", { ...known, phase: "busy", view: "test" }],
    ["First picture", { ...known, phase: "done", view: "test" }],
  ]],
  ["Each error, and saving without a picture", [
    ["Access code rejected", { ...known, phase: "failed", error: "code", view: "code" }],
    ["Printer does not answer", { ...known, phase: "failed", error: "answer", view: "test" }],
    ["Camera does not open (X1)", { ...known, text: shown(X1), picked: X1, found: [X1], phase: "failed", error: "camera", view: "code" }],
    ["Connection stops", { ...known, phase: "failed", error: "broke", view: "test" }],
    ["No picture in 20 seconds", { ...known, phase: "failed", error: "slow", view: "test" }],
  ]],
  ["Later visits and the changed certificate", [
    ["Later, from the menu", { ...known, visit: "later", works: true, view: "code" }],
    ["The printer has a new address", { ...known, visit: "later", text: P1S.ip, picked: null, found: [MOVED], view: "printer" }],
    ["Later, access code rejected", { ...known, visit: "code", phase: "failed", error: "code", view: "code" }],
    ["Later, certificate changed", { ...known, visit: "cert", phase: "failed", error: "cert", view: "code" }],
  ]],
];

let serial = 0;
const PRINTER = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3.5h16v17H4ZM4 8h16M10.5 8v3.5L12 13l1.5-1.5V8M7.5 17h9"/></svg>';
const pieces = () => {
  const n = ++serial, text = (key, tag = "span", more = "") => `<${tag} class="${key}" data-t="${key}" ${more}></${tag}>`;
  return {
    text, icon,
    title: `<h2 id="setup-${n}" data-t="title" tabindex="-1"></h2>`,
    sub: text("sub", "p"),
    printer: `<div class="field printer"><label for="sp-${n}">Printer</label>
      <div class="well"><input id="sp-${n}" name="printer" autocomplete="off" spellcheck="false" role="combobox" aria-autocomplete="none" aria-expanded="false" aria-controls="sl-${n}" aria-describedby="sf-${n}">
        <button type="button" class="open" data-act="list" aria-label="Show printers" tabindex="-1">${icon("down")}</button></div>
      <ul class="list" id="sl-${n}" role="listbox" aria-label="Printers" hidden></ul></div>${text("find", "p", `id="sf-${n}" role="status"`)}`,
    address: `<div class="field printer address"><label for="sp-${n}">Printer address</label>
      <div class="well"><input id="sp-${n}" name="printer" autocomplete="off" spellcheck="false"></div></div>`,
    rows: `<ul class="rows" aria-label="Printers"></ul>${text("find", "p", 'role="status"')}`,
    chosen: `<p class="chosen">${PRINTER}${text("chosenName", "b")}${text("chosenIp")}<button type="button" data-act="change" class="link">Change printer</button></p>`,
    code: `<div class="field code"><label for="sc-${n}">Access code</label>
      <div class="well"><input id="sc-${n}" name="code" type="password" placeholder="8 characters" autocomplete="off" spellcheck="false" aria-describedby="sh-${n}">
        <button type="button" class="eye" data-act="reveal" aria-label="Show access code" title="Show access code">${icon("eye")}</button></div></div>`,
    hint: text("hint", "p", `id="sh-${n}"`),
    error: `<div class="err" role="alert"><p class="red" data-t="errTitle"></p><p data-t="errTodo"></p></div>`,
    later: text("saving", "p"),
    pane: `<div class="pane" tabindex="-1"><img alt="Picture from the printer" src="${PICTURE}"><p class="tag" role="status"><i class="lamp"></i><span data-t="tag"></span></p><p class="wait" data-t="wait"></p><div class="err" role="alert"><p class="red" data-t="errTitle"></p><p data-t="errTodo"></p><p class="saving" data-t="saving"></p></div></div>`,
    search: '<button type="button" class="search" data-act="search">Search again</button>',
    save: '<button type="button" class="save" data-act="save">Save without a picture</button>',
    cancel: '<button type="button" class="cancel" data-act="cancel" data-t="cancel"></button>',
    go: '<button type="submit" class="go" data-t="go"></button>',
  };
};

export class Setup {
  /** `frozen` shows one state and does nothing. */
  constructor(el, look, world, { model, frozen, close = () => {}, done = () => {} } = {}) {
    Object.assign(this, { el, look, world, frozen, close, done, config: { ip: P1S.ip, code: CODE }, m: { ...blank, ...model } });
    el.className = `setup setup-${look.key}`; el.noValidate = true;
    el.innerHTML = look.setup(pieces());
    el.setAttribute("aria-labelledby", el.querySelector("h2").id);
    el.setAttribute("role", "dialog");
    this.printer = el.elements.printer; this.code = el.elements.code; this.list = el.querySelector(".list"); this.rows = el.querySelector(".rows");
    if (frozen) el.inert = true; else this.wire();
    this.render();
  }

  // --- start, search and choice ---

  /** `saved` is the config: the address and the code. `works` is true when its picture is live now. */
  start(visit, saved = { ip: P1S.ip, code: CODE }, works = false) {
    this.end();
    this.m = { ...blank, visit };
    this.failed = false; this.rejected = null;
    if (visit !== "first") Object.assign(this.m, { text: saved.ip, code: saved.code, view: "code" }, visit === "later" ? { works } : { phase: "failed", error: visit });
    else this.m.view = "printer";
    if (visit === "code") this.rejected = saved.code;
    this.config = saved;
    this.search();
    this.focusFor();
  }
  search() {
    if (this.m.searching) return;
    clearTimeout(this.finding);
    this.set({ searching: true, found: [] });
    const all = [...NETWORK[this.world.finds]], next = () => {
      const d = all.shift();
      if (d) { this.found(d); this.finding = setTimeout(next, 700); } else {
        this.set({ searching: false, typing: this.m.typing || !this.m.found.length });
        if (this.look.steps && this.view() === "printer" && !this.m.found.length) this.focusFor();
      }
    };
    this.finding = setTimeout(next, 1500);
  }
  found(d) {
    const free = !this.m.text.trim(), same = this.m.text.trim() === d.ip;
    this.set({ found: [...this.m.found, d] });
    if (same) this.set({ text: shown(d), picked: d });              // the saved address now has a name
    else if (free && !this.look.steps && this.m.phase === "idle") {
      const here = document.activeElement === this.printer;
      this.choose(d);
      if (here) (this.m.code ? this.go() : this.code).focus({ preventScroll: true });
    }
  }
  saved(d) { return this.world.slicer && d !== MINI ? CODE : ""; }
  choose(d) {
    const code = this.saved(d), m = this.m, replace = !m.code || m.filled || m.code === code;   // never replace a code that the user typed
    this.set({ text: shown(d), picked: d, need: "", phase: "idle", error: "", ...(replace ? { code, filled: Boolean(code) } : { filled: false }) });
  }

  // --- test and save ---

  submit() {
    const m = this.m;
    if (m.phase === "busy") return;
    if (m.phase === "done") return this.finish(null);
    if (!m.text.trim()) { this.set({ need: "printer" }); return this.printer.focus(); }
    if (this.look.steps && this.view() === "printer") { this.set({ view: "code", picked: null, need: "" }); return this.focusFor(); }
    if (!m.code.trim()) { this.set({ need: "code" }); return this.code.focus(); }
    this.set({ phase: "busy", error: "", need: "", view: "test" });
    if (this.look.steps) this.focusFor();
    if (this.look.window) this.el.querySelector(".pane").focus({ preventScroll: true });   // the form goes away; Esc must still work
    const { test } = this.world, code = m.code.trim();
    // a wrong code fails until it changes; each other failure happens one time, so that Try again can be judged
    const fails = this.rejected ? code === this.rejected : test !== "picture" && !this.failed;
    const error = this.rejected ? "code" : test;
    this.testing = setTimeout(() => {
      if (!fails) { this.rejected = null; return this.arrive(); }
      this.failed = true;
      if (error === "code") this.rejected = code;
      this.set({ phase: "failed", error, view: ["code", "camera"].includes(error) ? "code" : "test" });
      this.focusFor();
    }, error === "slow" && fails ? 4000 : 1700);
  }
  arrive() {
    this.set({ phase: "done", view: "test" });
    if (this.look.asks) this.go().focus(); else this.testing = setTimeout(() => this.finish(null), this.look.window ? 900 : 1600);
  }
  finish(error) { this.end(); this.done(error, { ip: this.ip(), code: this.m.code.trim() }); }
  end() { clearTimeout(this.finding); clearTimeout(this.testing); }

  // --- what it says ---

  view() { return this.m.view || "printer"; }
  ip() { return this.m.picked && this.m.text === shown(this.m.picked) ? this.m.picked.ip : this.m.text.split("·").pop().trim(); }
  words() {
    const m = this.m, first = m.visit === "first", n = m.found.length, x1 = m.picked === X1, view = this.view(), steps = this.look.steps;
    const other = n && !first && !m.found.some((d) => d.ip === this.ip());
    const find = m.need === "printer" ? "Choose a printer, or type its address."
      : !n && m.searching ? "Searching your network…"
      : !n ? (this.look.window ? "No printer found. Check that it is on, and on the same network. Or type its address." : "No printer found. Check that it is on, or type its address.")
      : steps ? (m.searching ? "Still searching…" : "")
      : other ? `Not at this address. The search found ${shown(m.found[0])}.`
      : n > 1 ? `${n} printers found. Check that this is the right one.` : "Found on your network.";
    const err = {
      code: ["The printer rejected this access code.", "Enter the code that its screen shows now."],
      answer: [`No printer answered at ${this.ip()}.`, "Check that it is on, and that the address is right."],
      camera: ["The camera did not open.", "Check the access code, and turn on LAN Mode Liveview on the printer."],
      broke: ["The connection to the printer stopped.", "Try again. Reason: connection reset by peer."],
      slow: ["No picture came in 20 seconds.", "The printer answered. Try again."],
      cert: ["The printer’s certificate has changed.", "It can be a different printer, or yours after a reset. No access code was sent."],
    }[m.error] || ["", ""];
    const stepTitle = { printer: "Choose your printer", code: "Enter the access code", test: { busy: "Connecting…", done: "Connected", failed: "No picture yet" }[m.phase] || "" }[view];
    return {
      title: steps ? (first || view !== "code" ? stepTitle : "Printer settings") : first ? "Connect your printer" : "Printer settings",
      sub: steps && view === "test" ? { busy: "This can take 20 seconds.", done: "Is this your printer? The camera window shows this picture.", failed: "" }[m.phase]
        : steps && view === "code" && first ? "Bambu Cam uses it to get the picture from your printer."
        : first ? "Your printer and this computer must be on the same network." : view === "printer" && steps ? "Your printer and this computer must be on the same network." : "Choose another printer, or enter a new access code.",
      find,
      hint: m.need === "code" ? `Enter the access code. ${PATH}` : m.filled ? `Filled in from Bambu Studio.${x1 ? " Also turn on LAN Mode Liveview on the printer." : ""}` : PATH + (x1 ? " Also turn on LAN Mode Liveview there." : ""),
      errTitle: err[0], errTodo: err[1], saving: this.savable() ? "Or save now. Bambu Cam then keeps trying." : "",
      wait: m.phase === "busy" && !steps ? "This can take 20 seconds." : m.phase === "idle" && !this.live() ? "The picture shows here." : "",
      tag: m.phase === "busy" ? "Connecting…" : m.phase === "done" ? "Connected" : "Live now",
      chosenName: m.picked?.name || "Printer", chosenIp: this.ip(),
      cancel: first ? "Quit" : "Cancel",
      go: m.phase === "busy" ? "Connecting…" : m.phase === "done" && this.look.asks ? "Open the camera window" : m.error === "cert" ? "Trust and connect" : m.phase === "failed" ? "Try again" : steps && view === "printer" ? "Next" : "Connect",
    };
  }
  savable() { return this.m.phase === "failed" && this.m.error !== "cert"; }
  /** The settings of a printer that works show its picture until something changes. */
  live() { return this.m.works && this.m.phase === "idle" && this.ip() === this.config.ip && this.m.code === this.config.code; }

  set(change) { Object.assign(this.m, change); this.render(); }
  render() {
    const m = this.m, w = this.words(), el = this.el, busy = m.phase === "busy", done = m.phase === "done", view = this.view();
    Object.assign(el.dataset, { visit: m.visit, phase: m.phase, view, need: m.need, error: m.error, picture: done || this.live() ? "yes" : "no" });
    for (const n of el.querySelectorAll("[data-t]")) if (n.textContent !== (w[n.dataset.t] ?? "")) n.textContent = w[n.dataset.t] ?? "";
    for (const [input, value] of [[this.printer, m.text], [this.code, m.code]]) { if (input.value !== value) input.value = value; input.readOnly = busy || done; }
    this.printer.placeholder = this.look.steps ? "192.168.1.50" : m.searching ? "Searching…" : m.found.length ? "Pick a printer or type its address" : "Address, such as 192.168.1.50";
    const off = (q, on) => el.querySelectorAll(q).forEach((b) => (on ? b.setAttribute("aria-disabled", "true") : b.removeAttribute("aria-disabled")));
    off(".search", m.searching || busy || done); off(".go", busy || (done && !this.look.asks)); off(".link, .open", busy || done);
    el.querySelector(".save").hidden = !this.savable();
    el.querySelectorAll(".err").forEach((n) => { n.hidden = !m.error; });
    if (this.rows) {
      const html = m.found.map((d, i) => `<li><button type="button" data-act="row" data-i="${i}">${PRINTER}<b>${d.name}</b><span>${d.ip}</span>${icon("down")}</button></li>`).join("");
      if (this.rows.dataset.n !== html) { this.rows.dataset.n = html; this.rows.innerHTML = html; }
      el.querySelector(".address").hidden = !m.typing;
      el.querySelector(".type").hidden = m.typing;
      el.querySelector(".go").hidden = view === "printer" && !m.typing;
    }
    if (this.list && !this.list.hidden) this.showList(true);
  }

  // --- behaviour ---

  go() { return this.el.querySelector(".go"); }
  /** Put the focus on the thing to do next. */
  focusFor() {
    const m = this.m, view = this.view(), to = (n) => n?.focus({ preventScroll: true });
    if (this.look.steps) {
      if (view === "printer") return to(m.typing ? this.printer : this.el.querySelector(".rows button") || this.el.querySelector("h2"));
      if (view === "test") return to(m.phase === "failed" ? this.go() : this.el.querySelector("h2"));
    }
    if (m.error === "code") { to(this.code); return this.code.select(); }
    if (m.error === "answer") { to(this.printer); return this.printer.select(); }
    if (m.error) return to(this.go());
    to(m.visit === "first" && !m.text ? this.printer : this.code);
  }
  showList(on) {
    this.list.hidden = !on;
    this.printer.setAttribute("aria-expanded", on);
    if (!on) { this.at = -1; this.printer.removeAttribute("aria-activedescendant"); return; }
    const { found, text } = this.m;
    this.list.innerHTML = found.length ? found.map((d, i) => `<li role="option" id="${this.list.id}-${i}" data-act="row" data-i="${i}" aria-selected="${shown(d) === text}" ${i === this.at ? 'class="at"' : ""}><b>${d.name}</b><span>${d.ip}</span></li>`).join("")
      : `<li class="no">${this.m.searching ? "Searching your network…" : "No printer found"}</li>`;
    if (this.at >= 0) this.printer.setAttribute("aria-activedescendant", `${this.list.id}-${this.at}`);
  }
  pick(i) {
    const d = this.m.found[i];
    if (this.list) this.showList(false);
    this.choose(d);
    if (!this.look.steps) return (this.m.code ? this.go() : this.code).focus();
    this.set({ view: "code", typing: false });
    if (this.m.filled && this.m.visit === "first") this.submit(); else this.focusFor();   // the slicer has the code: connect at once
  }
  act(what, b) {
    if (b.getAttribute("aria-disabled") === "true") return;
    if (what === "search") this.search();
    if (what === "cancel") { this.end(); this.close(); }
    if (what === "save") this.finish(this.m.error);
    if (what === "list") { this.at = -1; this.showList(this.list.hidden); this.printer.focus(); }
    if (what === "row") this.pick(+b.dataset.i);
    if (what === "change") { this.set({ view: "printer", phase: "idle", error: "", need: "" }); this.focusFor(); }
    if (what === "type") { this.set({ typing: true, text: "" }); this.printer.focus(); }
    if (what === "reveal") {
      const show = this.code.type === "password", text = show ? "Hide access code" : "Show access code";
      this.code.type = show ? "text" : "password";
      b.setAttribute("aria-label", text); b.title = text; b.classList.toggle("on", show);
    }
  }
  wire() {
    this.el.addEventListener("click", (e) => { const b = e.target.closest("[data-act]"); if (b) this.act(b.dataset.act, b); else if (this.list && !e.target.closest(".printer")) this.showList(false); });
    this.el.addEventListener("submit", (e) => { e.preventDefault(); this.submit(); });
    const typed = (change) => this.set({ ...change, need: "", ...(["failed"].includes(this.m.phase) ? { phase: "idle", error: "" } : {}) });
    this.printer.addEventListener("input", () => typed({ text: this.printer.value, picked: null }));
    this.code.addEventListener("input", () => typed({ code: this.code.value, filled: false }));
    this.el.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      if (this.list && !this.list.hidden) this.showList(false); else { this.end(); this.close(); }
    });
    if (!this.list) return;
    this.printer.addEventListener("keydown", (e) => {
      const n = this.m.found.length;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (this.printer.readOnly) return;
        this.at = n ? ((this.list.hidden ? -1 : this.at) + (e.key === "ArrowDown" ? 1 : -1) + n) % n : -1;
        if (this.list.hidden && e.key === "ArrowUp") this.at = n - 1;
        this.showList(true);
      } else if (e.key === "Enter" && !this.list.hidden && this.at >= 0) { e.preventDefault(); this.pick(this.at); }
    });
    this.printer.addEventListener("blur", () => setTimeout(() => { if (!this.list.contains(document.activeElement)) this.showList(false); }, 120));
  }
}

/** The desktop with the camera window, and the setup in the place of the VD1 dialog. The visit "none" opens no setup. */
export class SetupDesktop extends CameraDesktop {
  constructor(el, look, state, world, onchange) {
    super(el, look, state, onchange);
    this.world = world;
    this.dialog.remove();
    this.form = el.appendChild(document.createElement("form"));
    this.setup = new Setup(this.form, look, world, { close: () => this.shut(), done: (error, saved) => { this.saved = saved; this.finish(error); } });
    this.start = el.querySelector("[data-do=show]"); this.menu = el.querySelector("[data-do=settings]");
    this.drag();
    if (world.visit === "none") { this.form.hidden = this.start.hidden = true; this.menu.hidden = false; } else this.begin(world.visit);
  }
  /** The camera window as it is when the settings open. */
  begin(visit) {
    const bad = visit === "code" || visit === "cert", away = visit === "later" && this.world.finds === "moved";
    this.saved = undefined; this.pos = null; this.home = null; this.spot = null; this.form.style.translate = "";
    this.cam.hidden = visit === "first";
    this.set({ picture: "entry", dismissed: false, width: 480, status: bad || away ? "offline" : "printing", why: bad ? visit : "answer" });
    this.open(visit);
  }
  open(visit) {
    this.form.hidden = false; this.menu.hidden = this.start.hidden = true;
    if (this.look.window) {                       // the setup is the camera window
      if (visit !== "first" && this.state.width !== 480) { this.was = this.state.width; this.resize(480, false); }
      this.cam.hidden = true;
      Object.assign(this.form.style, { left: `${this.pos.x}px`, top: `${this.pos.y}px` });
    }
    this.setup.start(visit, this.saved, this.state.status !== "offline" && this.state.status !== "connecting");
    this.onchange(this.state);
  }
  shut() {
    this.form.hidden = true;
    if (this.setup.m.visit === "first") {         // Quit: no window and no tray icon stay
      this.start.textContent = "Start Bambu Cam"; this.start.hidden = false; this.start.focus({ preventScroll: true });
      return this.onchange(this.state);
    }
    this.leave();
  }
  finish(error) {
    this.form.hidden = true;
    this.set({ status: { code: "offline", answer: "offline" }[error] || (error ? "connecting" : "printing"), why: error === "code" ? "code" : "answer" });
    this.leave();
  }
  leave() {
    this.cam.hidden = false; this.menu.hidden = false; this.start.hidden = true;
    if (this.was) { this.resize(this.was, true); this.was = null; }
    this.cam.focus({ preventScroll: true });
    this.onchange(this.state);
  }
  act(what, b) {
    if (what === "settings" || what === "printer") return this.open(this.state.status === "offline" && this.state.why !== "answer" ? this.state.why : "later");
    if (what === "show" && this.setup.m.visit === "first" && this.menu.hidden) return this.begin("first");
    super.act(what, b);
    if (what === "close") { this.start.textContent = "Show the camera window"; }
  }
  place() {
    const { w, h } = this.size();
    this.pos ??= { x: this.el.clientWidth - w - 24, y: this.el.clientHeight - h - 24 };
    super.place();
  }
  drag() {
    let from = null; const f = this.form;
    f.addEventListener("pointerdown", (e) => { if (e.button || e.target.closest("button, input, .list, label")) return; from = { x: e.clientX, y: e.clientY, at: this.look.window ? { ...this.pos } : this.spot || { x: 0, y: 0 } }; f.setPointerCapture(e.pointerId); });
    f.addEventListener("pointermove", (e) => {
      if (!from) return;
      const at = { x: from.at.x + e.clientX - from.x, y: from.at.y + e.clientY - from.y };
      if (this.look.window) { this.pos = at; this.keepIn(); Object.assign(f.style, { left: `${this.pos.x}px`, top: `${this.pos.y}px` }); this.place(); } else { this.spot = at; f.style.translate = `${at.x}px ${at.y}px`; }
    });
    for (const t of ["pointerup", "pointercancel"]) f.addEventListener(t, () => { from = null; });
  }
  end() { super.end(); this.setup.end(); }
}
