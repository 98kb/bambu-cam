// Direction C, the wildcard, Two channels side by side: the user compares what each channel gives, so each is a card with its newest build.
// The Nightly card has a piece of the beta tape, "Not tested". On Linux the command is a small terminal, one step on each line, with an orange prompt.
// Cards for a two-way choice, the tape on a control and the terminal are not in DESIGN.md, so C departs from it.
import { W, esc, said, onProgram, body, wire, ADD, REMOVE } from "../common.js";

export const meta = { key: "c", name: "Two channels side by side", wildcard: true,
  line: "Two cards, Stable and Nightly, each with its newest build. Nightly has a piece of the beta tape: “Not tested”. On Linux, a small terminal shows the command, one step on each line, with Copy, and the settings grow to hold it. Cards, tape on a control, the terminal and the taller settings depart from DESIGN.md." };

const steps = (cmd, why) => `<span class="ln why"># ${esc(why)}</span>` + cmd.split(/ (?=&& (?!sudo apt upgrade)|\| )/).map((s, i) => `<span class="ln"><i aria-hidden="true">${i ? "" : "$"}</i>${esc(s)}</span>`).join("");
const card = (h, k, name, build, text, tape = "") => `<label><input type="radio" name="channel-${h.n}" data-set="channel" value="${k}" ${(h.p.channel || "stable") === k ? "checked" : ""}><b>${name}${tape}</b><span class="build">${build}</span><span>${text}</span></label>`;

export const look = (base) => onProgram(base, (html, h, f) => {
  const cards = `<fieldset class="vd2-cards"><legend>Updates</legend>${card(h, "stable", "Stable", "1.14.0", "Tested releases.")}${card(h, "nightly", "Nightly", "1.14.0, 28 Dec", "Each night that the code changed.", '<span class="vd2-tape">Not tested</span>')}</fieldset>`;
  const now = said(f).replace(/^[^<]*/, "").trim();
  const term = f.need && `<div class="vd2-term" role="group" aria-label="${f.need === "add" ? W.addTitle : W.removeTitle}">
    <div class="box"><code>${steps(f.need === "add" ? ADD : REMOVE, f.need === "add" ? "once, for nightly builds" : "once, for stable only")}</code><button type="button" data-act="vd2-copy-${f.need}">${f.copied === f.need ? "Copied" : "Copy"}</button></div></div>`;
  return body(html, h.login() + cards + (term || (now ? `<p class="small vd2-now">${now}</p>` : "")) + h.updates());
});
/** The page grows while the terminal shows, so the settings move up to stay on the desktop. */
export function mount(main, desk) {
  wire(main, desk);
  const change = desk.app.change.bind(desk.app);
  desk.app.change = () => { change(); requestAnimationFrame(() => { const b = desk.box, room = desk.el.clientHeight - (desk.world.system === "windows" ? 48 : 0);
    if (!b || b.hidden || !desk.spotted) return; const y = Math.min(desk.spotted.y, room - b.offsetHeight - 24); if (y !== b.offsetTop) { b.style.top = `${Math.max(0, y)}px`; } }); };
}
export const css = `.panel-inside .page:has(.vd2-cards) > .body { gap: 10px; }
  .vd2-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin: 0; padding: 0; border: 0; min-width: 0; } .vd2-cards legend { padding: 0; margin-bottom: 5px; }
  .vd2-cards label { position: relative; display: grid; gap: 1px; padding: 6px 9px 7px; border-radius: 3px; background: var(--well); box-shadow: inset 0 0 0 1px var(--edge); cursor: pointer; font-size: 12px; }
  .vd2-cards label:hover { background: #1d2326; } .vd2-cards input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; }
  .vd2-cards b { display: flex; align-items: center; justify-content: space-between; font-size: 13px; } .vd2-cards span { color: var(--soft); } .vd2-cards .build { color: var(--ink); }
  .vd2-cards label:has(:checked) { background: var(--ink); color: var(--sheet); box-shadow: none; } .vd2-cards label:has(:checked) span { color: #3b4448; } .vd2-cards label:has(:checked) .build { color: var(--sheet); }
  .vd2-cards label:has(:focus-visible) { outline: 2px solid var(--focus); outline-offset: 2px; }
  .vd2-tape { height: 18px; padding: 0 6px; display: inline-flex; align-items: center; border-radius: 2px; background: #e8dcc0; color: #14181a !important; font-size: 12px; font-weight: 400; rotate: -1deg; }
  .vd2-now { margin: -4px 0 0; color: var(--ink) !important; }
  .look-bambu .panel-inside:has(.vd2-term) { height: auto; min-height: 348px; } .vd2-term { margin-top: -2px; } .vd2-term .why { color: var(--soft); }
  .vd2-term .box { position: relative; padding: 6px 70px 6px 8px; border-radius: 3px; background: #000; box-shadow: inset 0 0 0 1px var(--edge); }
  .vd2-term code { display: grid; font: 12px/1.5 "B612 Mono", monospace; letter-spacing: -.03em; color: var(--ink); }
  .vd2-term .ln { display: block; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; } .vd2-term .ln i { display: inline-block; width: 14px; color: var(--now); font-style: normal; }
  .vd2-term .ln:not(.why, :nth-child(2)) { padding-left: 14px; }
  .vd2-term button { position: absolute; top: 6px; right: 6px; height: 24px; padding: 0 10px; border-radius: 2px; background: var(--now); color: var(--on-now); font-weight: 700; font-size: 12px; } .vd2-term button:hover { background: var(--now-hover); }`;
