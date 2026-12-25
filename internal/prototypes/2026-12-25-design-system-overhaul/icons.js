// The app icon and the tray icon, signed off in VD5: "layer". The other drawings are the ones of before, and the rejected ones that the VD5 page still shows.
// An app icon has two drawings, as today: a full one, and a small one for 16 to 48 px.
// A tray icon is drawn on whole pixels for each size, so that its edges are sharp.

const NOW = "#ff7a1f", TILE = "#14181a", PALE = "#eef1f2", OUT = "#0c0f10";
const box = (x, y, w, h, r, fill) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
const svg = (view, body, cls = "") => `<svg class="${cls}" viewBox="0 0 ${view} ${view}" aria-hidden="true">${body}</svg>`;
const tile = (r) => box(16, 16, 224, 224, r, TILE);
const rows = (x, w, h, list, r, fill) => list.map((y) => box(x, y, w, h, r, fill)).join("");

const HEAD = (x, y, s, fill, lens) => `<g transform="translate(${x} ${y}) scale(${s})"><path fill="${fill}" d="M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"/><circle cx="11" cy="7" r="3.5" fill="${lens}"/><circle cx="11" cy="7" r="1.2" fill="${fill}"/></g>`;

const APP = {
  today: {
    full: box(16, 16, 224, 224, 52, "#1b1d21") + rows(46, 110, 24, [71, 101, 131, 161], 12, NOW) + `<path fill="${NOW}" d="M166 119Q166 112 172.1 108.5L203.9 90.46Q210 87 210 94L210 162Q210 169 203.9 165.5L172.1 147.5Q166 144 166 137Z"/>`,
    small: box(16, 16, 224, 224, 52, "#1b1d21") + rows(40, 104, 32, [64, 112, 160], 16, NOW) + `<path fill="${NOW}" d="M160 118Q160 112 164.9 108.5L211.1 75.49Q216 72 216 78L216 178Q216 184 211.1 180.5L164.9 147.5Q160 144 160 138Z"/>`,
  },
  // all layers orange, as today, with the square ends of the look
  mark: {
    full: tile(36) + rows(44, 114, 24, [68, 100, 132, 164], 4, NOW) + `<path fill="${NOW}" stroke="${NOW}" stroke-width="8" stroke-linejoin="round" d="M172 114l36-23v74l-36-23Z"/>`,
    small: tile(36) + rows(40, 112, 32, [64, 112, 160], 4, NOW) + `<path fill="${NOW}" stroke="${NOW}" stroke-width="8" stroke-linejoin="round" d="M172 114l40-33v94l-40-33Z"/>`,
  },
  // finished layers are pale, and the layer that prints now is orange: the progress bar of the camera window
  layer: {
    full: tile(36) + box(44, 68, 74, 24, 4, NOW) + rows(44, 114, 24, [100, 132, 164], 4, PALE) + `<path fill="${PALE}" stroke="${PALE}" stroke-width="8" stroke-linejoin="round" d="M172 129l36-22v74l-36-22Z"/>`,
    small: tile(36) + box(40, 64, 72, 32, 4, NOW) + rows(40, 112, 32, [112, 160], 4, PALE) + `<path fill="${PALE}" stroke="${PALE}" stroke-width="8" stroke-linejoin="round" d="M172 137l40-25v80l-40-25Z"/>`,
  },
  // the print head of the camera window prints the camera
  head: {
    full: tile(36) + HEAD(50, 34, 4.4, NOW, TILE) + rows(44, 114, 20, [128, 154, 180], 4, PALE) + `<path fill="${PALE}" stroke="${PALE}" stroke-width="8" stroke-linejoin="round" d="M172 151l36-18v62l-36-18Z"/>`,
    small: tile(36) + `<path fill="${NOW}" d="M56 40h80v48h-16l-14 22h-20l-14-22H56Z"/><circle cx="96" cy="63" r="13" fill="${TILE}"/>` + rows(40, 112, 32, [120, 168], 4, PALE) + `<path fill="${PALE}" stroke="${PALE}" stroke-width="8" stroke-linejoin="round" d="M172 147l40-22v70l-40-22Z"/>`,
  },
};
export const appIcon = (key, px = 256) => svg(256, `<title>Bambu Cam</title>${APP[key][px <= 48 ? "small" : "full"]}`, "app-icon");
/** The glyph without its tile, for the pictures of the installer. */
export const glyph = (key) => svg(256, APP[key].full.replace(/^<rect[^>]*>/, ""));

