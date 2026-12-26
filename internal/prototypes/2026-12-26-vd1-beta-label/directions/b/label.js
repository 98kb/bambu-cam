// Direction B, Say what it means: one plain sentence says what beta means for the user, where they decide to install or update.
import { onProgram, ISSUES } from "../common.js";

export const meta = { key: "b", name: "Say what it means", line: "One sentence where you install and update: “Bambu Cam is beta software. It is new, and some parts can change or fail.” With a way to report a problem. Release title: “Bambu Cam 1.15.0 beta”." };

const SAY = "It is new, and some parts can change or fail.";
export const label = {
  app: (look) => onProgram(look, (html) => html.replace(/(<div class="body">[\s\S]*?)(<\/div><div class="actions">)/, `$1<div class="beta-say"><p>Bambu Cam is beta software.</p><p class="small">${SAY} <a class="text" href="${ISSUES}" target="_blank" rel="noopener">Report a problem</a></p></div>$2`)),
  site: (doc) => {
    const p = doc.querySelector(".hero > .downloads + p");
    p?.insertAdjacentHTML("beforebegin", `<p class="beta-say"><b>Bambu Cam is beta software.</b> ${SAY} <a href="${ISSUES}">Report a problem</a>.</p>`);
  },
  readme: (md) => md.replace("\n## What it does", `\n> [!NOTE]\n> **Bambu Cam is beta software.** ${SAY} Please [report a problem](${ISSUES}).\n\n## What it does`),
  css: {
    site: ".hero .beta-say { margin-bottom: -10px; }",
  },
};
export const appCss = ".panel-inside .beta-say { display: grid; gap: 1px; } .panel-inside .beta-say a.text { color: var(--ink); text-underline-offset: 3px; }";
