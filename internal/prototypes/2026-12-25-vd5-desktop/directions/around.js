// The desktop of the settings, with what is around the camera window: tray icon, notifications, updates and the installer.
// A direction supplies: icon (icons.js), says (words.js), crop, and update: "own" | "page" | "picture", the place of the update questions.
import { MenuDesktop, NEW, VERSION, world as before } from "../../2026-12-25-design-system-overhaul/settings.js";
import { OPTIONS } from "../../2026-12-25-design-system-overhaul/desktop.js";
import { icon } from "../../2026-12-25-design-system-overhaul/desktop.js";
import { appIcon, trayIcon } from "./icons.js";
import { events, tip, question, COMMAND } from "./words.js";

export const world = { ...before, system: "windows", bar: "dark", version: VERSION, percent: 0, check: "works", started: false, broken: false };
const HOME = new URL("../../2026-12-25-design-system-overhaul/pictures/", import.meta.url).href;
export const PICS = { entry: "entry-level.jpg", failed: "failed-print.jpg", dark: "dark-chamber.jpg", pale: "pale-print.jpg" };
const RUNNING = ["printing", "preparing", "paused", "suspected", "detached"];

export const load = (n) => `<p class="run"><i class="lamp"></i>Downloading… <span class="nums">${n}%</span></p><div class="load" role="progressbar" aria-label="Download" aria-valuenow="${n}"><b style="width:${Math.max(4, n)}%"></b></div>`;
const buttons = (list) => list.map(([act, label, kind = "plain"]) => `<button type="button" class="${{ main: "go", edge: "edge", plain: "cancel" }[kind]}" data-act="u-${act}">${label}</button>`).join("");
const command = (copied) => `<div class="command"><input class="nums" readonly aria-label="Command" value="${COMMAND.replace("&&", "&amp;&amp;")}"><button type="button" class="go" data-act="u-copy">${copied ? "Copied" : "Copy"}</button></div>`;
/** The parts of an update question. Each direction puts them in its own place. */
export const asked = (kind, { clip, percent, copied }) => { const q = question(kind, clip); return { ...q, load: q.load && load(percent), command: q.command && command(copied), actions: buttons(q.buttons), red: q.red && `<p class="red" role="alert">${q.red}</p>` }; };

/** A notification as the desktop draws it: only the words, the picture and the icon are ours. */
export function toast(look, id, { system, job = "Benchy", n = 58, theme }) {
  const e = events[id], [title, text] = look.says(id, job, n), el = Object.assign(document.createElement("div"), { className: `toast ${system}` });
  if (theme) el.dataset.theme = theme;
  const pic = e.pic ? `<span class="pic ${look.crop ? "crop" : "whole"}"><img alt="Camera picture" src="${HOME}${PICS[e.pic]}"></span>` : `<span class="pic plain">${appIcon(look.icon, 48)}</span>`;
  el.innerHTML = `<p class="from">${appIcon(look.icon, 16)}<span>Bambu Cam</span></p><button type="button" class="open" ${e.go ? "" : 'data-still aria-disabled="true"'}>${pic}<span class="said"><b>${title}</b><span>${text}</span></span></button><button type="button" class="x" aria-label="Close the notification">${icon("close")}</button>`;
  return el;
}

/** The control that gets the focus: the main answer, or the one that changes nothing. */
const first = (box) => box.querySelector(".go") || box.querySelector("[data-act=u-later], [data-act=cancel]");

