// VD1 of the agent connection plan, signed off on 2026-12-26: In the state tag (internal/prototypes/2026-12-26-vd1-agent-connection/signoff.md).
// The sign is a fact of the print, so it sits in the tag that says how the print is going. The tray icon keeps its drawing; its tooltip names the agent.
// The connection and the pictures are two check boxes on their own settings page.
import base, { extra } from "./look.js";
import { tip } from "./words.js";

const svg = (name, body) => `<svg class="i i-${name}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
/** A prompt: a program on this computer. Line drawing on the 24-unit grid, square ends. */
export const prompt = svg("prompt", '<path d="M4.5 7 9.5 12l-5 5M12 17.5h7.5"/>');
export const eye = svg("eye", '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>');

/** The sign, in words. "Connected" means that a session keeps the connection open, not that it reads now. */
export const said = (a) => `${a.n === 1 ? "An agent is" : `${a.n} agents are`} connected${a.pictures ? ". It can see the camera pictures" : ""}`;
export const short = (a) => `${a.n === 1 ? "Agent" : `${a.n} agents`} connected`;
export const state = (a) => (!a.on ? "Off." : !a.n ? "On. No agent is connected." : `On. ${a.n === 1 ? "An agent is" : `${a.n} agents are`} connected.`);

/** The tray icon keeps its drawing (DESIGN.md: no dot or badge); its tooltip names the agent. */
export const trayTip = (desk, a) => {
  if (!a.n) return;
  const t = `${tip(desk.trayState())} · ${short(a)}`;
  desk.tray.title = t; desk.tray.setAttribute("aria-label", t);
};

/** Put the sign into every node that asks for it. */
export const fill = (desk, sel, html, label) => {
  for (const el of desk.el.querySelectorAll(sel)) {
    if (el.dataset.drawn !== html) { el.innerHTML = html; el.dataset.drawn = html; }
    if (label) { el.setAttribute("aria-label", label); el.title = label; } else { el.removeAttribute("aria-label"); el.removeAttribute("title"); }
  }
};

/** A check box as in DESIGN.md, which can also be not available. */
export const check = (h, key, label, text, { on = h.p[key], off = false, more = "" } = {}) =>
  `<div class="check${off ? " off" : ""}"><label><input type="checkbox" data-set="${key}" ${on ? "checked" : ""} ${off ? "disabled" : ""} aria-describedby="${key}-${h.n}"><span>${label}</span></label><p class="small" id="${key}-${h.n}">${text}${more}</p></div>`;

// R4 and R16, in plain words
export const R4 = "What an agent reads goes to its AI provider, so it leaves this computer.";
export const R16 = "Read-only is only for this connection. The agent's own permissions decide what else it can open, such as the settings file with the access code.";
/** The agent state inside a settings page: h.w is the world of the game. */
export const now = (h) => ({ on: h.p.agent, pictures: h.p.pictures, n: h.p.agent ? h.w.agents : 0 });

const sign = '<span class="agent" role="img"></span>';

const pages = [["agent", "Agent", "alerts"]];
const bodies = {
  agent: (h, desk) => {
    const a = now(h);
    return `${check(h, "agent", "Agent connection", "Agents on this computer, such as Claude Code, can read the print status, alerts and timelapses. They cannot change anything.", { more: `<br><span class="is">${state(a)}</span>` })}
      ${check(h, "pictures", "Camera pictures", h.p.agent ? "Agents can also see the camera picture and the timelapse videos." : "Turn on the agent connection first.", { off: !h.p.agent })}
      <p class="small agent-note">${R4} Pictures go only with Camera pictures on. ${R16}</p>`;
  },
};

export const agentLook = {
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

extra.pages.push(...pages); Object.assign(extra.bodies, bodies);
