// On top of your work: the page is the work, and the camera window floats over all of it, as in the app.
import { HEAD, LEAD, NOTE, TOUR, text, header, downloads, rows, footer, film, notice, SiteCamera, wire, narrow } from "../../2026-12-25-design-system-overhaul/site.js";

const part = (key, more = "") => `<section class="part" data-demo="${key}"><h2><i class="mark"></i>${TOUR[key][0]}</h2>${text(key)}${more}</section>`;
const side = () => Math.max(40, (innerWidth - 1240) / 2), column = () => (innerWidth < 1160 ? 400 : 500);

export default {
  key: "work", name: "On top of your work", sheet: "light",
  idea: "The page is your work. The camera window floats over all of it, from the first screen to the last line.",
  page: () => `${header()}<main><div class="tour"><div class="hold"></div>
    <section class="hero" data-demo="hero"><h1>${HEAD}</h1><p class="lead">${LEAD}</p>${downloads()}<p class="quiet">${NOTE}</p></section>
    ${part("details")}${part("light")}${part("size")}${part("timelapse", film())}${part("alerts", notice())}${part("network")}</div>
    ${rows()}</main>${footer()}`,
  start(page) {
    const el = document.createElement("div"); page.querySelector(".hold").append(el);
    const docked = narrow;
    const demo = window.demo = new SiteCamera(el, {
      docked,
      spot(show, W, H) {
        if (docked()) { const w = show === "size" ? Math.min(240, W * 0.7) : W; return { x: W - w, y: H - (w * 9) / 16, width: w }; }
        const free = W - side() - column() - 64 - 40, small = show === "size" || show === "install";
        const width = small ? 320 : Math.min(show === "hero" ? 680 : 600, free, ((H - 120) * 16) / 9), right = Math.min(side(), 60);
        return small ? { x: W - width - 24, y: H - 180 - 24, width } : { x: W - width - Math.max(right, (free + 40 - width) / 2), y: (H - (width * 9) / 16) / 2, width };
      },
    });
    wire(page, (show) => demo.tell(show));
  },
};
