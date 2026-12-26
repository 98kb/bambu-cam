// Direction C, the wildcard, A beta tag: one yellow tag, the same on every surface, like a sticker on a test print.
// It departs from DESIGN.md: a new colour (yellow), and a tag beside a title.
import { onProgram, afterBrand } from "../common.js";

export const meta = { key: "c", name: "A beta tag", wildcard: true, line: "The same yellow “Beta” tag on every surface, beside the name. A new colour, so it departs from DESIGN.md. Release title: “Bambu Cam 1.15.0 (Beta)”." };

const TAG = '<span class="beta-tag">Beta</span>';
/** The badge of the README: an SVG file in the repository, so GitHub shows it with no outside service. */
export const BADGE = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="58" height="26" viewBox="0 0 58 26"><rect width="58" height="26" rx="3" fill="#ffd23f"/><text x="29" y="17.5" text-anchor="middle" font-family="Verdana,DejaVu Sans,sans-serif" font-size="13" font-weight="700" fill="#1f0e03">Beta</text></svg>');
export const label = {
  app: (look) => onProgram(look, (html) => html.replace(/(<h2 id="panel-\d+" tabindex="-1">)Bambu Cam<\/h2>/, `$1Bambu Cam ${TAG}</h2>`)),
  site: (doc) => afterBrand(doc, TAG),
  readme: (md) => md.replace('<p align="center">\n  A small live camera window', `<p align="center"><img src="${BADGE}" height="26" alt="Beta"></p>\n\n<p align="center">\n  A small live camera window`),
  css: {
    site: ".top .brand .beta-tag { margin-left: -2px; height: 24px; padding: 0 8px; display: inline-flex; align-items: center; border-radius: 3px; background: #ffd23f; color: #1f0e03; font-size: 13px; font-weight: 700; }",
  },
};
export const appCss = ".panel-inside h2 .beta-tag { height: 20px; margin-left: 4px; padding: 0 7px; display: inline-flex; align-items: center; vertical-align: 3px; border-radius: 3px; background: #ffd23f; color: #1f0e03; font-size: 12px; font-weight: 700; }";
