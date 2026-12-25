// The look of Bambu Cam, signed off in VD1, with the camera window from VD2 and the first run from VD3. DESIGN.md has the rules.
import { lamp, heat, flag, head, bar, nothing } from "./camera.js";

export const corners = (h) => `
  <p class="tag at-tl shut">${lamp}${h.text("glance")}</p>
  <p class="tag at-tl more">${lamp}${h.text("state", "b")}${h.text("about")}</p><div class="tag tools at-tr more">${h.buttons()}</div>
  <p class="tag at-bl more nums">${h.text("percent", "b")}${h.text("timeleft")}${h.text("retry")}</p><p class="tag at-br more temps">${heat(h)}</p>
  ${flag(h)}${nothing(h)}${bar}${head}`;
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
};
