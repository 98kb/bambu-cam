// The release channels game (plan 2026-12-26-2039) starts from the agent connection game, with its VD1 in place. A decision swaps a look in.
// A decision swaps a look in. A look can add: pages and bodies (look.js `extra`), its camera markup, and agentSign(desk, agent), which runs after each change.
import { AroundDesktop, world as fresh } from "./around.js";
import { defaults } from "./camera.js";

/** What the sign shows. `n` counts the agent sessions that keep the connection open now; none can connect while it is off. */
export const agent = (desk) => { const p = desk.app.p, n = p.agent ? desk.world.agents : 0; return { on: p.agent, pictures: p.pictures, n }; };
export const SESSIONS = { 0: "None", 1: "One", 2: "Two" };

export function play(el, look, { state = {}, world = {}, saved = {}, onchange = () => {} } = {}) {
  const desk = new AroundDesktop(el, look, { ...defaults, ...state }, Object.assign(world, { ...fresh, agents: 1, ...world }), saved, onchange);
  const base = desk.refresh.bind(desk);
  desk.refresh = () => {
    const p = desk.app.p;
    if (!p.agent) p.pictures = false;           // R3: turning the connection off also turns pictures off
    base();
    const a = agent(desk);
    Object.assign(desk.el.dataset, { agent: a.n ? (a.pictures ? "pictures" : "status") : a.on ? "waiting" : "off", agents: a.n });
    look.agentSign?.(desk, a);
  };
  desk.refresh();
  return desk;
}

/** A phone gets the same desktop, made smaller, so that the 480 px settings fit. */
export function fit(main, min = 520) {
  const go = () => { const k = Math.min(1, main.parentElement.clientWidth / min); main.style.zoom = k < 1 ? k : ""; };
  addEventListener("resize", go); go();
}
