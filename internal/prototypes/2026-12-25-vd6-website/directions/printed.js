// Printed: the same page as in round 1, but the page itself is a print. Big words, orange layers, and the light of the room is the chamber light.
import { NOTE, header, downloads, STEPS, install, footer, film, notice } from "../../2026-12-25-design-system-overhaul/site.js";
import { HEAD, LEAD, WORDS, say, float } from "../../2026-12-25-design-system-overhaul/float.js";

const part = (key, more = "") => `<section class="part" data-demo="${key}"><h2>${WORDS[key][0]}</h2>${say(key)}${more}</section>`;
export default {
  key: "printed", name: "Printed", sheet: "light", styles: ["float.css"], classes: "floats",
  idea: "The page itself is an orange print, as on the site today, with very large words. When the chamber light goes off, the page goes dark too.",
  page: () => `${header()}<main><div class="tour"><div class="hold"></div>
    <section class="hero" data-demo="hero"><h1>${HEAD}</h1><p class="lead">${LEAD}</p>${downloads()}<p>${NOTE}</p></section>
    ${part("details")}${part("light")}${part("size")}${part("timelapse", film())}${part("alerts", notice())}${part("network")}</div>
    <section class="install" id="install" data-demo="install"><h2>Install it</h2>${STEPS.map(([k, t]) => `<div class="step" id="install-${k}"><h3>${t}</h3><div>${install[k]}</div></div>`).join("")}</section></main>${footer()}`,
  start: (page) => float(page, { column: () => (innerWidth < 1160 ? 420 : 600), big: 640 }),
};
