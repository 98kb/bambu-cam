// Direction C, the wildcard, Agent frame: the sign is the edge of the window, in a new colour, so it covers no part of the picture.
// The tray icon gets a mark of the same colour. Each opt-in first asks a question, as before pictures leave the network.
// It departs from DESIGN.md: a new colour, a frame and a mark on the tray icon.
import { base, eye, said, trayTip, check, now, state, R4, R16 } from "../common.js";

export const meta = { key: "c", name: "Agent frame", wildcard: true, line: "A blue frame around the window and a blue mark on the tray icon. Each opt-in asks a question first." };

const ask = {
  agent: (h) => `<h3>Let agents read your prints?</h3>
    <p>AI agents on this computer, such as Claude Code, can then read the print status, alerts and timelapses. They cannot change anything.</p>
    <p class="small">${R4} ${R16}</p>
    <div class="actions"><i></i><button type="button" class="edge" data-agent-answer="no">Do not connect</button><button type="button" class="edge" data-agent-answer="yes">Connect agents</button></div>`,
  pictures: (h) => `<h3>Let agents see the camera?</h3>
    <div class="split"><p>Agents can then see the camera picture and the timelapse videos, and send them to their AI provider.</p><figure><img alt="The camera picture now" src="${h.shot}"><figcaption>A picture like this one</figcaption></figure></div>
    <div class="actions"><i></i><button type="button" class="edge" data-agent-answer="no">Do not show</button><button type="button" class="edge" data-agent-answer="yes">Show pictures</button></div>`,
};

export const pages = [["agent", "Agent", "alerts"]];
export const bodies = {
  agent: (h) => {
    if (h.p.agentAsk) return `<div class="agent-ask" role="group" aria-label="Question">${ask[h.p.agentAsk](h)}</div>`;
    const a = now(h), item = (k, l, t, off) => check(h, k, l, t, { off }).replace('data-set=', 'data-agent-ask="' + k + '" data-was=');
    return `${item("agent", "Agent connection", "Agents on this computer can read the print status, alerts and timelapses. They cannot change anything.").replace("</p></div>", `<br><span class="is">${state(a)}</span></p></div>`)}
      ${item("pictures", "Camera pictures", h.p.agent ? "Agents can also see the camera picture and the timelapse videos." : "Turn on the agent connection first.", !h.p.agent)}
      <p class="small agent-note">${R4} Pictures go only with Camera pictures on. ${R16}</p>`;
  },
};

export const look = {
  ...base,
  camera: (h) => base.camera(h) + `<i class="agent-frame" role="img"></i><span class="agent-eye">${eye}</span>`,
  agentSign(desk, a) {
    const f = desk.el.querySelector(".agent-frame");
    if (a.n) { f.setAttribute("aria-label", said(a)); f.title = said(a); } else { f.removeAttribute("aria-label"); f.removeAttribute("title"); }
    trayTip(desk, a);
  },
  install(desk) {
    const app = desk.app, focus = (sel) => { app.focus = sel; };
    desk.box.addEventListener("change", (e) => {
      const k = e.target.dataset.agentAsk; if (!k) return;
      if (e.target.checked) { e.target.checked = false; focus('[data-agent-answer="no"]'); return app.set({ agentAsk: k }); }
      app.p[k] = false; app.change();
    });
    desk.box.addEventListener("click", (e) => {
      const b = e.target.closest("[data-agent-answer]"); if (!b) return;
      const k = app.p.agentAsk; if (b.dataset.agentAnswer === "yes") app.p[k] = true;
      focus(`[data-agent-ask="${k}"]`); app.set({ agentAsk: "" });
    });
    desk.box.addEventListener("keydown", (e) => { if (e.key === "Escape" && app.p.agentAsk) { e.preventDefault(); e.stopPropagation(); const k = app.p.agentAsk; focus(`[data-agent-ask="${k}"]`); app.set({ agentAsk: "" }); } }, true);
    const page = app.set.bind(app);
    app.set = (c) => page("page" in c && c.page !== "agent" ? { ...c, agentAsk: "" } : c);
  },
};
