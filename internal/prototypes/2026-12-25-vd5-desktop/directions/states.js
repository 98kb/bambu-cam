// Every state of the surfaces around the desktop, for the pages Compare and All states.
import { Prefs, Panel, NEW } from "../../2026-12-25-design-system-overhaul/settings.js";
import { appIcon, glyph, trayIcon, TRAY_SIZES } from "../../2026-12-25-design-system-overhaul/icons.js";
import { toast, silent, world } from "../../2026-12-25-design-system-overhaul/around.js";
import { events, asked, GROUPS, STATES, tip, INSTALLER, ENTRY } from "../../2026-12-25-design-system-overhaul/words.js";

const node = (html, cls = "") => Object.assign(document.createElement("div"), { className: cls, innerHTML: html });
const SHOT = new URL("../../2026-12-25-design-system-overhaul/pictures/", import.meta.url).href;
const cell = (row, caption, el) => { const c = node("", "cell"); c.append(Object.assign(document.createElement("p"), { className: "cap", textContent: caption }), el); el.inert = true; row.append(c); return c; };

const icons = (row, look) => {
  cell(row, "256 px", node(`<div style="width:256px;height:256px">${appIcon(look.icon, 256)}</div>`));
  for (const bar of ["dark", "light"]) cell(row, `Real sizes, ${bar}: 96, 64, 48, 32, 24, 16`, node([96, 64, 48, 32, 24, 16].map((n) => `<div style="width:${n}px;height:${n}px">${appIcon(look.icon, n)}</div>`).join(""), `plate ${bar}`));
};
const trays = (row, look, few) => {
  for (const light of [false, true]) {
    const grid = Object.keys(STATES).map((s) => `<tr><th>${STATES[s]}</th>${(few ? [16, 22, 32] : TRAY_SIZES).map((n) => `<td>${trayIcon(look.icon, s, n, light)}</td>`).join("")}<td class="zoom">${trayIcon(look.icon, s, 16, light)}</td></tr>`).join("");
    cell(row, light ? "Light bar" : "Dark bar", node(`<table><tr><th></th>${(few ? [16, 22, 32] : TRAY_SIZES).map((n) => `<td>${n}</td>`).join("")}<td>16, larger</td></tr>${grid}</table>`, `bar-plate ${light ? "light" : "dark"}`));
  }
};
const tips = (row, look) => { for (const s of Object.keys(STATES)) cell(row, "Tooltip", node(`<span class="os-tip">${tip(s)}</span>`)); };
const notes = (row, look, theme, group, system) => { for (const [id, e] of Object.entries(events)) if (e.group === group && (!e.only || e.only === look.update)) cell(row, `${system === "linux" ? "Linux" : "Windows"}: ${e.label}`, toast(look, id, { system, theme })); };

/** One update question in the place that the direction gives it. */
function ask(row, look, theme, kind, caption, more = {}) {
  const el = node("", `desktop look-bambu menus static cw`); el.dataset.sheet = el.dataset.theme = theme;
  const facts = { clip: more.clip ? "same" : "", percent: 42, copied: more.copied };
  if (look.update === "own") el.append(node(look.ask(asked(kind, facts)), "own-window"));
  if (look.update === "picture") el.innerHTML = `<section class="cam" style="--w:${more.width || 480}px"><div class="frame"><img alt="" src="${SHOT}${more.pale ? "pale-print" : "entry-level"}.jpg"></div><div class="ui"><div class="ask-strip">${look.ask(asked(kind, facts))}</div><div class="bar"><b></b></div></div></section>`, el.style.setProperty("--pct", 58);
  if (look.update === "page") { const app = new Prefs({ ...world, percent: 42 }, { view: "update", page: "program", up: kind, clip: facts.clip, copied: facts.copied }); new Panel(el.appendChild(document.createElement("form")), look, app, { still: true, shot: `${SHOT}entry-level.jpg`, desk: { state: { width: 480, pin: true }, now: [] } }); }
  cell(row, caption, el);
}
const QUESTIONS = [["print", "Windows, during a print", { clip: true }], ["apt", "Linux", {}], ["update", "Windows, no print", {}], ["started", "A print started during the download", {}], ["waiting", "It waits for the print", { clip: true }], ["loading", "Downloading", {}], ["broke", "It failed", {}], ["apt", "Linux, copied", { copied: true }]];
const asks = (row, look, theme, few) => {
  for (const [kind, caption, more] of few ? QUESTIONS.slice(0, 2) : QUESTIONS) if (look.update === "page" ? kind !== "started" : !["loading", "broke"].includes(kind)) ask(row, look, theme, kind, caption, more);
  if (!few && look.update === "picture") { ask(row, look, theme, "print", "Small window", { clip: true, width: 320 }); ask(row, look, theme, "apt", "Small window, Linux", { width: 320 }); ask(row, look, theme, "print", "Smallest window", { clip: true, width: 240 }); ask(row, look, theme, "apt", "Smallest window, Linux", { width: 240 }); ask(row, look, theme, "waiting", "On a pale print", { clip: true, pale: true }); }
};

