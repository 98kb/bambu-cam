// What the directions of round 2 share: warmer words, and the camera window that floats over the page.
import { TOUR, SiteCamera, wire, narrow } from "./site.js";

export const HEAD = "Stop walking to the printer.";
export const LEAD = "Bambu Cam is a small live camera window for Bambu Lab printers. It stays on top of whatever you are doing.";
export const WORDS = {
  ...TOUR,
  details: ["Still printing? Point at it.", ...TOUR.details.slice(1)],
  light: ["Lights off, from your chair", "One click on the bulb turns the light in the printer on or off. Try it on the demo."],
  size: ["As big or as small as you like", ...TOUR.size.slice(1)],
  timelapse: ["Every print becomes a film", "Turn on the timelapse once in the settings. Then each print becomes a video in your Videos folder. Just keep the app running and the chamber light on."],
};
export const say = (key) => WORDS[key].slice(1).map((t) => `<p>${t}</p>`).join("");

/** column: the width of the text. side: the space beside it. big: the largest window. */
export function float(page, { column, side = () => Math.max(40, (innerWidth - 1240) / 2), hero, big = 600 }) {
  const el = document.createElement("div"); page.querySelector(".hold").append(el);
  const demo = window.demo = new SiteCamera(el, {
    docked: narrow,
    spot(show, W, H) {
      if (narrow()) { const w = show === "size" ? Math.min(240, W * 0.7) : W; return { x: W - w, y: H - (w * 9) / 16, width: w }; }
      if (show === "size" || show === "install") return { x: W - 344, y: H - 204, width: 320 };
      const placed = show === "hero" && hero?.(W, H);
      if (placed) return placed;
      const free = W - side() - column() - 96, width = Math.min(big, free, ((H - 120) * 16) / 9);
      return { x: W - width - Math.max(Math.min(side(), 60), (free + 40 - width) / 2), y: (H - (width * 9) / 16) / 2, width };
    },
  });
  wire(page, (show) => demo.tell(show));
  return demo;
}
