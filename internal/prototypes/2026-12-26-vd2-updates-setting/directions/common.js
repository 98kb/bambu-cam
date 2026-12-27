// What the three directions share: the facts of the Updates setting, its words, the two Linux commands, and the edit of the Bambu Cam page.
// The exact apt line is for build planning (plan: Deferred to Planning). These commands are a close stand-in with the real shape.
export const NIGHTLY = "1.14.0+nightly.20261228";
export const ADD = 'sudo wget -qO /etc/apt/keyrings/bambu-cam-nightly.gpg https://bambu-cam.98kb.dev/bambu-cam-nightly.gpg && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/bambu-cam-nightly.gpg] https://github.com/98kb/bambu-cam/releases/download/nightly /" | sudo tee /etc/apt/sources.list.d/bambu-cam-nightly.list && sudo apt update && sudo apt upgrade';
export const REMOVE = "sudo rm /etc/apt/sources.list.d/bambu-cam-nightly.list /etc/apt/keyrings/bambu-cam-nightly.gpg && sudo apt update";
export const CHANNELS = [["stable", "Stable"], ["nightly", "Nightly"]];
export const esc = (t) => String(t).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt()};`);

/**
 * The state of the setting. w.system: "windows" | "linux"; w.source: the nightly apt source is in /etc/apt/sources.list.d (the app can read it, not change it);
 * w.version: the running version. p.channel: the setting. Stable is the default (R9).
 * need: "add" (Linux, Nightly, no source: R12), "remove" (Linux, Stable, source in use: R13), or "".
 */
export const facts = (h) => {
  const linux = h.w.system === "linux", channel = h.p.channel || "stable", source = Boolean(h.w.source), version = h.w.version || "1.14.0";
  const need = !linux ? "" : channel === "nightly" && !source ? "add" : channel === "stable" && source ? "remove" : "";
  return { linux, channel, source, version, need, onNightly: version.includes("+nightly"), copied: h.p.vd2copied };
};

/** The words. One soft line says what the choice does; the present state is in ink. */
export const W = {
  stable: "Tested releases only.",
  nightly: "A new build each night that the code changed. It is not tested.",
  keep: (v) => `You keep ${v} until a newer stable release is out.`,
  inUse: "The nightly apt source is in use.",
  add: "Run this once, so that apt gets nightly builds:",
  remove: "Run this once, so that apt stops nightly builds:",
  addTitle: "Add the nightly apt source",
  removeTitle: "Remove the nightly apt source",
};
/** The line under the choice, without a command: what it does, then the state. */
export const said = (f) => {
  const what = f.channel === "nightly" ? W.nightly : W.stable;
  const now = f.linux && f.source && f.channel === "nightly" ? W.inUse : f.channel === "stable" && f.onNightly && !f.need ? W.keep(f.version) : "";
  return `${what}${now ? ` <span class="is">${now}</span>` : ""}`;
};

/** Change the body of the Bambu Cam page; with `page`, change the whole page. Other pages stay as they are. */
export const onProgram = (look, edit) => ({ ...look, panel: (h, desk) => {
  const html = look.panel(h, desk);
  if (h.p.page !== "program" || h.p.view !== "main") return html;
  return edit(html, h, facts(h));
} });
export const body = (html, inner) => html.replace(/(<div class="body">)[\s\S]*?(<\/div><div class="actions">)/, `$1${inner}$2`);

/** The README: R13 says the README tells apt users the same two commands. The same in every direction. */
export const readme = (md) => md.replace(/(In both cases, you get updates with `sudo apt update && sudo apt upgrade`\.\n)/, `$1
#### Nightly builds

Nightly builds are made from \`main\` each night that it changed. They are not tested. To get them with apt, set **Updates** to **Nightly** in the settings, or run this once:

\`\`\`sh
${ADD.replace(" && echo", " \\\n  && echo").replace(" | sudo tee", " \\\n  | sudo tee").replace(" && sudo apt update", " \\\n  && sudo apt update")}
\`\`\`

To go back to stable releases, run this. You keep the nightly build until a newer stable release is out.

\`\`\`sh
${REMOVE}
\`\`\`
`);

/** The actions of a direction: vd2-copy-add, vd2-copy-remove, and others the direction handles. Clicks are caught before the settings see them. */
export function wire(main, desk, more = {}) {
  main.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act^=vd2-]"); if (!b) return;
    e.stopPropagation(); e.preventDefault();
    const what = b.dataset.act.slice(4), p = desk.app.p;
    if (what.startsWith("copy-")) {
      const kind = what.slice(5);
      navigator.clipboard?.writeText(kind === "add" ? ADD : REMOVE).catch(() => {});
      p.vd2copied = kind; desk.app.focus = `[data-act=${b.dataset.act}]`; desk.app.change();
      dispatchEvent(new CustomEvent("vd2-copied", { detail: kind }));
      return;
    }
    more[what]?.(desk, b);
  }, true);
}
