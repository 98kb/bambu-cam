// The agent connection game (plan 2026-12-26-1333) starts from the shared prototype of the design-system overhaul. agent.js adds VD1.
// The look of Bambu Cam, signed off in VD1, with the camera window from VD2, the first run from VD3 the settings from VD4 and the desktop around it from VD5. DESIGN.md has the rules.
import { lamp, heat, flag, head, bar, nothing } from "./camera.js";
import { says, asked } from "./words.js";

export const corners = (h) => `
  <p class="tag at-tl shut">${lamp}${h.text("glance")}</p>
  <p class="tag at-tl more">${lamp}${h.text("state", "b")}${h.text("about")}</p><div class="tag tools at-tr more">${h.buttons()}</div>
  <p class="tag at-bl more nums">${h.text("percent", "b")}${h.text("timeleft")}${h.text("retry")}</p><p class="tag at-br more temps">${heat(h)}</p>
  ${flag(h)}${nothing(h)}${bar}${head}`;
// VD4, In the window: a right-click opens the settings in the camera window; the tray menu is short.
const BASE = [["window", "Window"], ["timelapse", "Timelapse"], ["alerts", "Alerts"], ["program", "Bambu Cam"]];
/** Pages that a decision of the agent connection plan adds: { pages: [[key, label, after]], bodies: { key: (h, desk) => markup } }. */
export const extra = { pages: [], bodies: {} };
const pages = () => { const all = [...BASE]; for (const [k, l, after] of extra.pages) all.splice(after ? all.findIndex(([x]) => x === after) + 1 : all.length, 0, [k, l]); return all; };
export const inside = (h, desk) => {
  const PAGES = pages(), s = desk.state || { width: 480, pin: true }, near = [320, 480, 960].find((px) => Math.abs(px - s.width) < 20), page = h.p.view === "watcher" ? "alerts" : h.p.page;
  const now = (desk.now || []).filter((i) => i.alarm || page === "window").map((i) => (i.alarm ? `<p class="strip red"><span>${i.alarm}</span><button type="button" data-act="dismiss">Not a failure</button></p>` : `<p class="strip"><span>${i.value || i.label.replace("…", "")}</span>${i.off ? "" : h.act(i.id, i.value ? i.label : "Update…")}</p>`)).join("");
  const body = {
    window: () => `${h.sizes(near)}${h.top(s.pin)}<div class="keys"><p class="small">You can also use the wheel, or + and −, for the size. The arrow keys move the window. Esc hides it.</p></div>`,
    timelapse: () => h.timelapse() + h.steady(),
    alerts: () => h.alerts() + h.watch(),
    program: () => h.login() + h.updates(),
    ...Object.fromEntries(Object.entries(extra.bodies).map(([k, f]) => [k, () => f(h, desk)])),
  }[page];
  return `<div class="rail"><button type="button" class="thumb" data-act="cancel" aria-label="Back to the camera picture" title="Back to the camera picture"><img alt="" src="${h.shot}"></button>
    <nav aria-label="Settings">${PAGES.map(([k, l]) => `<button type="button" data-act="page" data-page="${k}" ${k === page ? 'aria-current="page"' : ""}>${l}</button>`).join("")}</nav><i></i>
    <button type="button" data-act="printer">Printer settings…</button><button type="button" data-act="quit">Quit Bambu Cam</button></div>
    <div class="page">${h.p.view === "watcher" ? h.watcher() : `${h.title(PAGES.find(([k]) => k === page)[1])}${now ? `<div class="strips">${now}</div>` : ""}<div class="body">${body()}</div><div class="actions">${page === "window" ? h.act("close", "Hide to tray", "cancel hide") : ""}<i></i><button type="button" class="cancel" data-act="cancel">Done</button></div>`}</div>`;
};

// VD5, In the layers: an update has a page in the settings, so no other window is left.
const withUpdates = (h, desk) => {
  const page = inside(h.p.view === "update" ? { ...h, p: { ...h.p, view: "main", page: "program" } } : h, desk);
  if (h.p.view !== "update") {   // the state of an update is on its page too, not only on the first page
    const now = h.w.system && h.p.page === "program" && h.p.view === "main" && h.p.checked !== "new" && desk.now?.find((i) => i.id === "update");
    return now ? page.replace('<div class="body">', `<div class="strips"><p class="strip"><span>${now.label.replace("…", "")}</span>${now.off ? "" : h.act("update", "Update…")}</p></div><div class="body">`) : page;
  }
  const q = asked(h.p.up, { clip: h.p.clip, percent: h.w.percent, copied: h.p.copied });
  return page.replace(/<div class="page">[\s\S]*$/, `<div class="page update-page">${h.title(q.title)}<div class="body">${q.red || ""}${q.text ? `<p>${q.text}</p>` : ""}${q.load || ""}${q.command || ""}</div><div class="actions"><i></i>${/u-later|u-release/.test(q.actions) ? "" : '<button type="button" class="cancel" data-act="cancel">Back</button>'}${q.actions.replace(">Close<", ">Back<")}</div></div>`);
};

export default {
  id: "bambu", family: "cw cw-corners",
  camera: corners,
  dialog: (h) => `${h.title}${h.sub}<div class="split"><div class="form">${h.printer}${h.code}${h.hint}</div>${h.preview}</div>
    <div class="actions">${h.rescan}<i></i>${h.cancel}${h.connect}</div>`,
  key: "window", window: true,
  setup: (h) => `
    <div class="ask">${h.title}<div class="grid">${h.printer}${h.code}${h.hint}</div>${h.error}${h.later}
    <div class="actions">${h.search}<i></i>${h.save}${h.cancel}${h.go}</div></div>
    ${h.pane}`,
  settingsKey: "inside", settings: true, flip: true, panel: withUpdates,
  icon: "layer", says: says.state, crop: true, update: "page", art: "stack",
  items: (r, tray) => [...r.now(), r.show(tray), r.settings(), r.printer(), r.sep, r.quit()],
};
