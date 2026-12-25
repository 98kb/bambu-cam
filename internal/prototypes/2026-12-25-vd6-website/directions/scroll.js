// One print: the first screen is the camera window itself, and scrolling prints the boat. At the end, the window is small, over the install steps.
import { HEAD, LEAD, NOTE, TOUR, text, header, downloads, rows, footer, notice, SiteCamera, wire, narrow } from "../../2026-12-25-design-system-overhaul/site.js";

const part = (key, title = TOUR[key][0], more = "", cls = "") => `<section class="part ${cls}" data-demo="${key}"><div class="pane"><h2>${title}</h2>${text(key)}${more}</div></section>`;
const SMALL = ["size", "install"];

export default {
  key: "scroll", name: "One print", sheet: "light",
  idea: "The first screen is the camera window. You scroll, and the boat prints. When it is done, the window goes small, over the install steps.",
  page: () => `${header()}<main><div class="tour"><div class="hold"></div>
    <section class="part hero" data-demo="hero"><div class="pane"><h1>${HEAD}</h1><p class="lead">${LEAD}</p>${downloads()}<p class="quiet">${NOTE}</p></div></section>
    ${part("details")}${part("light")}${part("alerts", TOUR.alerts[0], notice())}${part("network")}${part("timelapse", "", '<p class="aside">You have just scrolled through one.</p>')}${part("size", TOUR.size[0], "", "plain")}</div>
    <div class="after">${rows()}${footer()}</div></main>`,
  start(page) {
    const hold = page.querySelector(".hold"), tour = page.querySelector(".tour"), el = document.createElement("div"); hold.append(el);
    page.querySelector("[data-demo=timelapse] h2").textContent = TOUR.timelapse[0];
    const demo = window.demo = new SiteCamera(el, {
      docked: narrow, scrolls: true,
      shows: Object.fromEntries(["timelapse", "size", "install"].map((k) => [k, { status: "finished" }])),
      spot(show, W, H) {
        const small = SMALL.includes(show);
        if (narrow()) return show === "size" ? { x: W - 252, y: H - 147, width: 240 } : { x: 0, y: 0, width: W, height: H };
        return small ? { x: W - (show === "size" ? 480 : 320) - 24, y: H - (show === "size" ? 270 : 180) - 24, width: show === "size" ? 480 : 320 } : { x: 0, y: 0, width: W, height: H };
      },
    }, { percent: 5 });
    const move = () => {
      const end = page.querySelector("[data-demo=timelapse]"), to = end.offsetTop + end.offsetHeight / 2 - innerHeight * 0.55;
      demo.print(5 + (scrollY / Math.max(1, to)) * 94);
    };
    addEventListener("scroll", () => requestAnimationFrame(move), { passive: true }); move();
    wire(page, (show) => { demo.tell(show); move(); });
  },
};
