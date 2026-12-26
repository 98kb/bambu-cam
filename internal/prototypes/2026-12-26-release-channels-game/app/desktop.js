// The shared desktop: a stand-in for the user's screen with the camera window and the dialogs.
// It holds state and behaviour. A look supplies the markup and the style:
//   { id, name, camera(h), dialog(h) }   h has the pieces below.
// Markup marks live values with data-t="key" (text) and data-do="action" (buttons).

const PICTURES = {
  bright: { label: "Bright chamber", src: "bright-chamber.jpg", job: "Twisted planter" },
  dark: { label: "Dark chamber", src: "dark-chamber.jpg", job: "Battery sled" },
  pale: { label: "Pale print", src: "pale-print.jpg", job: "Drawer organiser with extra deep trays" },
  failed: { label: "Failed print", src: "failed-print.jpg", job: "Phone stand" },
  entry: { label: "Entry-level camera", src: "entry-level.jpg", job: "Benchy" },
  moving: { label: "Entry-level camera, moving", src: "entry-level.webm", job: "Benchy" },
};
const STATUSES = {
  printing: "Printing", suspected: "Possible spaghetti", paused: "Paused", failed: "Failed",
  finished: "Finished", offline: "No connection",
};
const STEPS = { search: "Searching", ready: "Filled in", busy: "Connecting", wrong: "Wrong access code", done: "Connected" };
const HOME = new URL("pictures/", import.meta.url).href;

const PATHS = {
  light: '<path class="body" d="M12 3a6 6 0 0 0-3.7 10.7c.7.6 1 1.3 1 2.1h5.4c0-.8.3-1.5 1-2.1A6 6 0 0 0 12 3Z"/><path d="M9.6 19h4.8M10.6 21.5h2.8"/>',
  pin: '<path class="body" d="M9 3.5h6l-.8 6.2 3.3 3v1.8h-11v-1.8l3.3-3Z"/><path d="M12 14.5v6"/>',
  size: '<path d="M14 4.5h5.5V10M19.5 4.5 13.5 10.5M10 19.5H4.5V14M4.5 19.5l6-6"/>',
  close: '<path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>',
  nozzle: '<path class="body" d="M8 3h8v6l3 2.5-7 5.5-7-5.5L8 9Z"/><path d="M12 19.5v2"/>',
  bed: '<path d="M3 19h18M7 15c-2-2 2-4 0-6.5M12 15c-2-2 2-4 0-6.5M17 15c-2-2 2-4 0-6.5"/>',
  eye: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>',
  down: '<path d="m6 9.5 6 6 6-6"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
};
export const icon = (name) => `<svg class="i i-${name}" viewBox="0 0 24 24" aria-hidden="true">${PATHS[name]}</svg>`;

const BUTTONS = { light: "Chamber light", pin: "Keep on top", size: "Change size", close: "Hide to tray" };
const button = (name) => `<button type="button" data-do="${name}" aria-label="${BUTTONS[name]}" title="${BUTTONS[name]}">${icon(name)}</button>`;

let serial = 0;
const pieces = () => {
  const n = ++serial;
  return {
    icon,
    text: (key, tag = "span", cls = key) => `<${tag} class="${cls}" data-t="${key}"></${tag}>`,
    buttons: (...names) => (names.length ? names : ["light", "pin", "size", "close"]).map(button).join(""),
    dismiss: '<button type="button" class="dismiss" data-do="dismiss">Not a failure</button>',
    title: `<h2 id="title-${n}">Connect your printer</h2>`,
    sub: '<p class="sub">Your printer and this computer must be on the same network.</p>',
    printer: `<div class="field printer"><label for="printer-${n}">Printer</label>
      <div class="well"><input id="printer-${n}" name="printer" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-controls="list-${n}">
        <button type="button" data-do="list" aria-label="Show printers">${icon("down")}</button></div>
      <ul class="list" id="list-${n}" role="listbox" hidden></ul></div>`,
    rescan: '<button type="button" class="rescan" data-do="rescan" data-t="rescan"></button>',
    code: `<div class="field code"><label for="code-${n}">Access code</label>
      <div class="well"><input id="code-${n}" name="code" type="password" placeholder="8 characters" autocomplete="off" aria-describedby="hint-${n}">
        <button type="button" data-do="reveal" aria-label="Show access code">${icon("eye")}</button></div></div>`,
    hint: `<p class="hint" id="hint-${n}">On the printer screen: Settings → Network (WLAN) → Access Code.</p>`,
    preview: '<div class="preview"><img alt="First picture from the printer"><p role="status" data-t="message"></p></div>',
    cancel: '<button type="button" class="cancel" data-do="cancel">Cancel</button>',
    connect: '<button type="submit" class="connect" data-t="connect"></button>',
  };
};