/** The tall picture of the last page, 164 by 314. */
const art = (look) => {
  const pale = "#eef1f2", bar = (y, w, c = pale) => `<rect x="24" y="${y}" width="${w}" height="12" rx="2" fill="${c}"/>`;
  if (look.art === "plain") return `<div class="art">${glyph(look.icon)}</div>`;
  const top = look.art === "head" ? 170 : 128, n = Math.floor((290 - top) / 17), stack = Array.from({ length: n }, (_, i) => bar(top + 17 * (i + 1), 116)).join("");
  const head = look.art === "head" ? `<g transform="translate(40 98) scale(4.1)"><path fill="#ff7a1f" d="M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"/><circle cx="11" cy="7" r="3.5" fill="#14181a"/><circle cx="11" cy="7" r="1.2" fill="#ff7a1f"/></g>${bar(top - 17 + 4, 78, "#ff7a1f")}` : bar(top, 74, "#ff7a1f");
  return `<div class="art"><svg viewBox="0 0 164 314" aria-hidden="true">${look.art === "head" ? head.replace(/<rect[^>]*>/, "") + stack : (head + stack).replace(/width="116"/g, 'width="78"').replace('width="74"', 'width="46"') + '<path fill="#eef1f2" stroke="#eef1f2" stroke-width="4" stroke-linejoin="round" d="M112 196l26-26v88l-26-26Z"/>'}</svg></div>`;
};
const wizard = (look, page) => {
  const t = INSTALLER[page], top = `<div class="os-title">${appIcon(look.icon, 16)}<span>Setup - Bambu Cam version ${NEW}</span></div>`;
  if (page === "done") return `${top}<div class="wiz-last">${art(look)}<div><h4>${t.head}</h4>${t.text.map((x) => `<p>${x}</p>`).join("")}<p class="wiz-check"><i></i>${t.run}</p></div></div><div class="wiz-foot"><span class="on">Finish</span></div>`;
  return `${top}<div class="wiz-top"><div><b>${t.head}</b><p>${t.sub}</p></div>${appIcon(look.icon, 64)}</div><div class="wiz-body">${page === "ready" ? t.text.map((x) => `<p>${x}</p>`).join("") : '<p>Extracting files...</p><div class="wiz-bar"><b style="width:46%"></b></div>'}</div><div class="wiz-foot">${page === "ready" ? '<span class="on">Install</span>' : ""}<span>Cancel</span></div>`;
};
const installer = (row, look, few) => {
  for (const [p, c] of few ? [["done", "The last page"]] : [["ready", "Before"], ["busy", "During"], ["done", "The last page"]]) cell(row, `Windows: ${c}`, node(wizard(look, p), "wizard"));
  if (few) return;
  cell(row, "Windows: during an update", node(silent(look, "46%"), "silent"));
  cell(row, "Linux: in a software centre", node(`${appIcon(look.icon, 64)}<div><b>${ENTRY.name}</b><p class="lead">${ENTRY.package[0]}</p>${ENTRY.package.slice(1).map((x) => `<p>${x}</p>`).join("")}</div>`, "store"));
};
const menu = (row, look, theme) => {
  cell(row, "Linux: the search in the applications", node(`<div class="find">bambu</div><div class="hit">${appIcon(look.icon, 64)}<span>${ENTRY.name}</span></div>`, "gnome"));
  cell(row, "Linux: a menu with a description", node(`<div class="line on">${appIcon(look.icon, 32)}<div><b>${ENTRY.name}</b><span>${ENTRY.comment}</span></div></div><div class="line"><i></i><div><b>Files</b><span>Look at your files and folders</span></div></div>`, `kick ${theme}`));
  cell(row, "Windows: Start, and the taskbar", node(`<p>All</p><div class="line on">${appIcon(look.icon, 24)}<b>${ENTRY.name}</b></div><div class="line"><i></i><b>Calculator</b></div><div class="task"><i></i><i></i>${appIcon(look.icon, 24)}</div>`, `winstart ${theme}`));
};

/** [name, draw(row, look, theme, few)] */
export const SURFACES = [
  ["App icon", (r, l) => icons(r, l)],
  ["Tray icon and tooltip", (r, l, t, few) => { trays(r, l, few); if (!few) tips(r, l); }],
  ...Object.entries(GROUPS).map(([g, n]) => [`Notifications: ${n.toLowerCase()}`, (r, l, t, few) => { notes(r, l, t, g, "windows"); if (!few) notes(r, l, t, g, "linux"); }]),
  ["Update questions", (r, l, t, few) => asks(r, l, t, few)],
  ["Installer", (r, l, t, few) => installer(r, l, few)],
  ["Application menu", (r, l, t) => menu(r, l, t)],
];
