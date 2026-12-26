// Direction B, Under the choice: everything about the setting sits under its choice row, and nothing opens.
// On Linux, the line under the choice becomes the command, in a field with an outlined Copy, as an action of one setting.
import { CHANNELS, W, esc, said, onProgram, body, wire, ADD, REMOVE } from "../common.js";

export const meta = { key: "b", name: "Under the choice",
  line: "A choice row, Stable or Nightly, under Check for updates. On Linux, the command shows under the choice, in place of its line, with an outlined Copy. Nothing opens, and the command goes away when apt has the right source." };

export const look = (base) => onProgram(base, (html, h, f) => {
  const cmd = f.need && `<p class="small">${f.need === "add" ? W.add : W.remove}</p>
    <div class="vd2-cmd"><input class="nums" readonly aria-label="${f.need === "add" ? W.addTitle : W.removeTitle}" value="${esc(f.need === "add" ? ADD : REMOVE)}"><button type="button" class="side" data-act="vd2-copy-${f.need}">${f.copied === f.need ? "Copied" : "Copy"}</button></div>`;
  return body(html, h.login() + h.updates() + h.choice("channel", "Updates", CHANNELS, cmd ? "" : said(f), f.channel).replace("</fieldset>", `${cmd || ""}</fieldset>`));
});
export const mount = (main, desk) => wire(main, desk);
export const css = `.panel-inside .vd2-cmd { display: flex; gap: 6px; margin-top: 5px; }
  .panel-inside .vd2-cmd input { flex: 1; min-width: 0; height: 28px; padding: 0 8px; border: 0; border-radius: 3px; background: var(--well); color: var(--ink); box-shadow: inset 0 0 0 1px var(--edge); font: 12px "B612 Mono", monospace; letter-spacing: -.03em; }
  .panel-inside .vd2-cmd input:focus-visible { outline: 0; box-shadow: inset 0 0 0 2px var(--focus); }
  .panel-inside .vd2-cmd .side { height: 28px; min-width: 64px; }`;