const long = (m) => {
  const h = Math.floor(m / 60), r = m % 60, min = `${r} ${r === 1 ? "minute" : "minutes"}`;
  return h ? `${h} ${h === 1 ? "hour" : "hours"}${r ? ` ${min}` : ""}` : min;
};
const short = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`);

export const defaults = {
  picture: "bright", status: "printing", percent: 58, light: true, pin: true, width: 480,
  theme: "light", sheet: "follow", step: "ready", keep: false, dismissed: false,
};

export class Desktop {
  constructor(el, look, state, onchange = () => {}) {
    Object.assign(this, { el, look, onchange, state: { ...defaults, ...state } });
    el.className = `desktop look-${look.id} ${look.family || ""}`;
    el.innerHTML = `
      <div class="paper" aria-hidden="true"><div class="paper-bar"><i></i><i></i><i></i></div><div class="paper-text">
        <h3>Spring garden notes</h3><p>Start the tomatoes indoors in the last week of February. The south window gets six hours of sun, so two trays fit.</p>
        <p>The planters on the balcony need drainage. Print three in PETG: PLA goes soft in the July sun.</p><p>Order seeds before the end of January. Last year the good ones were gone by the second week.</p>
        <p>Move the rain barrel closer to the shed, and check the hose connector before the first warm day.</p></div></div>
      <section class="cam" style="--w:${this.state.width}px" aria-label="Bambu Cam camera window" tabindex="0"><div class="frame"><img alt="Camera picture of the print"><video muted loop playsinline hidden></video></div>
        <div class="ui"></div></section>
      <form class="dialog" role="dialog" novalidate></form>
      <button type="button" class="again" data-do="show" hidden>Show the camera window</button>
      <button type="button" class="again second" data-do="settings" hidden>Printer settings…</button>`;
    this.cam = el.querySelector(".cam");
    this.dialog = el.querySelector(".dialog");
    this.cam.querySelector(".ui").innerHTML = look.camera(pieces());
    this.dialog.innerHTML = look.dialog(pieces());
    this.dialog.setAttribute("aria-labelledby", this.dialog.querySelector("h2").id);
    this.printer = this.dialog.elements.printer;
    this.code = this.dialog.elements.code;
    this.list = this.dialog.querySelector(".list");
    this.wire();
    this.enter(this.state.step);
    this.render();
  }

  set(change) {
    const step = change.step && change.step !== this.state.step;
    if (change.status || change.picture) change.dismissed = false;
    Object.assign(this.state, change);
    if (step) this.enter(change.step);
    this.render();
    this.onchange(this.state);
  }

  // --- what each surface says ---

  words() {
    const s = this.state, left = Math.round((100 - s.percent) * 1.0) || 1;
    const status = s.status === "suspected" && s.dismissed ? "printing" : s.status;
    const active = status === "printing" || status === "suspected";
    const step = s.step;
    return {
      status, left,
      state: { offline: "No connection", suspected: "Printing" }[status] || STATUSES[status],
      sentence: {
        printing: `${long(left)} left`, suspected: "Possible spaghetti", paused: `Paused at ${s.percent}%`,
        failed: `The print failed at ${s.percent}%`, finished: "Your print is finished", offline: "No contact with the printer",
      }[status],
      full: {
        printing: `Printing, ${long(left)} left`, suspected: "Possible spaghetti", paused: `Paused at ${s.percent}%`,
        failed: `The print failed at ${s.percent}%`, finished: "Your print is finished", offline: "No contact with the printer",
      }[status],
      detail: status === "offline" ? "Trying again in 8 seconds" : `${PICTURES[s.picture].job}, ${s.percent}%`,
      time: active || status === "paused" ? short(left) : "",
      timeleft: active || status === "paused" ? `${short(left)} left` : { failed: "Stopped", finished: "Ready", offline: "Retry in 8 s" }[status],
      big: active || status === "paused" ? String(left) : { finished: "100", failed: String(s.percent), offline: "–" }[status],
      unit: active || status === "paused" ? "min left" : { finished: "% done", failed: "% done", offline: "no contact" }[status],
      glance: active ? `${short(left)} left` : { paused: `Paused at ${s.percent}%`, failed: `Failed at ${s.percent}%`, finished: "Finished", offline: "No connection" }[status],
      job: status === "offline" ? "" : PICTURES[s.picture].job, percent: status === "offline" ? "" : `${s.percent}%`, model: "P1S",
      nozzle: status === "offline" ? "–" : ["finished", "failed"].includes(status) ? "31°" : "220°", bed: status === "offline" ? "–" : ["finished", "failed"].includes(status) ? "28°" : "55°",
      live: status === "offline" ? "OFFLINE" : "LIVE", alert: "Possible spaghetti",
      rescan: step === "search" ? "Searching…" : "Search again",
      connect: { wrong: "Save anyway", busy: "Connecting…" }[step] || "Connect",
      message: {
        search: "Pick your printer and enter its access code.", ready: "Pick your printer and enter its access code.",
        busy: "Connecting to the camera…", wrong: "The printer rejected this access code.", done: "Connected",
      }[step],
    };
  }

  render() {
    const s = this.state, w = this.words();
    for (const node of this.el.querySelectorAll("[data-t]")) {
      const text = w[node.dataset.t] ?? "";
      if (node.textContent !== text) node.textContent = text;
    }
    Object.assign(this.el.dataset, { theme: s.theme, sheet: s.sheet === "follow" ? s.theme : s.sheet, light: s.light ? "on" : "off", status: w.status, step: s.step });
    this.el.style.setProperty("--pct", s.percent);
    [0, 1, 2, 3].forEach((i) => this.el.style.setProperty(`--f${i}`, w.status === "offline" ? 0 : w.status === "finished" ? 1 : Math.max(0, Math.min(1, (s.percent - i * 25) / 25))));
    this.cam.style.setProperty("--w", `${s.width}px`);
    this.cam.classList.toggle("keep", s.keep);
    const pic = PICTURES[s.picture], img = this.cam.querySelector("img"), video = this.cam.querySelector("video");
    const moving = pic.src.endsWith(".webm");
    img.hidden = moving; video.hidden = !moving;
    if (moving) { if (!video.src) video.src = HOME + pic.src; video.play().catch(() => {}); } else { video.pause(); img.src = HOME + pic.src; }
    for (const [name, on] of [["light", s.light], ["pin", s.pin]])
      this.cam.querySelectorAll(`[data-do=${name}]`).forEach((b) => b.setAttribute("aria-pressed", on));
    const busy = s.step === "busy";
    this.dialog.querySelectorAll("input, .connect, .rescan").forEach((n) => { n.disabled = busy || (n.matches(".rescan") && s.step === "search"); });
    const shown = this.dialog.querySelector(".preview img");
    if (s.step === "done") shown.src = `${HOME}entry-level.jpg`;
    else shown.removeAttribute("src");
  }

  // --- behaviour ---

  enter(step) {
    clearTimeout(this.timer);
    this.list.hidden = true;
    if (step === "search") {
      this.printer.value = ""; this.code.value = "";
      this.printer.placeholder = "Searching the network…";
      if (!this.frozen) this.timer = setTimeout(() => { this.printer.value = "Workshop P1S · 192.168.1.50"; this.set({ step: "ready" }); this.code.focus({ preventScroll: true }); }, 2600);
    } else {
      this.printer.placeholder = "Pick a printer or type its IP address";
      if (!this.printer.value) this.printer.value = "Workshop P1S · 192.168.1.50";
      if (!this.code.value && step !== "ready") this.code.value = "12345678";
    }
    if (step === "busy" && !this.frozen) this.timer = setTimeout(() => this.set({ step: this.code.value.trim().length === 8 ? "done" : "wrong" }), 1500);
  }

  wire() {
    this.el.addEventListener("click", (e) => {
      const b = e.target.closest("[data-do]");
      if (!b) { if (!e.target.closest(".printer")) this.list.hidden = true; return; }
      this.act(b.dataset.do, b);
    });
    this.dialog.addEventListener("submit", (e) => {
      e.preventDefault();
      if (this.state.step === "wrong") return this.toggle(this.dialog, false);
      this.set({ step: "busy" });
    });
    this.code.addEventListener("input", () => { if (["wrong", "done"].includes(this.state.step)) this.set({ step: "ready" }); });
    this.dialog.addEventListener("keydown", (e) => { if (e.key === "Escape") this.act("cancel"); });
    this.cam.addEventListener("keydown", (e) => { if (e.key === "Escape") this.act("close"); });
    this.cam.addEventListener("dblclick", (e) => { if (!e.target.closest("button")) this.act("size"); });
    this.cam.addEventListener("wheel", (e) => {
      e.preventDefault();
      this.set({ width: Math.round(Math.max(240, Math.min(960, this.state.width * (e.deltaY < 0 ? 1.08 : 1 / 1.08)))) });
    }, { passive: false });
    for (const box of [this.cam, this.dialog]) {
      let from = null;
      box.addEventListener("pointerdown", (e) => {
        if (e.button || e.target.closest("button, input, .list, label")) return;
        from = { x: e.clientX - (box.at?.x || 0), y: e.clientY - (box.at?.y || 0) };
        box.setPointerCapture(e.pointerId);
      });
      box.addEventListener("pointermove", (e) => { if (!from) return; box.at = { x: e.clientX - from.x, y: e.clientY - from.y }; box.style.translate = `${box.at.x}px ${box.at.y}px`; });
      box.addEventListener("pointerup", () => { from = null; });
      box.addEventListener("pointercancel", () => { from = null; });
    }
  }

  toggle(box, on) {
    box.hidden = !on;
    this.el.querySelector(`[data-do=${box === this.cam ? "show" : "settings"}]`).hidden = on;
  }

  act(what, b) {
    const s = this.state;
    if (what === "light" || what === "pin") this.set({ [what]: !s[what] });
    if (what === "size") this.set({ width: s.width < 700 ? 800 : 480 });
    if (what === "close") this.toggle(this.cam, false);
    if (what === "show") this.toggle(this.cam, true);
    if (what === "cancel") this.toggle(this.dialog, false);
    if (what === "settings") { this.toggle(this.dialog, true); this.printer.focus(); }
    if (what === "dismiss") this.set({ dismissed: true });
    if (what === "rescan") this.set({ step: "search" });
    if (what === "reveal") {
      const hidden = this.code.type === "password";
      this.code.type = hidden ? "text" : "password";
      b.setAttribute("aria-label", hidden ? "Hide access code" : "Show access code");
    }
    if (what === "list") {
      const names = ["Workshop P1S · 192.168.1.50", "Shelf A1 mini · 192.168.1.61"];
      this.list.innerHTML = names.map((n) => `<li role="option" aria-selected="${n === this.printer.value}"><button type="button" data-do="choose">${n}</button></li>`).join("");
      this.list.hidden = !this.list.hidden;
      this.printer.setAttribute("aria-expanded", !this.list.hidden);
    }
    if (what === "choose") { this.printer.value = b.textContent; this.list.hidden = true; this.code.focus(); }
  }
}

export const OPTIONS = { picture: Object.fromEntries(Object.entries(PICTURES).map(([k, v]) => [k, v.label])), status: STATUSES, step: STEPS };
