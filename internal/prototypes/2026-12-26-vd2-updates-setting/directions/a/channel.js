// Direction A, A step on the update page: the choice row works at once. On Linux, a command is a step of its own,
// on the update page under Bambu Cam, where DESIGN.md already puts the Linux command (VD5). The Bambu Cam page keeps a strip until apt has the right source.
import { CHANNELS, W, esc, said, onProgram, body, wire, ADD, REMOVE } from "../common.js";

export const meta = { key: "a", name: "A step on the update page",
  line: "A choice row, Stable or Nightly, under Check for updates. On Linux, the choice opens the update page with the command and Copy, as an update on Linux does now. A strip stays on the Bambu Cam page until apt has the right source." };

const page = (h, f) => {
  const cmd = f.need === "add" ? ADD : REMOVE, copied = f.copied === f.need;
  return `<div class="page update-page vd2-step">${h.title(f.need === "add" ? W.addTitle : W.removeTitle)}<div class="body"><p>${f.need === "add" ? W.add : W.remove}</p>
    <div class="command"><input class="nums" readonly aria-label="Command" value="${esc(cmd)}"><button type="button" class="go" data-act="vd2-copy-${f.need}">${copied ? "Copied" : "Copy"}</button></div>
    ${f.need === "remove" && f.onNightly ? `<p class="small">${W.keep(f.version)}</p>` : ""}</div>
    <div class="actions"><i></i><button type="button" class="cancel" data-act="vd2-back">Back</button></div></div>`;
};

export const look = (base) => onProgram(base, (html, h, f) => {
  if (h.p.vd2step && f.need) return html.replace(/<div class="page">[\s\S]*$/, page(h, f));
  const strip = f.need ? `<div class="strips"><p class="strip"><span>${f.need === "add" ? "Nightly needs a command in a terminal" : "Stable needs a command in a terminal"}</span><button type="button" class="side" data-act="vd2-open">Command…</button></p></div>` : "";
  return body(html, h.login() + h.updates() + h.choice("channel", "Updates", CHANNELS, said(f), f.channel)).replace('<div class="body">', `${strip}<div class="body">`);
});

/** The page opens when the choice makes a command necessary. */
export function mount(main, desk) {
  const app = desk.app, change = app.change.bind(app);
  const needed = () => { const linux = app.world.system === "linux", channel = app.p.channel || "stable", source = Boolean(app.world.source); return !linux ? "" : channel === "nightly" && !source ? "add" : channel === "stable" && source ? "remove" : ""; };
  let need = needed();
  app.change = () => {
    const now = needed();
    if (now && now !== need && app.p.page === "program") { app.p.vd2step = true; app.focus = "h2"; }
    if (!now) app.p.vd2step = false;
    need = now; change();
  };
  wire(main, desk, {
    open: () => { app.p.vd2step = true; app.focus = "h2"; change(); },
    back: () => { app.p.vd2step = false; app.focus = "[data-act=vd2-open]"; change(); },
  });
}
export const css = `.vd2-step .body p { margin: 0; } .vd2-step .command { margin-top: 0; }`;
