// The share image of the website, and the two buttons of the README. The camera window in the image is the real one, at rest.
import { SAYS, SiteCamera, button } from "./site.js";
import { HEAD } from "./float.js";
import { BOAT, SPOOL, NOZZLE } from "./website.js";
import { appIcon } from "./icons.js";

export const brand = `<p class="brand">${appIcon("layer", 256)}Bambu Cam</p>`;
export const website = { key: "bench", head: HEAD, sheet: "dark", spot: { zoom: 1.5, x: 610, y: 150, width: 530 },
  html: `${SPOOL}<div class="sheet">${BOAT}<i></i></div><svg class="line" viewBox="0 0 1200 630" aria-hidden="true">${["#0006", "#ff7a1f", "#ffc79b"].map((c, i) => `<path transform="translate(${[4, 0, -2][i]} ${[6, 0, -2][i]})" fill="none" stroke="${c}" stroke-width="${[11, 10, 2.5][i]}" d="M1120 60C1250 210 1230 500 1000 470S576 310 576 446"/>`).join("")}</svg>${brand}<h1>${HEAD}</h1><p class="lead">A small live camera window for Bambu Lab printers. Free, for Windows and Linux.</p><div class="shot"></div>${NOZZLE}<b class="last"></b><div class="ground"></div>` };

/** 1200 by 630 px, the size that chat apps and social pages expect. */
export function share({ key, head, sheet, spot: s, html }, host) {
  const box = Object.assign(document.createElement("div"), { className: `share share-${key} site look-bambu` }); box.dataset.sheet = sheet;
  box.setAttribute("role", "img"); box.setAttribute("aria-label", `Bambu Cam: a floating camera window that shows a 3D print in progress, with the headline ${head}`);
  box.innerHTML = html; host.append(box);
  const el = document.createElement("div"); el.style.cssText = `position:absolute;left:${s.x / s.zoom}px;top:${s.y / s.zoom}px;width:${s.width / s.zoom}px;height:${(s.height || (s.width * 9) / 16) / s.zoom}px;zoom:${s.zoom}`;
  box.querySelector(".shot").append(el);
  new SiteCamera(el, { still: true, spot: () => ({ x: 0, y: 0, width: s.width / s.zoom, height: s.height && s.height / s.zoom }) }, { picture: "entry", percent: 58 });
  el.inert = true;
  return box;
}
/** A page on GitHub can be light or dark, so each button has its own ground. */
export const readmeButtons = (key) => `<span class="rb look-bambu rb-${key}" role="img" aria-label="${SAYS.windows[0]}">${button("windows", true, "span")}</span> <span class="rb look-bambu rb-${key}" data-sheet="dark" role="img" aria-label="${SAYS.linux[0]}">${button("linux", false, "span")}</span>`;
