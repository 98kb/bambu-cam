// The release channels game (plan internal/plans/2026-12-26-2039-feat-release-channels-plan.md).
// Three surfaces of the product: the app (the agent connection game, with its VD1), the website (docs/, live) and the README (README.md, live).
// A label is { app(look) => look, site(doc), readme(md) => md, css: { site, readme } }. VD1 of this plan swaps one in; `none` is the product today.
import { play, fit } from "./app/game.js";
import { agentLook } from "./app/agent.js";

const here = new URL(".", import.meta.url);
export const none = { app: (look) => look, site: () => {}, readme: (md) => md, css: {} };
export const SURFACES = [["app", "App"], ["site", "Website"], ["readme", "README"]];

/** The app on the Bambu Cam page of the settings. */
export function app(main, label, { page = "program", world = {} } = {}) {
  main.innerHTML = '<div class="app-stage"></div>';
  const el = main.firstChild; fit(el);
  const box = document.createElement("div"); el.append(box);
  const desk = play(box, label.app(agentLook), { state: { width: 480, theme: "light" }, world: { agents: 0, ...world } });
  if (page) { desk.act("options"); desk.app.set({ page }); }
  return desk;
}

const style = (doc, css) => { if (!css) return; const s = doc.createElement("style"); s.textContent = css; doc.head.append(s); };

/** The website, as GitHub Pages serves docs/, with the label put in after it loads. */
export function site(main, label) {
  main.innerHTML = `<iframe class="site-frame" title="The website" src="${new URL("website/index.html", here)}"></iframe>`;
  const f = main.firstChild;
  f.onload = () => { const doc = f.contentDocument; style(doc, label.css.site); label.site(doc); };
  return f;
}

/** GitHub alerts: a block quote that starts with [!NOTE] and the like. */
const ALERT = { note: ["Note", '<path d="M0 8a8 8 0 1 1 16 0A8 8 0 0 1 0 8Zm8-6.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM6.5 7.75A.75.75 0 0 1 7.25 7h1a.75.75 0 0 1 .75.75v2.75h.25a.75.75 0 0 1 0 1.5h-2a.75.75 0 0 1 0-1.5h.25v-2h-.25a.75.75 0 0 1-.75-.75ZM8 6a1 1 0 1 1 0-2 1 1 0 0 1 0 2Z"/>'],
  important: ["Important", '<path d="M0 1.75C0 .784.784 0 1.75 0h12.5C15.216 0 16 .784 16 1.75v9.5A1.75 1.75 0 0 1 14.25 13H8.06l-2.573 2.573A1.458 1.458 0 0 1 3 14.543V13H1.75A1.75 1.75 0 0 1 0 11.25Zm1.75-.25a.25.25 0 0 0-.25.25v9.5c0 .138.112.25.25.25h2a.75.75 0 0 1 .75.75v2.19l2.72-2.72a.749.749 0 0 1 .53-.22h6.5a.25.25 0 0 0 .25-.25v-9.5a.25.25 0 0 0-.25-.25Zm7 2.25v2.5a.75.75 0 0 1-1.5 0v-2.5a.75.75 0 0 1 1.5 0ZM9 9a1 1 0 1 1-2 0 1 1 0 0 1 2 0Z"/>'],
  warning: ["Warning", '<path d="M6.457 1.047c.659-1.234 2.427-1.234 3.086 0l6.082 11.378A1.75 1.75 0 0 1 14.082 15H1.918a1.75 1.75 0 0 1-1.543-2.575Zm1.763.707a.25.25 0 0 0-.44 0L1.698 13.132a.25.25 0 0 0 .22.368h12.164a.25.25 0 0 0 .22-.368Zm.53 3.996v2.5a.75.75 0 0 1-1.5 0v-2.5a.75.75 0 0 1 1.5 0ZM9 11a1 1 0 1 1-2 0 1 1 0 0 1 2 0Z"/>'] };
const alerts = (html) => html.replace(/<blockquote>\s*<p>\[!(NOTE|IMPORTANT|WARNING)\]\s*/g, (_, k) => { const [t, d] = ALERT[k.toLowerCase()]; return `<div class="markdown-alert markdown-alert-${k.toLowerCase()}"><p class="markdown-alert-title"><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">${d}</svg>${t}</p><p>`; })
  .replace(/(<div class="markdown-alert[\s\S]*?)<\/blockquote>/g, "$1</div>");

/** The README, as github.com shows it on the page of the repository. */
export async function readme(main, label, theme = "light") {
  if (!window.marked) await new Promise((ok) => { const s = document.createElement("script"); s.src = new URL("readme/marked.min.js", here); s.onload = ok; document.head.append(s); });
  const md = label.readme(await (await fetch(new URL("readme/README.md", here))).text());
  main.innerHTML = `<div class="gh" data-theme="${theme}"><style>${label.css.readme || ""}</style>
    <header class="gh-top"><svg viewBox="0 0 16 16" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/></svg><span>98kb / <b>bambu-cam</b></span><span class="gh-pub">Public</span></header>
    <div class="gh-file"><div class="gh-file-head"><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M0 1.75A.75.75 0 0 1 .75 1h4.253c1.227 0 2.317.59 3 1.501A3.743 3.743 0 0 1 11.006 1h4.245a.75.75 0 0 1 .75.75v10.5a.75.75 0 0 1-.75.75h-4.507a2.25 2.25 0 0 0-1.591.659l-.622.621a.75.75 0 0 1-1.06 0l-.622-.621A2.25 2.25 0 0 0 5.258 13H.75a.75.75 0 0 1-.75-.75Zm7.251 10.324.004-5.073-.002-2.253A2.25 2.25 0 0 0 5.003 2.5H1.5v9h3.757a3.75 3.75 0 0 1 1.994.574ZM8.755 4.75l-.004 7.322a3.752 3.752 0 0 1 1.992-.572H14.5v-9h-3.495a2.25 2.25 0 0 0-2.25 2.25Z"/></svg><b>README</b></div>
    <article class="markdown-body">${alerts(marked.parse(md, { mangle: false, headerIds: true, headerPrefix: "" }))}</article></div></div>`;
  for (const img of main.querySelectorAll("article img")) img.src = new URL(img.getAttribute("src"), new URL("readme/", here));
  for (const a of main.querySelectorAll("article a")) if (!a.getAttribute("href")?.startsWith("#")) a.target = "_blank";
}

/** One surface of the game, with one label. */
export const show = (main, label, what, opts = {}) => (what === "site" ? site(main, label) : what === "readme" ? readme(main, label, opts.theme) : app(main, label, opts));
