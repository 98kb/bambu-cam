// Round 1. Each direction answers one question differently: how much does a person see at one time?
import { corners } from "../../2026-12-25-design-system-overhaul/look.js";
const old = (h) => `${h.title}${h.printer}${h.code}${h.preview}`;  // the VD1 dialog: the desktop needs it to start, then it goes away
const make = (key, name, idea, setup, extra) => ({ id: "bambu", key, name, idea, family: "cw cw-corners", camera: corners, dialog: old, setup, ...extra });

export default [
  make("sheet", "One sheet", "Everything at one time. The form is on the left, and the picture pane on the right gives the answer.", (h) => `
    ${h.title}${h.sub}<div class="split"><div>${h.printer}${h.code}${h.hint}</div>${h.pane}</div>
    <div class="actions">${h.search}<i></i>${h.save}${h.cancel}${h.go}</div>`),
  make("steps", "One question at a time", "Choose the printer, enter the code, see the picture. A saved code makes it one click.", (h) => `
    ${h.title}${h.sub}
    <div class="view v-printer">${h.rows}${h.address}<button type="button" class="link type" data-act="type">Type an address</button></div>
    <div class="view v-code">${h.chosen}${h.code}${h.hint}${h.error}</div>
    <div class="view v-test">${h.chosen}${h.pane}</div>
    <div class="actions">${h.search}<i></i>${h.save}${h.cancel}${h.go}</div>`, { steps: true, asks: true }),
  make("window", "In the window", "There is no dialog. The camera window asks its own questions, and then the picture comes in the same place.", (h) => `
    <div class="ask">${h.title}<div class="grid">${h.printer}${h.code}${h.hint}</div>${h.error}${h.later}
    <div class="actions">${h.search}<i></i>${h.save}${h.cancel}${h.go}</div></div>
    ${h.pane}`, { window: true, wildcard: true }),
];
