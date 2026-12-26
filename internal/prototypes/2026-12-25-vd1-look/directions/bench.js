// Round 2: the viewfinder, calmer. One workbench style, three ways to carry the facts.
// At rest all three show one small tag and a thin scale on the lower edge.
const scale = '<div class="scale"><b></b></div>';
// a small print head that rides on the tip at rest
const head = '<svg class="head" viewBox="0 0 22 24" aria-hidden="true"><path class="edge" d="M6 2h10a2 2 0 0 1 2 2v9h-3v2l-3 5h-2l-3-5v-2H4V4a2 2 0 0 1 2-2Z"/><path d="M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"/><circle class="fan" cx="11" cy="7" r="3.5"/><circle cx="11" cy="7" r="1.2"/></svg>';
const flag = (h) => `<div class="flag">${h.text("alert")}${h.dismiss}</div>`;
const rest = (h) => `<p class="tag rest"><i class="lamp"></i>${h.text("glance")}</p>`;
const heat = (h) => `<span class="heat">${h.icon("nozzle")}${h.text("nozzle")}${h.icon("bed")}${h.text("bed")}</span>`;
const dialog = (h) => `${h.title}${h.sub}<div class="split"><div class="form">${h.printer}${h.code}${h.hint}</div>${h.preview}</div>
  <div class="actions">${h.rescan}<i></i>${h.cancel}${h.connect}</div>`;

export const rails = {
  id: "rails", family: "bench", name: "Two rails", dialog,
  camera: (h) => `${rest(h)}<div class="open"><div class="rail top"><i class="lamp"></i>${h.text("state", "b")}${h.text("job")}<div class="tools">${h.buttons()}</div></div>
    <div class="rail foot">${h.text("percent", "b")}${h.text("timeleft")}<i class="gap"></i>${heat(h)}</div></div>${flag(h)}${scale}`,
};
export const strip = {
  id: "strip", family: "bench", name: "One strip", dialog,
  camera: (h) => `${rest(h)}<div class="open"><div class="rail foot"><i class="lamp"></i><div class="lines"><p>${h.text("state", "b")}${h.text("percent")}${h.text("timeleft")}</p><p>${h.text("job")}${heat(h)}</p></div>
    <div class="tools">${h.buttons()}</div></div></div>${flag(h)}${scale}`,
};
export const corners = {
  id: "corners", family: "bench", name: "Corners", dialog,
  camera: (h) => `${rest(h)}<div class="open"><p class="tag tl"><i class="lamp"></i>${h.text("state", "b")}${h.text("job")}</p><div class="tag tools">${h.buttons()}</div>
    <p class="tag bl">${h.text("percent", "b")}${h.text("timeleft")}</p><p class="tag br">${heat(h)}</p></div>${flag(h)}${scale}${head}`,
};
