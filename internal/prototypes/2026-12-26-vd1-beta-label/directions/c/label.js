// Direction C, the wildcard, A beta tag: "Beta" on a piece of the website's masking tape, the same on every surface, like a label on a test print.
// The tape colour is in DESIGN.md for the website papers only; C takes it into the app and the README, so it departs from DESIGN.md.
// Hierarchy: the name leads. The tag is smaller, regular weight and low in saturation, so it reads after the name, not before it.
import { onProgram, afterBrand } from "../common.js";

export const meta = { key: "c", name: "A beta tag", wildcard: true, line: "“Beta” on a piece of the website’s masking tape, after the name on every surface. Smaller and quieter than the name. The tape goes outside the website, so it departs from DESIGN.md. Release title: “Bambu Cam 1.15.0 beta”." };

const TAG = '<span class="beta-tag">Beta</span>';
/** The README badge: a committed SVG file (.github/readme/beta.svg), so GitHub shows it with no outside service. GitHub cannot load B612 into an image, so its letters fall back to Verdana. */
export const BADGE = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20" viewBox="0 0 40 20"><rect width="40" height="20" rx="2" fill="#e8dcc0"/><text x="20" y="14" text-anchor="middle" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11.5" fill="#14181a">Beta</text></svg>');
export const label = {
  app: (look) => onProgram(look, (html) => html.replace(/(<h2 id="panel-\d+" tabindex="-1">)Bambu Cam<\/h2>/, `$1Bambu Cam ${TAG}</h2>`)),
  site: (doc) => afterBrand(doc, TAG),
  // the tag qualifies the one line that says what the app is, so it sits at the start of that line
  readme: (md) => md.replace('<p align="center">\n  A small live camera window', `<p align="center">\n  <img src="${BADGE}" height="20" alt="Beta" align="top">&nbsp; A small live camera window`),
  css: {
    // tape on the mat; with the chamber light off the tape goes dark, as on the papers, and the letters go light
    site: `.top .brand .beta-tag { margin-left: -2px; height: 20px; padding: 0 6px; display: inline-flex; align-items: center; border-radius: 2px; background: var(--tape); color: #14181a; font-size: 12px; font-weight: 400; rotate: -1deg; }
      body[data-lamp=off] .top .brand .beta-tag { color: #eef1f2; }`,
  },
};
// in the app the tape lies flat: the app is exact, and only the website papers are turned
export const appCss = `.panel-inside h2:has(.beta-tag) { display: flex; align-items: center; gap: 8px; }
  .panel-inside h2 .beta-tag { height: 18px; padding: 0 6px; display: inline-flex; align-items: center; border-radius: 2px; background: #e8dcc0; color: #14181a; font-size: 12px; font-weight: 400; line-height: 1; }`;
