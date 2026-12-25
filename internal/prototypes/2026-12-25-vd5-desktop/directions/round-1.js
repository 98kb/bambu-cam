// VD5, round 1. The three directions differ in what carries the state in the tray, what a notification says first, and where Bambu Cam asks about an update.
import base, { inside } from "../../2026-12-25-design-system-overhaul/look.js";
import { says } from "../../2026-12-25-design-system-overhaul/words.js";
import { appIcon } from "../../2026-12-25-design-system-overhaul/icons.js";

const sheet = (q) => `<h2 tabindex="-1">${q.title}</h2>${q.red || ""}${q.text ? `<p class="soft">${q.text}</p>` : ""}${q.load || ""}${q.command || ""}`;
export default [
  { ...base, panel: inside, look: "mark", icon: "mark", name: "Beside", says: says.name, crop: false, update: "own", art: "plain",
    idea: "The camera icon never changes. A small square beside it has the state. Notifications start with the name of the print. Update questions have their own window, light or dark like the desktop.",
    ask: (q) => `<div class="os-title">${appIcon("mark", 16)}<span>Bambu Cam</span><button type="button" data-act="u-later" aria-label="Close" title="Close">✕</button></div><div class="own-body">${sheet(q)}<div class="actions"><i></i>${q.actions}</div></div>` },
  // chosen: its parts are in the shared look.js
  { ...base, look: "layer", name: "In the layers",
    idea: "The camera is the print: pale layers are done, and the orange one prints now. In the tray, the layers have the state. Notifications start with what happened. Updates have a page in the settings, so no other window is left." },
  { ...base, panel: inside, look: "head", icon: "head", name: "Print head", wildcard: true, says: says.talk, crop: true, update: "picture", art: "head",
    idea: "The little print head leaves the window and prints the camera, also in the tray. Notifications speak in sentences. Bambu Cam asks about updates on the camera picture.",
    ask: (q) => `<div class="ask-words"><b>${q.title}</b><span>${q.text}</span>${q.command || ""}</div><div class="actions">${q.command ? '<button type="button" class="cancel" data-act="u-later">Close</button>' : `${/u-later/.test(q.actions) ? "" : '<button type="button" class="cancel" data-act="u-later">Close</button>'}${q.actions}`}</div>` },
];
