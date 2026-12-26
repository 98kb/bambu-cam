// VD2 of the release channels plan, signed off on 2026-12-27: Under the choice (internal/prototypes/2026-12-26-vd2-updates-setting/signoff.md).
// Updates: Stable / Nightly is a choice row on the Bambu Cam page. On Linux, the command that adds or removes the nightly apt source shows under the choice,
// in place of its line, with an outlined Copy. Nothing opens. The exact apt line is for build planning; this one is a close stand-in.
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

/** The README: R13 says the README tells apt users the same two commands. */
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

/** The actions: vd2-copy-add and vd2-copy-remove. Clicks are caught before the settings see them. */
export function wire(main, desk) {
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
  }, true);
}

export const look = (base) => onProgram(base, (html, h, f) => {
  const cmd = f.need && `<p class="small">${f.need === "add" ? W.add : W.remove}</p>
    <div class="vd2-cmd"><input class="nums" readonly aria-label="${f.need === "add" ? W.addTitle : W.removeTitle}" value="${esc(f.need === "add" ? ADD : REMOVE)}"><button type="button" class="side" data-act="vd2-copy-${f.need}">${f.copied === f.need ? "Copied" : "Copy"}</button></div>`;
  return body(html, h.login() + h.updates() + h.choice("channel", "Updates", CHANNELS, cmd ? "" : said(f), f.channel).replace("</fieldset>", `${cmd || ""}</fieldset>`));
});
export const mount = (main, desk) => wire(main, desk);
