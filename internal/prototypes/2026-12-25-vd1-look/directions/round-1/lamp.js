// The chamber light is the material: orange glass with dark ink, or dark glass that glows.
export default {
  id: "lamp", name: "Lamp", wildcard: true,
  camera: (h) => `<div class="slab"><div class="glow"></div><p class="count">${h.text("big", "strong")}${h.text("unit")}</p>
      <div class="facts"><p>${h.text("state", "b")} ${h.text("percent")}</p>${h.text("job", "p")}<p class="heat">${h.icon("nozzle")}${h.text("nozzle")}${h.icon("bed")}${h.text("bed")}</p></div>
      <div class="tools">${h.buttons()}</div></div><div class="flag">${h.text("alert", "b")}${h.dismiss}</div>`,
  dialog: (h) => `${h.title}${h.sub}${h.printer}${h.code}${h.hint}${h.preview}<div class="actions">${h.connect}${h.cancel}${h.rescan}</div>`,
};
