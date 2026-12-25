// The camera window, signed off in VD2, with every state the app has. It extends the desktop.
// The app has two separate connections: the camera picture, and the print data.
import { Desktop, defaults as shared } from "./desktop.js";

export const STATUSES = {
  printing: "Printing", preparing: "Preparing", paused: "Paused", finished: "Finished", failed: "Failed", idle: "Idle",
  suspected: "Possible spaghetti", detached: "Possible detached part",
  silent: "Picture, no print data yet", connecting: "Connecting, no picture yet", lost: "Connection lost, last picture", offline: "No connection, no picture",
};
export const WHY = { answer: "Printer does not answer", code: "Access code rejected", cert: "Certificate changed" };
export const defaults = { ...shared, why: "answer" };

const REASONS = {
  answer: ["The printer does not answer.", "Check that it is on, and on the same network."],
  code: ["The printer rejected the access code.", "Enter the code that its screen shows now."],
  cert: ["The printer's certificate has changed.", "It can be a different printer. No access code was sent."],
};
const svg = (name, body) => `<svg class="i i-${name}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
const GROW = '<path d="M14 4.5h5.5V10M19.5 4.5l-6 6M10 19.5H4.5V14M4.5 19.5l6-6"/>', SHRINK = '<path d="M13.5 5v5.5H19M13.5 10.5l6-6M10.5 19v-5.5H5M10.5 13.5l-6 6"/>';
const nozzle = svg("nozzle", '<path class="body" d="M8 3h8v6l3 2.5-7 5.5-7-5.5L8 9Z"/><path d="M12 19.5v2"/>');
const bed = svg("bed", '<path class="body" d="M3 17.5h18v3H3Z"/><path d="M7 13.5c-2-2 2-4 0-6.5M12 13.5c-2-2 2-4 0-6.5M17 13.5c-2-2 2-4 0-6.5"/>');

// pieces that the directions share
export const lamp = '<i class="lamp"></i>';
export const heat = (h) => `<span class="heat" data-hot="nozzle"><span class="vh">Nozzle</span>${nozzle}${h.text("nozzle")}</span><span class="heat" data-hot="bed"><span class="vh">Bed</span>${bed}${h.text("bed")}</span>`;
export const flag = (h) => `<div class="msg" role="alert">${h.text("alert")}${h.dismiss}</div>`;
export const head = '<i class="hd"><svg viewBox="0 0 22 24" aria-hidden="true"><path class="edge" d="M6 2h10a2 2 0 0 1 2 2v9h-3v2l-3 5h-2l-3-5v-2H4V4a2 2 0 0 1 2-2Z"/><path d="M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"/><circle class="fan" cx="11" cy="7" r="3.5"/><circle cx="11" cy="7" r="1.2"/></svg></i>';
export const bar = '<div class="bar"><b></b></div>';
export const nothing = (h) => `<div class="none"><b data-t="noneTitle"></b><p>${h.text("reason")} ${h.text("todo")}</p>${h.text("retry", "p")}<button type="button" class="fix" data-do="printer">Printer settings…</button></div>`;

const time = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60 ? `${m % 60} min` : ""}`.trim() : `${m} min`);

