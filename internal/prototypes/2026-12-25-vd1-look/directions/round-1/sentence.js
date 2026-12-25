// The window says one plain sentence. The same strip opens to show the rest.
export default {
  id: "sentence", name: "Plain sentence",
  camera: (h) => `<div class="strip"><div class="say"><p class="line">${h.text("sentence", "span", "rest")}${h.text("full", "span", "open")}</p>
      <p class="more"><span class="what">${h.text("detail")}</span><span class="heat">${h.icon("nozzle")}${h.text("nozzle")}${h.icon("bed")}${h.text("bed")}</span></p></div>
    ${h.dismiss}<div class="tools">${h.buttons()}</div></div>`,
  dialog: (h) => `${h.title}${h.sub}${h.printer}${h.code}${h.hint}${h.preview}
    <div class="actions">${h.rescan}<i></i>${h.cancel}${h.connect}</div>`,
};
