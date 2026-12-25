// Round 1. Each direction answers one question differently: where do the settings live?
import look from "../../2026-12-25-design-system-overhaul/look.js";
const make = (key, name, idea, more) => ({ ...look, key: "window", look: key, name, idea, ...more });
// a panel and the printer settings have different style names, so the look keeps "window" for VD3
const panel = (key, fn) => ({ settingsKey: key, panel: fn });
const line = (title, body) => (body ? `<section><h3>${title}</h3><div>${body}</div></section>` : "");

const sheet = (h) => (h.p.view === "watcher" ? h.watcher(`<p class="lead">${h.about}</p>`) : `
  ${h.title("Settings")}<p class="lead">Each change works at once.</p>
  <div class="groups">${line("Timelapse", h.timelapse())}${line("Steady bed", h.steady())}${line("Alerts", h.alerts() + h.watch())}${line("Bambu Cam", h.login() + h.updates())}</div>
  <div class="actions"><i></i><button type="button" class="cancel" data-act="cancel">Close</button></div>`);

const PAGES = [["window", "Window"], ["timelapse", "Timelapse"], ["alerts", "Alerts"], ["program", "Bambu Cam"]];
const inside = (h, desk) => {
  const s = desk.state || { width: 480, pin: true }, near = [320, 480, 960].find((px) => Math.abs(px - s.width) < 20), page = h.p.view === "watcher" ? "alerts" : h.p.page;
  const now = (desk.now || []).filter((i) => i.alarm || page === "window").map((i) => (i.alarm ? `<p class="strip red"><span>${i.alarm}</span><button type="button" data-act="dismiss">Not a failure</button></p>` : `<p class="strip"><span>${i.value || i.label.replace("…", "")}</span>${i.off ? "" : h.act(i.id, i.value ? i.label : "Update…")}</p>`)).join("");
  const body = {
    window: () => `${h.sizes(near)}${h.top(s.pin)}<div class="keys"><p class="small">You can also use the wheel, or + and −, for the size. The arrow keys move the window. Esc hides it.</p></div>`,
    timelapse: () => h.timelapse() + h.steady(),
    alerts: () => h.alerts() + h.watch(),
    program: () => h.login() + h.updates(),
  }[page];
  return `<div class="rail"><button type="button" class="thumb" data-act="cancel" aria-label="Back to the camera picture" title="Back to the camera picture"><img alt="" src="${h.shot}"></button>
    <nav aria-label="Settings">${PAGES.map(([k, l]) => `<button type="button" data-act="page" data-page="${k}" ${k === page ? 'aria-current="page"' : ""}>${l}</button>`).join("")}</nav><i></i>
    <button type="button" data-act="printer">Printer settings…</button><button type="button" data-act="quit">Quit Bambu Cam</button></div>
    <div class="page">${h.p.view === "watcher" ? h.watcher() : `${h.title(PAGES.find(([k]) => k === page)[1])}${now ? `<div class="strips">${now}</div>` : ""}<div class="body">${body()}</div><div class="actions">${page === "window" ? h.act("close", "Hide to tray", "cancel hide") : ""}<i></i><button type="button" class="cancel" data-act="cancel">Done</button></div>`}</div>`;
};

const short = (r, tray) => [...r.now(), r.show(tray), r.pin(), r.size(), r.sep, r.settings(), r.printer(), r.sep, r.quit()];
export default [
  make("sheet", "Short menu, one settings window", "The menu has only what you do often. One window has all settings, and each change works at once.", { ...panel("sheet", sheet), settings: true, items: short }),
  make("menu", "Everything in the menu", "The menu shows the value of each setting and changes it there. Only the print watcher has a window.", { ...panel("card", (h) => (h.p.view === "watcher" ? h.watcher(`<p class="lead">${h.about}</p>`) : h.title("Print watcher"))),
    items: (r, tray) => [...r.now(), r.show(tray), r.pin(), r.size(), r.sep, r.timelapse(), r.alerts(), r.watcher(), r.setup(), r.sep, r.printer(), r.program(), r.quit()] }),
  make("inside", "In the window", "There is no menu on the camera window. A right-click makes the picture small, and the settings take its place.", { ...panel("inside", inside), settings: true, flip: true, wildcard: true,
    items: (r, tray) => [...r.now(), r.show(tray), r.settings(), r.printer(), r.sep, r.quit()] }),
];