// x, width and height of a layer, gap, first y, x and width of the lens, size of the mark
const GRID = { 16: [1, 9, 3, 1, 2, 11, 4, 6], 20: [1, 11, 4, 1, 3, 13, 6, 7], 22: [1, 13, 4, 1, 4, 15, 6, 8], 24: [2, 13, 4, 2, 4, 16, 6, 8], 32: [2, 18, 6, 2, 5, 22, 8, 11] };
let serial = 0;
export const TRAY_SIZES = Object.keys(GRID).map(Number);
/** state: live | clip | none | hidden. `light` is a light bar. */
export function trayIcon(key, state, px, light) {
  const [x, w, h, gap, y, lx, lw, m] = GRID[px], all = 3 * h + 2 * gap, ink = light ? "#1e1e1e" : "#f0f0f0", line = px >= 24 ? 1.5 : 1;
  const ys = [0, 1, 2].map((i) => y + i * (h + gap)), a = Math.round(all * 0.2), mid = y + all / 2;
  const lens = (d = 0) => `M${lx + d} ${mid - a + d * 0.6}L${lx + lw - d} ${y + d * 1.8}V${y + all - d * 1.8}L${lx + d} ${mid + a - d * 0.6}Z`;
  const open = (i) => `<rect x="${x + line / 2}" y="${ys[i] + line / 2}" width="${w - line}" height="${h - line}" fill="none" stroke="${ink}" stroke-width="${line}"/>`;
  const openLens = `<path d="${lens(line / 2)}" fill="none" stroke="${ink}" stroke-width="${line}"/>`;
  const solid = (list, fill = ink) => list.map((i) => box(x, ys[i], w, h, 0, fill)).join(""), full = `<path fill="${ink}" d="${lens()}"/>`;
  if (key === "today") {
    const dot = { live: "#34d378", clip: "#eb4034", none: "#f5b43c" }[state], c = light ? "#1e1e1e" : "#f0f0f0", r = light ? "#f0f0f0" : "#1e1e1e";
    return `<svg class="tray-icon" width="${px}" height="${px}" viewBox="0 0 64 64" aria-hidden="true"><g fill="${c}">${[8, 24, 40].map((v) => box(4, v, 36, 12, 6, c)).join("")}<path d="M44 22 60 12v36L44 38Z"/></g>${dot ? `<circle cx="50" cy="50" r="10" fill="${dot}" stroke="${r}" stroke-width="3"/>` : ""}</svg>`;
  }
  let body;
  if (key === "mark") {                    // the camera never changes; a square beside it has the state
    const at = px - m, id = `cut-${++serial}`, on = state === "clip" || state === "none";
    const cam = on ? `<mask id="${id}"><rect width="${px}" height="${px}" fill="#fff"/><rect x="${at - 1}" y="${at - 1}" width="${m + 1}" height="${m + 1}" fill="#000"/></mask><g mask="url(#${id})">${solid([0, 1, 2])}${full}</g>` : `<g${state === "hidden" ? ' opacity=".6"' : ""}>${solid([0, 1, 2])}${full}</g>`;
    body = cam + (state === "clip" ? box(at, at, m, m, 0, light ? OUT : NOW) + (light ? box(at + 1, at + 1, m - 2, m - 2, 0, NOW) : "") : state === "none" ? `<rect x="${at + 0.75}" y="${at + 0.75}" width="${m - 1.5}" height="${m - 1.5}" fill="none" stroke="${ink}" stroke-width="1.5"/>` : "");
  } else if (key === "layer") {            // the camera itself is the state
    body = state === "none" ? [0, 1, 2].map(open).join("") + openLens : state === "hidden" ? solid([0, 1, 2]) + openLens
      : state === "clip" ? (light ? box(x - 1, y - 1, w + 2, h + 2, 0, OUT) + box(x, y + h, w, gap, 0, OUT) : "") + solid([1, 2]) + solid([0], NOW) + full : solid([0, 1, 2]) + full;
  } else {                                 // the app icon, with its own dark tile
    const u = px / 16, r = (n) => Math.round(n * u), t = r(2), low = [r(9), r(12)], c = state === "none" ? "#a7b1b5" : PALE, headAt = r(3), hw = r(6), hh = r(3);
    const bars = low.map((v) => (state === "none" ? `<rect x="${r(2) + 0.5}" y="${v + 0.5}" width="${r(8) - 1}" height="${Math.max(1, t - 1)}" fill="none" stroke="${c}"/>` : box(r(2), v, r(8), t, 0, c))).join("");
    const l = `M${r(11)} ${r(11)}L${r(14)} ${r(9)}V${r(14)}L${r(11)} ${r(12)}Z`;
    const f = state === "clip" ? NOW : PALE;
    body = `<rect width="${px}" height="${px}" rx="${r(2.5)}" fill="${TILE}"/>${light ? "" : `<rect x=".5" y=".5" width="${px - 1}" height="${px - 1}" rx="${r(2.5)}" fill="none" stroke="#6f7a7f"/>`}${bars}<path d="${l}" fill="${state === "none" ? "none" : c}" ${state === "none" ? `stroke="${c}"` : ""}/>`
      + (state === "live" || state === "clip" ? box(headAt, r(2), hw, hh, 0, f) + box(headAt + r(1), r(2) + hh, hw - 2 * r(1), r(1), 0, f) + box(headAt + r(2), r(2) + hh + r(1), hw - 2 * r(2), r(1), 0, f) : "");
  }
  return `<svg class="tray-icon" width="${px}" height="${px}" viewBox="0 0 ${px} ${px}" shape-rendering="${key === "head" ? "auto" : "geometricPrecision"}" aria-hidden="true">${body}</svg>`;
}
