// Your desktop: the page is a real screen with work on it. Each part of the tour is a window that you could have open, and the camera window is on top.
import { NOTE, STEPS, header, downloads, install, footer, film, notice } from "../../2026-12-25-design-system-overhaul/site.js";
import { HEAD, LEAD, WORDS, say, float } from "../../2026-12-25-design-system-overhaul/float.js";

const frame = (name, body) => `<p class="title" aria-hidden="true"><span>${name}</span><i></i><i></i><i></i></p><div class="in">${body}</div>`;
const win = (key, kind, name, body) => `<section class="part ${kind}" data-demo="${key}"><div class="win">${frame(name, body)}</div></section>`;
const h = (key) => `<h2>${WORDS[key][0]}</h2>`;

export default {
  key: "desk", name: "Your desktop", sheet: "light", styles: ["float.css"], classes: "floats",
  idea: "The page is a screen with work on it. Each part is a window that you could have open: a chat, a list, a video, a terminal. The camera window is on top of all of them.",
  page: () => `${header()}<main><div class="tour"><div class="hold"></div>
    <section class="hero" data-demo="hero"><h1>${HEAD}</h1><p class="lead">${LEAD}</p>${downloads()}<p>${NOTE}</p>
      <div class="win behind" aria-hidden="true">${frame("Spring garden notes", "<p><b>Spring garden notes</b></p><p>Start the tomatoes indoors in the last week of February. The south window gets six hours of sun, so two trays fit.</p><p>The planters on the balcony need drainage. Print three in PETG: PLA goes soft in the July sun.</p><p>Order seeds before the end of January. Last year the good ones were gone by the second week.</p><p>Move the rain barrel closer to the shed.</p>")}</div></section>
    ${win("details", "chat", "Kitchen, 2 people", `<p class="them" aria-hidden="true">Dinner in 10?</p><div class="me">${h("details")}</div><div class="them">${say("details")}</div>`)}
    ${win("light", "todo", "Before bed", `<p class="done" aria-hidden="true"><s>Dishes</s></p><p class="done" aria-hidden="true"><s>Feed the cat</s></p><div class="task">${h("light")}${say("light")}</div>`)}
    ${win("size", "draw", "Untitled drawing", `<div class="sel"><b></b><b></b><b></b><b></b>${h("size")}${say("size")}</div>`)}
    ${win("timelapse", "movie", "Benchy 2026-12-24 21.40.mp4", `${film()}<div class="under">${h("timelapse")}${say("timelapse")}</div>`)}
    ${win("alerts", "sheet", "Spools.ods", `<table aria-hidden="true"><tr><th></th><th>A</th><th>B</th><th>C</th></tr><tr><th>1</th><td>Spool</td><td>Colour</td><td>Left</td></tr><tr><th>2</th><td>PLA</td><td>White</td><td>340 g</td></tr><tr><th>3</th><td>PETG</td><td>Orange</td><td>90 g</td></tr></table>${notice()}<div class="under">${h("alerts")}${say("alerts")}</div>`)}
    ${win("network", "text", "privacy.txt", `${h("network")}${say("network")}`)}</div>
    <section class="install" id="install" data-demo="install"><h2>Install it</h2>
      ${STEPS.map(([k, t]) => `<div class="step ${k}" id="install-${k}"><div class="win">${frame({ windows: "Setup", linux: "Terminal", connect: "Connect your printer", printers: "Printers" }[k], `<h3>${t}</h3>${install[k]}`)}</div></div>`).join("")}</section></main>${footer()}`,
  start(page) {
    const behind = page.querySelector(".behind");
    float(page, { column: () => (innerWidth < 1160 ? 400 : 540), big: 560, hero(W, H) {
      // over the lower right corner of the notes
      const r = behind.getBoundingClientRect(), o = page.querySelector(".hold").getBoundingClientRect(), width = Math.min(480, r.width * 0.86), y = r.bottom - o.top + scrollY * 0 - (width * 9) / 16 + 46;
      return { x: Math.min(W - width - 24, r.right - width + 28), y: Math.min(H - (width * 9) / 16 - 20, Math.max(80, y)), width };
    } });
  },
};
