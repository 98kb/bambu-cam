// Direction A, With the name: "beta" is part of the name and the version, said where the name is said. No new part, no new colour.
import { onProgram, afterBrand, SUB } from "../common.js";

export const meta = { key: "a", name: "With the name", line: "“beta” follows the name: “Bambu Cam beta”, in soft text, and the version is “1.14.0 beta”. Release title: “Bambu Cam 1.15.0 beta”." };

export const label = {
  app: (look) => onProgram(look, (html) => html
    .replace(/(<h2 id="panel-\d+" tabindex="-1">)Bambu Cam<\/h2>/, '$1Bambu Cam <span class="beta-word">beta</span></h2>')
    .replace(/version (1\.\d+\.\d+)([.)])/, "version $1 beta$2")),
  site: (doc) => afterBrand(doc, ' <span class="beta-word">beta</span>'),
  readme: (md) => md.replace(SUB, "<sub>Beta. Unofficial: Bambu Cam is not affiliated with or endorsed by Bambu Lab.</sub>"),
  css: {
    site: ".top .brand .beta-word { margin-left: -4px; font-weight: 400; color: var(--soft); }",
  },
};
export const appCss = ".panel-inside h2 .beta-word { font-weight: 400; color: var(--soft); }";
