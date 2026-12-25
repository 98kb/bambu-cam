// The look of Bambu Cam, signed off in VD1. DESIGN.md has the rules.
const head = '<svg class="head" viewBox="0 0 22 24" aria-hidden="true"><path class="edge" d="M6 2h10a2 2 0 0 1 2 2v9h-3v2l-3 5h-2l-3-5v-2H4V4a2 2 0 0 1 2-2Z"/><path d="M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"/><circle class="fan" cx="11" cy="7" r="3.5"/><circle cx="11" cy="7" r="1.2"/></svg>';
export default {
  id: "bambu",
  camera: (h) => `<p class="tag rest"><i class="lamp"></i>${h.text("glance")}</p>
    <div class="open"><p class="tag tl"><i class="lamp"></i>${h.text("state", "b")}${h.text("job")}</p><div class="tag tools">${h.buttons()}</div>
    <p class="tag bl">${h.text("percent", "b")}${h.text("timeleft")}</p>
    <p class="tag br">${h.icon("nozzle")}${h.text("nozzle")}${h.icon("bed")}${h.text("bed")}</p></div>
    <div class="flag">${h.text("alert")}${h.dismiss}</div><div class="scale"><b></b></div>${head}`,
  dialog: (h) => `${h.title}${h.sub}<div class="split"><div class="form">${h.printer}${h.code}${h.hint}</div>${h.preview}</div>
    <div class="actions">${h.rescan}<i></i>${h.cancel}${h.connect}</div>`,
};
