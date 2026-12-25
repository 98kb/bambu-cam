// The share image of each direction of round 1, and the chosen one of round 2 from the shared prototype.
import { HEAD, LEAD, TOUR } from "../2026-12-25-design-system-overhaul/site.js";
import { brand, website, share as show, readmeButtons } from "../2026-12-25-design-system-overhaul/share.js";

const SHARE = {
  work: `${brand}<h1>${HEAD}</h1><p class="lead">${LEAD}</p><p class="for">Free, for Windows and Linux</p><div class="shot"></div>`,
  scroll: `<div class="shot"></div><div class="pane">${brand}<h1>${HEAD}</h1><p class="lead">${LEAD}</p></div>`,
  layers: `${brand}<div class="stack"><div class="layer on"><h1>${HEAD}</h1><p class="lead">${LEAD}</p></div><p class="layer">${TOUR.timelapse[0]}</p><p class="layer">${TOUR.alerts[0]}</p></div><div class="shot"></div>`,
};
const SPOT = { work: { zoom: 1.5, x: 604, y: 170, width: 556 }, scroll: { zoom: 2, x: 0, y: 0, width: 1200, height: 630 }, layers: { zoom: 1.5, x: 596, y: 176, width: 568 } };
export const share = (key, host) => show(key === "bench" ? website : { key, head: HEAD, sheet: key === "work" ? "light" : "dark", spot: SPOT[key], html: SHARE[key] }, host);
export { readmeButtons };
