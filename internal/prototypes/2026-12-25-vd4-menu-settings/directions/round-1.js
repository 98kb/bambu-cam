// Round 1. Each direction answers one question differently: where do the settings live?
import look from "../../2026-12-25-design-system-overhaul/look.js";
const make = (key, name, idea, more) => ({ ...look, key: "window", flip: false, settings: false, look: key, name, idea, ...more });
// a panel and the printer settings have different style names, so the look keeps "window" for VD3
const panel = (key, fn) => ({ settingsKey: key, panel: fn });
const line = (title, body) => (body ? `<section><h3>${title}</h3><div>${body}</div></section>` : "");

const sheet = (h) => (h.p.view === "watcher" ? h.watcher(`<p class="lead">${h.about}</p>`) : `
  ${h.title("Settings")}<p class="lead">Each change works at once.</p>
  <div class="groups">${line("Timelapse", h.timelapse())}${line("Steady bed", h.steady())}${line("Alerts", h.alerts() + h.watch())}${line("Bambu Cam", h.login() + h.updates())}</div>
  <div class="actions"><i></i><button type="button" class="cancel" data-act="cancel">Close</button></div>`);

const short = (r, tray) => [...r.now(), r.show(tray), r.pin(), r.size(), r.sep, r.settings(), r.printer(), r.sep, r.quit()];
export default [
  make("sheet", "Short menu, one settings window", "The menu has only what you do often. One window has all settings, and each change works at once.", { ...panel("sheet", sheet), settings: true, items: short }),
  make("menu", "Everything in the menu", "The menu shows the value of each setting and changes it there. Only the print watcher has a window.", { ...panel("card", (h) => (h.p.view === "watcher" ? h.watcher(`<p class="lead">${h.about}</p>`) : h.title("Print watcher"))),
    items: (r, tray) => [...r.now(), r.show(tray), r.pin(), r.size(), r.sep, r.timelapse(), r.alerts(), r.watcher(), r.setup(), r.sep, r.printer(), r.program(), r.quit()] }),
  // chosen: its markup is in the shared look.js
  { ...look, look: "inside", name: "In the window", idea: "There is no menu on the camera window. A right-click makes the picture small, and the settings take its place.", wildcard: true },
];
