// Round 1. Each direction answers one question differently: where does the eye go?
import { lamp, heat, flag, head, bar, nothing } from "../camera.js";
const dialog = (h) => `${h.title}${h.printer}${h.code}${h.hint}${h.preview}`;  // hidden: dialogs are VD3
const make = (name, title, idea, camera, extra) => ({ id: "bambu", key: name, name: title, idea, family: `cw cw-${name}`, dialog, camera, ...extra });

export default [
  make("corners", "Four corners", "Each fact has its own corner, at every size.", (h) => `
    <p class="tag at-tl shut">${lamp}${h.text("glance")}</p>
    <p class="tag at-tl more">${lamp}${h.text("state", "b")}${h.text("about")}</p><div class="tag tools at-tr more">${h.buttons()}</div>
    <p class="tag at-bl more nums">${h.text("percent", "b")}${h.text("timeleft")}${h.text("retry")}</p><p class="tag at-br more temps">${heat(h)}</p>
    ${flag(h)}${nothing(h)}${bar}${head}`),
  make("card", "One card", "Read everything top left. Use the controls bottom right.", (h) => `
    ${flag(h)}<p class="tag at-tl shut">${lamp}${h.text("glance")}</p>
    <div class="tag card at-tl more"><p>${lamp}${h.text("state", "b")}${h.text("model")}</p><p class="jobline">${h.text("job")}</p>
      <p class="nums">${h.text("percent", "b")}${h.text("timeleft")}${h.text("retry")}</p><p class="temps">${heat(h)}</p></div>
    <div class="tag tools at-br more">${h.buttons()}</div>${nothing(h)}${bar}${head}`),
  make("frame", "Frame", "The edge of the window is the progress bar. At rest there are no words.", (h) => `
    <svg class="ring" aria-hidden="true"><rect class="track" pathLength="100"/><rect class="done" pathLength="100"/><rect class="gap" pathLength="100"/><rect class="tip" pathLength="100"/></svg>${head}
    <p class="tag at-tc more">${h.text("state", "b")}${h.text("about")}${h.text("percent", "b")}${h.text("timeleft")}${h.text("retry")}</p>
    <p class="tag at-tc shut say">${h.text("glance")}</p>
    <div class="tag at-bc more dock"><span class="temps">${heat(h)}</span><div class="tools">${h.buttons()}</div></div>${flag(h)}${nothing(h)}`, { wildcard: true }),
];