export class CameraDesktop extends Desktop {
  words() {
    const s = this.state, base = super.words(), alarm = ["suspected", "detached"].includes(s.status);
    const status = alarm && s.dismissed ? "printing" : s.status;
    const left = time(Math.max(1, Math.round((100 - s.percent) * (s.picture === "pale" ? 9 : 1))));
    const running = ["printing", "suspected", "detached"].includes(status);
    const retry = this.retrying ? "Trying again now" : `Next try in ${this.count ?? 8} s`;
    const cold = ["finished", "failed", "idle"].includes(status), data = !["silent", "connecting", "lost", "offline"].includes(status);
    const state = running ? "Printing" : { preparing: "Preparing", paused: "Paused", finished: "Finished", failed: "Failed", idle: "Idle", silent: "Live", connecting: "Connecting…" }[status] || "No connection";
    const job = data && status !== "idle" ? base.job : "";
    return {
      ...base, status, state, job, data, model: data ? "P1S" : "",
      about: job || (data ? "P1S" : ""),                    // the printer stands in when there is no job
      glance: running ? `${left} left` : ["paused", "failed"].includes(status) ? `${state} at ${s.percent}%` : state,
      percent: running || ["paused", "failed", "preparing"].includes(status) ? `${status === "preparing" ? 0 : s.percent}%` : "",
      timeleft: running || status === "paused" ? `${left} left` : status === "failed" ? "done" : "",
      nozzle: !data ? "" : cold ? "31°" : status === "preparing" ? "148°" : "220°", bed: !data ? "" : cold ? "28°" : status === "preparing" ? "41°" : "55°",
      hot: data && !cold, alert: STATUSES[status === "detached" ? "detached" : "suspected"],
      noneTitle: state, reason: status === "offline" ? REASONS[s.why][0] : "", todo: status === "offline" ? REASONS[s.why][1] : "",
      retry: ["offline", "lost"].includes(status) ? retry : "",
    };
  }

  render() {
    super.render();
    const s = this.state, w = this.words();
    if (this.look.solo) this.dialog.hidden = this.el.querySelector(".second").hidden = true;  // the VD2 page has no dialog
    Object.assign(this.el.dataset, { why: s.why, data: w.data ? "yes" : "no" });
    if (w.status === "preparing") this.el.style.setProperty("--pct", 0);
    if (w.status === "finished") this.el.style.setProperty("--pct", 100);
    this.cam.setAttribute("aria-label", ["Bambu Cam", w.state, w.timeleft && w.status !== "failed" ? w.timeleft : ""].filter(Boolean).join(", "));
    this.cam.querySelectorAll(".heat").forEach((n) => n.classList.toggle("hot", w.hot));
    const { large } = this;
    for (const [what, text, keys] of [["light", "Chamber light"], ["pin", "Keep on top"], ["size", large ? "Make smaller" : "Make larger", "+ and −"], ["close", "Hide to tray", "Esc"]])
      this.cam.querySelectorAll(`[data-do=${what}]`).forEach((b) => {
        b.setAttribute("aria-label", text); b.title = keys ? `${text} (${keys})` : text;
        if (what === "size" && b.dataset.large !== String(large)) { b.dataset.large = large; b.innerHTML = svg("size", large ? SHRINK : GROW); }
        if (what === "light") b.hidden = !w.data;
      });
    this.place();
    this.tick(["offline", "lost"].includes(w.status));
  }

  // --- the pause between two tries counts down ---
  tick(on) {
    if (!on || this.still) { clearInterval(this.clock); this.clock = this.count = null; this.retrying = false; return; }
    if (this.clock) return;
    this.count = 8;
    this.clock = setInterval(() => {
      if (this.retrying) { this.retrying = false; this.count = 8; } else if (--this.count < 1) this.retrying = true;
      const text = this.words().retry;
      this.el.querySelectorAll("[data-t=retry]").forEach((n) => { n.textContent = text; });
    }, 1000);
  }