export class AroundDesktop extends MenuDesktop {
  constructor(el, look, state, w, saved, onchange) {
    super(el, look, state, w, saved, onchange);
    this.toasts = el.appendChild(Object.assign(document.createElement("div"), { className: "toasts" })); this.toasts.setAttribute("role", "status");
    this.own = el.appendChild(Object.assign(document.createElement("section"), { className: "own-window", hidden: true })); this.own.setAttribute("role", "dialog");
    this.strip = this.cam.querySelector(".ui").appendChild(Object.assign(document.createElement("div"), { className: "ask-strip", hidden: true })); this.strip.setAttribute("role", "group");
    this.setup11 = el.appendChild(Object.assign(document.createElement("section"), { className: "silent", hidden: true }));
    this.home11 = Object.assign(document.createElement("i"), { className: "start" }); this.bar.prepend(this.home11);
    for (const box of [this.own, this.strip]) box.addEventListener("click", (e) => { const b = e.target.closest("[data-act]"); if (b) this.act(b.dataset.act, b); });
    for (const box of [this.own, this.strip]) box.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); this.act("u-later"); } }, true);
    this.dragOwn();
    const act = this.panel.act.bind(this.panel);
    this.panel.act = (what, b) => (what === "cancel" && this.app.p.view === "update" ? this.act("u-later") : act(what, b));
    this.pos = null; this.place();
    this.refresh();
  }
  get low() { return this.world.system === "windows" ? 48 : 0; }   // the height of a taskbar
  place() { this.pos ??= { x: this.el.clientWidth - this.size().w - 24, y: this.el.clientHeight - this.size().h - 24 - (this.world?.system === "windows" ? 48 : 0) }; super.place(); }
  running() { return RUNNING.includes(this.words().status); }

  // --- the tray ---
  trayState() {
    const p = this.app.p, status = this.words().status, run = this.running(), hidden = this.away() && !(run && (p.alerts || p.watching || p.clip));
    if (["offline", "lost", "connecting"].includes(status)) return "none";
    return p.clip || this.saving ? "clip" : hidden ? "hidden" : "live";
  }
  refresh() {
    super.refresh();
    if (!this.strip) return;
    const w = this.world, state = this.trayState(), light = w.bar === "light", mark = `${state}${light}${w.system}`;
    Object.assign(this.el.dataset, { system: w.system, bar: w.bar });
    if (this.mark !== mark) { this.mark = mark; this.tray.innerHTML = trayIcon(this.look.icon, state, w.system === "windows" ? 16 : 22, light); this.home11.innerHTML = `<i></i><i></i><i></i>${appIcon(this.look.icon, 24)}`; }
    this.tray.title = tip(state); this.tray.setAttribute("aria-label", tip(state)); this.tray.classList.remove("clip");
    this.draw();
    if (w.update === "waiting" && !this.running() && !this.due) this.due = setTimeout(() => { this.due = null; if (w.update === "waiting" && !this.running()) this.download(); }, 300);
  }
  openMenu(tray, e) {
    if (this.world.system !== "windows" || !tray) return super.openMenu(tray, e);
    const real = this.tray.getBoundingClientRect(), o = this.el.getBoundingClientRect(), menu = { button: 0 };
    super.openMenu(true, menu);
    const m = this.shown.levels[0]; Object.assign(m.style, { left: `${Math.min(real.left - o.left - 60, o.width - m.offsetWidth - 6)}px`, top: `${real.top - o.top - m.offsetHeight - 8}px` });
  }

  // --- notifications ---
  tell(id) {
    const el = toast(this.look, id, { system: this.world.system, n: this.state.percent, theme: this.state.theme }), e = events[id];
    clearTimeout(this.telling); this.toasts.replaceChildren(el);
    const shut = () => { if (el.isConnected) el.remove(); }, later = () => { clearTimeout(this.telling); this.telling = setTimeout(shut, 9000); };
    el.querySelector(".x").onclick = shut; el.onpointerenter = () => clearTimeout(this.telling); el.onpointerleave = later; later();
    el.querySelector(".open").onclick = () => {
      if (!e.go) return;
      shut();
      if (e.go === "show") { this.shutPanel(false); this.act("show"); }
      if (e.go === "release") this.act("u-release");
      if (e.go === "update" && ["available", "waiting"].includes(this.world.update)) this.clicked(true);
    };
  }
  /** Something happens to the print, the watcher, the video or the update. The rules decide whether the user hears it. */
  happen(id) {
    const w = this.world, p = this.app.p, group = events[id]?.group;
    if (id === "start" || id === "clip") { if (id === "clip") p.timelapse = "same"; return this.set({ status: "printing", percent: 58, picture: "entry" }); }
    if (id === "found") { if (w.update === "none") w.update = "available"; p.upfail = false; this.app.change(); return this.tell("found"); }
    if (group === "update") return this.tell(id);
    const status = { finished: "finished", failed: "failed", paused: "paused", lost: "lost", back: "printing", suspected: "suspected", detached: "detached", nocamera: "printing", dark: "printing", nomodel: "printing" }[id];
    if (status) this.set({ status, picture: ["failed", "suspected", "detached"].includes(id) ? "failed" : id === "dark" ? "dark" : "entry" });
    if (group === "print" && !p.alerts) return this.note("Print alerts are off, so there is no notification.");
    this.tell(id);
  }

  // --- updates: App.update_clicked and what follows ---
  clicked(message) {
    const w = this.world, linux = w.system === "linux", u = w.update;
    if (u === "none") return;
    if (linux) return this.ask("apt");
    if (u === "waiting") return this.ask("waiting");
    if (this.look.update === "page") return this.ask(u === "loading" ? "loading" : this.app.p.upfail ? "broke" : this.running() ? "print" : "update");
    if (u !== "available") return;
    if (this.running()) return this.ask("print");
    if (message) return this.ask("update");
    this.download();
  }
  ask(kind) {
    const p = this.app.p; this.from = document.activeElement; p.copied = false;
    if (this.look.update === "page") {
      if (this.box.hidden) this.openPanel();
      p.up = kind; this.app.focus = "h2"; this.app.set({ view: "update", page: "program" });
      first(this.box.querySelector(".page")).focus({ preventScroll: true });
      return;
    }
    if (this.look.update === "picture") { this.shutPanel(false); if (this.cam.hidden) this.act("show"); }
    p.up = kind; this.drawn = ""; this.draw();
    const box = this.look.update === "own" ? this.own : this.strip;
    if (this.look.update === "own" && !this.spot11) { const W = this.el.clientWidth, H = this.el.clientHeight; Object.assign(this.own.style, { left: `${(W - this.own.offsetWidth) / 2}px`, top: `${(H - this.own.offsetHeight) * 0.38}px` }); }
    first(box).focus({ preventScroll: true });
  }
  answered() {
    const p = this.app.p; if (!p.up) return;
    p.up = "";
    if (this.look.update === "page") { this.app.focus = "[data-act=check]"; this.app.set({ view: "main", page: "program" }); return; }
    this.draw(); (this.from?.isConnected && this.from !== document.body && !this.from.closest("[hidden]") ? this.from : this.cam.hidden ? this.tray : this.cam).focus({ preventScroll: true });
  }
  facts() { return { clip: this.app.p.clip, percent: this.world.percent, copied: this.app.p.copied }; }
  draw() {
    const p = this.app.p, kind = this.look.update === "page" ? "" : p.up, now = JSON.stringify([kind, this.facts()]);
    if (now === this.drawn) return; this.drawn = now;
    this.own.hidden = !(kind && this.look.update === "own"); this.strip.hidden = !(kind && this.look.update === "picture");
    if (!kind) return;
    const box = this.look.update === "own" ? this.own : this.strip, had = box.contains(document.activeElement) && document.activeElement.dataset.act;
    box.innerHTML = this.look.ask(asked(kind, this.facts())); box.setAttribute("aria-label", question(kind, p.clip).title);
    if (had) box.querySelector(`[data-act=${had}]`)?.focus({ preventScroll: true });
  }
  download(now = false) {
    const w = this.world; this.nowChosen = now;
    Object.assign(w, { update: "loading", percent: 0 }); this.app.p.upfail = false;
    if (this.look.update === "page" && this.app.p.view === "update") { this.app.p.up = "loading"; this.app.focus = "h2"; }
    this.app.change(); this.tell("loading");
    clearInterval(this.pull);
    this.pull = setInterval(() => {
      w.percent = Math.min(100, w.percent + 2);
      if (w.percent < 100) return this.app.change();
      clearInterval(this.pull);
      if (w.started && !this.running()) { w.started = false; this.set({ status: "printing" }); }
      if (w.broken) return this.broke();
      if (this.running() && !this.nowChosen) return this.interrupted();
      this.install();
    }, 60);
  }
  /** A print started during the download. The page does not ask: it takes the default answer, and the page can change it. */
  interrupted() {
    const w = this.world;
    if (this.look.update !== "page") { this.app.change(); return this.ask("started"); }
    w.update = "waiting"; if (this.app.p.view === "update") this.app.p.up = "waiting"; this.app.change(); this.tell("waits");
  }
  broke() {
    const w = this.world, p = this.app.p; w.broken = false; w.update = "available"; p.upfail = true;
    if (p.view === "update") { p.up = "broke"; this.app.focus = "h2"; }
    this.app.change(); this.tell("broke");
  }
  /** The app closes when the open video is saved. Then the installer runs, and the new version starts. */
  install() {
    const w = this.world, p = this.app.p, back = this.cam.hidden && this.box.hidden;
    w.update = "installing"; this.saving = Boolean(p.clip); p.up = "";
    this.shutPanel(false); this.cam.hidden = true; this.app.change();
    const next = () => {
      this.saving = false; p.clip = ""; this.bar.classList.add("gone"); this.shown?.close(); this.toasts.replaceChildren();
      this.setup11.innerHTML = silent(this.look, "46%"); this.setup11.hidden = false;
      this.leaving = setTimeout(() => {
        this.setup11.hidden = true; this.bar.classList.remove("gone"); Object.assign(w, { update: "none", version: NEW, percent: 0 }); p.checked = "";
        this.cam.hidden = false; this.set({ status: "connecting" }); this.cam.focus({ preventScroll: true });
        this.leaving = setTimeout(() => { this.leaving = null; this.set({ status: "printing" }); }, 1200);
      }, 2600);
    };
    this.leaving = setTimeout(next, this.saving ? 2200 : 200);
  }
  act(what, b) {
    const w = this.world, p = this.app?.p;
    if (!this.strip) return super.act(what, b);
    if (what === "close" && !b && this.strip.contains(document.activeElement)) return this.answered();   // Esc answers the question first
    if (what === "update") return this.clicked(false);
    if (["show", "options"].includes(what) && w.update === "installing" && this.leaving) { clearTimeout(this.leaving); this.leaving = null; this.saving = false; w.update = "available"; }   // the user took it back
    if (what === "show" && !this.box.hidden && this.look.flip) this.shutPanel(false);
    if (["options", "printer", "settings", "quit"].includes(what) && this.look.update === "picture" && p.up) { p.up = ""; this.draw(); }
    if (!what.startsWith("u-")) return super.act(what, b);
    const say = what.slice(2);
    if (say === "copy") { navigator.clipboard?.writeText(COMMAND).catch(() => {}); p.copied = true; return this.app.change(); }
    if (say === "release") { if (this.look.update === "page") { /* the page stays */ } return this.note("The release page opens in the browser."); }
    if (say === "later") return this.answered();
    if (say === "run" || say === "now") {
      if (w.percent === 100 && p.up === "started") { this.nowChosen = true; p.up = ""; this.draw(); return this.install(); }
      if (this.look.update !== "page") this.answered();
      return this.download(say === "now");
    }
    if (say === "after") { w.update = "waiting"; if (this.look.update === "page") { p.up = "waiting"; this.app.focus = "h2"; return this.app.change(); } }
    if (say === "drop") w.update = "available";
    this.answered(); this.app.change();
  }
  set(change) {
    super.set(change);
    if (!this.strip) return;
    const p = this.app.p, page = this.look.update === "page" && p.view === "update";
    if (page && this.world.system === "windows") { const kind = this.world.update === "waiting" ? "waiting" : this.world.update === "loading" ? "loading" : p.upfail ? "broke" : this.running() ? "print" : "update"; if (kind !== p.up) { p.up = kind; this.app.change(); } }
  }
  begin(visit) { if (this.strip && this.app.p.up) { this.app.p.up = ""; this.draw(); } super.begin(visit); }
  end() { super.end(); clearTimeout(this.telling); clearInterval(this.pull); clearTimeout(this.leaving); clearTimeout(this.due); }
  dragOwn() {
    let from = null; const o = this.own;
    o.addEventListener("pointerdown", (e) => { if (e.button || !e.target.closest(".os-title") || e.target.closest("button")) return; from = [e.clientX - o.offsetLeft, e.clientY - o.offsetTop]; o.setPointerCapture(e.pointerId); });
    o.addEventListener("pointermove", (e) => { if (from) Object.assign(o.style, { left: `${e.clientX - from[0]}px`, top: `${e.clientY - from[1]}px` }); });
    for (const t of ["pointerup", "pointercancel"]) o.addEventListener(t, () => { from = null; });
  }
}
/** The installer during an update: Inno Setup draws the window, and Bambu Cam supplies the small picture. */
export const silent = (look, n) => `<div class="os-title">${appIcon(look.icon, 16)}<span>Setup - Bambu Cam version ${NEW}</span></div><div class="wiz-top"><div><b>Installing</b><p>Please wait while Setup installs Bambu Cam on your computer.</p></div>${appIcon(look.icon, 64)}</div><div class="wiz-body"><p>Extracting files...</p><div class="wiz-bar"><b style="width:${n}"></b></div></div>`;
