// Direction A, In the state tag: the sign is a fact of the print, so it sits in the tag that says how the print is going.
// The connection and the pictures are two check boxes on their own settings page.
import { base, prompt, eye, said, state, trayTip, fill, check, now, R4, R16 } from "../common.js";

const sign = '<span class="agent" role="img"></span>';
export const meta = { key: "a", name: "In the state tag", line: "The sign is part of the state tag in the top-left corner. Two check boxes on an Agent page." };

export const pages = [["agent", "Agent", "alerts"]];
export const bodies = {
  agent: (h, desk) => {
    const a = now(h);
    return `${check(h, "agent", "Agent connection", "Agents on this computer, such as Claude Code, can read the print status, alerts and timelapses. They cannot change anything.", { more: `<br><span class="is">${state(a)}</span>` })}
      ${check(h, "pictures", "Camera pictures", h.p.agent ? "Agents can also see the camera picture and the timelapse videos." : "Turn on the agent connection first.", { off: !h.p.agent })}
      <p class="small agent-note">${R4} Pictures go only with Camera pictures on. ${R16}</p>`;
  },
};

export const look = {
  ...base,
  camera: (h) => base.camera(h)
    .replace(/(<p class="tag at-tl shut">[\s\S]*?)<\/p>/, `$1${sign}</p>`)
    .replace(/(<p class="tag at-tl more">[\s\S]*?)<\/p>/, `$1${sign}</p>`)
    + `<p class="tag at-tl agent-dock">${sign}</p>`,
  agentSign(desk, a) {
    fill(desk, ".agent", a.n ? prompt + (a.pictures ? eye : "") : "", a.n ? said(a) : "");
    trayTip(desk, a);
  },
};