  // --- place and size: the corner nearest to the edge of the screen stays where it is ---
  size() { return { w: this.state.width, h: Math.round((this.state.width * 9) / 16) }; }
  place() {
    const { w, h } = this.size(), W = this.el.clientWidth, H = this.el.clientHeight;
    // the app starts at the bottom right; beside a dialog, the window starts on the left
    this.pos ??= this.still ? { x: 28, y: 22 } : this.look.solo ? { x: W - w - 24, y: H - h - 24 } : { x: W * 0.05, y: H * 0.24 };
    Object.assign(this.cam.style, { left: `${this.pos.x}px`, top: `${this.pos.y}px` });
  }
  resize(to, glide) {
    const old = this.size(), W = this.el.clientWidth, H = this.el.clientHeight;
    const width = Math.round(Math.max(240, Math.min(1920, W - 32, to)));
    const h = Math.round((width * 9) / 16);
    if (this.pos && !this.still) {
      if (this.pos.x + old.w / 2 > W / 2) this.pos.x += old.w - width;
      if (this.pos.y + old.h / 2 > H / 2) this.pos.y += old.h - h;
      this.keepIn(width, h);
    }
    this.cam.classList.toggle("glide", glide);
    this.set({ width });
  }
  /** Large, and back to the same place and size as before, if nobody moved the window. */
  get large() { return this.state.width >= 700; }
  toggleSize() {
    const { width } = this.state;
    if (!this.large) {
      const from = { ...this.pos, width };
      this.resize(960, true);
      this.home = { from, at: { ...this.pos } };
      return;
    }
    const { from, at } = this.home || {};
    this.home = null;
    if (at?.x !== this.pos.x || at?.y !== this.pos.y) return this.resize(480, true);
    this.pos = { x: from.x, y: from.y };
    this.cam.classList.add("glide");
    this.set({ width: from.width });
  }
  keepIn(w = this.size().w, h = this.size().h) {
    this.pos.x = Math.max(0, Math.min(this.el.clientWidth - w, this.pos.x));
    this.pos.y = Math.max(0, Math.min(this.el.clientHeight - h, this.pos.y));
  }

  wire() {
    const only = (type, run) => this.cam.addEventListener(type, (e) => { if (run(e) !== false) e.stopImmediatePropagation(); }, { capture: true, passive: false });
    let from = null;
    only("wheel", (e) => { if (this.still) return; e.preventDefault(); this.resize(this.state.width * (e.deltaY < 0 ? 1.1 : 1 / 1.1), false); });
    only("dblclick", (e) => { if (!e.target.closest("button")) this.act("size"); });
    only("pointerdown", (e) => {
      if (e.button || this.still || e.target.closest("button")) return;
      from = { x: e.clientX - this.pos.x, y: e.clientY - this.pos.y };
      this.cam.classList.remove("glide");
      this.cam.setPointerCapture(e.pointerId);
    });
    only("pointermove", (e) => { if (!from) return; this.pos = { x: e.clientX - from.x, y: e.clientY - from.y }; this.place(); });
    only("pointerup", () => { from = null; });
    only("pointercancel", () => { from = null; });
    only("contextmenu", (e) => { e.preventDefault(); this.context(e); });
    only("keydown", (e) => {
      const step = e.shiftKey ? 1 : 20, move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      if (e.key === "Escape") this.act("close");
      else if (this.still) return;
      else if (move) { this.cam.classList.remove("glide"); this.pos.x += move[0]; this.pos.y += move[1]; this.keepIn(); this.place(); }
      else if (e.key === "+" || e.key === "=") this.resize(this.state.width * 1.1, false);
      else if (e.key === "-") this.resize(this.state.width / 1.1, false);
      else return;
      e.preventDefault();
    });
    super.wire();
  }

  context() { this.note("The menu opens here. Its look comes in VD4."); }  // settings.js opens the real one
  note(text) {
    const n = this.el.querySelector(".note") || this.el.appendChild(Object.assign(document.createElement("p"), { className: "note" }));
    n.textContent = text; n.hidden = false;
    clearTimeout(this.noting); this.noting = setTimeout(() => { n.hidden = true; }, 2600);
  }

  act(what, b) {
    if (what === "size") return this.toggleSize();
    if (what === "printer") return this.look.solo ? this.note("Printer settings opens here. Its look comes in VD3.") : super.act("settings");
    super.act(what, b);
    if (what === "show" || what === "dismiss") this.cam.focus();
    if (what === "close") this.el.querySelector("[data-do=show]").focus({ preventScroll: true });
  }
  end() { clearInterval(this.clock); clearTimeout(this.timer); clearTimeout(this.noting); }
}

/** One camera window alone, for the comparison and the sheet of states. */
export class Still extends CameraDesktop {
  get still() { return true; }
}
