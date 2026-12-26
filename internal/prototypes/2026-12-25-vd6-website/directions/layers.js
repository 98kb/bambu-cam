// Layers (wildcard): the first screen is the app icon. The layers on the left are the tour, and the camera window is the lens. The open layer is orange.
import { HEAD, LEAD, NOTE, TOUR, STEPS, text, header, downloads, install, footer, film, notice, system, SiteCamera, wire, narrow, calm } from "../../2026-12-25-design-system-overhaul/site.js";

const layer = (key, title, body, open, group = "tour") => `<details class="layer" name="${group}" data-layer="${key}" ${key === "linux" ? 'id="install-linux"' : ""} ${open ? "open" : ""}><summary>${title}</summary><div class="body">${body}</div></details>`;

export default {
  key: "layers", name: "Layers", wildcard: true, sheet: "dark",
  idea: "The first screen is the app icon: layers on the left, and the camera window as the lens. You open one layer at a time. It departs from DESIGN.md: large orange areas, a print texture, and a dark main button.",
  page: () => `<div class="first">${header()}<main class="icon"><div class="stack">
      ${layer("hero", `<h1>${HEAD}</h1>`, `<p class="lead">${LEAD}</p>${downloads()}<p>${NOTE}</p>`, true)}
      ${["details", "light", "size", "timelapse", "alerts", "network"].map((k) => layer(k, `<h2>${TOUR[k][0]}</h2>`, `${text(k)}${k === "timelapse" ? film() : k === "alerts" ? notice() : ""}`)).join("")}</div>
      <div class="lens"></div></main></div>
    <section class="install" id="install"><h2>Install it</h2><div class="two"><div class="stack">${STEPS.slice(0, 2).map(([k, t]) => layer(k, `<h3>${t}</h3>`, install[k], k === system, "install")).join("")}</div>
      <div class="plain">${STEPS.slice(2).map(([k, t]) => `<div class="step"><h3>${t}</h3><div>${install[k]}</div></div>`).join("")}</div></div></section>${footer()}`,
  start(page) {
    const first = page.querySelector(".first"), lens = page.querySelector(".lens"), el = document.createElement("div"); 
    const docked = narrow; (docked() ? lens : first).append(el);
    const demo = window.demo = new SiteCamera(el, {
      docked,
      spot(show, W, H) {
        if (docked()) { const w = show === "size" ? Math.min(240, W * 0.7) : W; return { x: W - w, y: H - (w * 9) / 16, width: w }; }
        const l = lens.getBoundingClientRect(), f = first.getBoundingClientRect(), width = show === "size" ? 320 : l.width, h = (width * 9) / 16;
        const x = l.left - f.left + (show === "size" ? l.width - width : 0), y = l.top - f.top + Math.max(0, (Math.min(l.height, innerHeight - 100) - h) / 2);
        return { x, y, width };
      },
    });
    addEventListener("resize", () => { const home = docked() ? lens : first; if (el.parentElement !== home) { home.append(el); demo.held = false; demo.settle(false); } });
        const tour = [...page.querySelectorAll("[name=tour]")];
    for (const d of tour) {
      d.addEventListener("toggle", () => { if (!d.open) return; demo.tell(d.dataset.layer); if (docked() && d.dataset.used) setTimeout(() => d.scrollIntoView({ block: "start", behavior: calm ? "instant" : "smooth" }), 280); });
      // one layer is always open, as in a choice row
      d.querySelector("summary").addEventListener("click", (e) => { d.dataset.used = ""; if (d.open) e.preventDefault(); });
    }
    page.addEventListener("click", (e) => { if (e.target.closest("[href='#install-linux']")) page.querySelector("#install-linux").open = true; });
    wire(page);
  },
};
