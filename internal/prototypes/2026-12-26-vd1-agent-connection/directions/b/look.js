// Direction B, A button in the toolbar: the sign is the way to its setting. At rest it is a small tag in the top-right corner;
// on hover it is the first button of the toolbar, and it opens the Agent page. That page has one choice row, so pictures cannot be on alone.
import { base, prompt, eye, said, state, trayTip, fill, now, R4, R16 } from "../common.js";

export const meta = { key: "b", name: "A button in the toolbar", line: "At rest the sign is a small tag top right. On hover it is a toolbar button that opens the Agent page. One choice row: Off, Status, Status and pictures." };

const LEVELS = [["off", "Off"], ["status", "Status"], ["pictures", "Status and pictures"]];
const TEXT = {
  off: "No agent can connect.",
  status: "Agents on this computer, such as Claude Code, can read the print status, alerts and timelapses. Not the camera.",
  pictures: "As Status, and agents can also see the camera picture and the timelapse videos.",
};
const level = (p) => (!p.agent ? "off" : p.pictures ? "pictures" : "status");

export const pages = [["agent", "Agent", "alerts"]];
export const bodies = {
  agent: (h) => {
    const a = now(h), k = level(h.p);
    return `<fieldset class="choice" data-legend="agents"><legend>Agents can read</legend><div class="seg">${LEVELS.map(([v, l]) => `<label><input type="radio" name="agents-${h.n}" data-level value="${v}" ${v === k ? "checked" : ""}><span>${l}</span></label>`).join("")}</div>
      <p class="small">${TEXT[k]} They cannot change anything.<br><span class="is">${state(a).replace(/^(On|Off)\. ?/, "") || "Off."}</span></p></fieldset>
      <p class="small agent-note">${R4} Pictures go only with Status and pictures. ${R16}</p>`;
  },
};

export const look = {
  ...base,
  camera: (h) => base.camera(h)
    .replace('<div class="tag tools at-tr more">', `<div class="tag tools at-tr more"><button type="button" class="agent-open" data-agent-open></button>`)
    + `<p class="tag at-tr shut agent-rest"><span class="agent" role="img"></span></p>`
    + `<div class="tag tools at-br more agent-small"><button type="button" class="agent-open" data-agent-open></button></div>`,   // 300 px or less: the toolbar is full, and the temperatures are not there
  agentSign(desk, a) {
    const icons = a.n ? prompt + (a.pictures ? eye : "") : "";
    fill(desk, ".agent", icons, a.n ? said(a) : "");
    fill(desk, ".agent-open", icons, a.n ? `${said(a)}. Agent settings` : "");
    trayTip(desk, a);
  },
  install(desk) {
    desk.cam.addEventListener("click", (e) => { if (!e.target.closest("[data-agent-open]")) return; e.stopPropagation(); desk.act("options"); desk.app.set({ page: "agent" }); desk.app.focus = "[data-level]:checked"; desk.refresh(); }, true);
    desk.box.addEventListener("change", (e) => { if (!("level" in e.target.dataset)) return; const v = e.target.value; Object.assign(desk.app.p, { agent: v !== "off", pictures: v === "pictures" }); desk.app.change(); });
  },
};
