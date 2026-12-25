// A camera screen: two thin rails of glass, exact figures, a tick scale for progress.
export default {
  id: "viewfinder", name: "Viewfinder",
  camera: (h) => `<div class="rail top"><span class="tally">${h.text("live")}</span>${h.text("model")}${h.text("state")}<i></i><div class="tools">${h.buttons()}</div></div>
    <div class="flag"><span>${h.text("alert")}</span>${h.dismiss}</div>
    <div class="rail foot"><div class="figures">${h.text("percent")}${h.text("timeleft")}${h.text("job")}<i></i><span class="heat">${h.icon("nozzle")}${h.text("nozzle")}</span><span class="heat">${h.icon("bed")}${h.text("bed")}</span></div>
    <div class="scale"><b></b></div></div>`,
  dialog: (h) => `<header>${h.title}</header><div class="split"><div class="form">${h.sub}${h.printer}${h.code}${h.hint}</div>${h.preview}</div>
    <footer>${h.rescan}<i></i>${h.cancel}${h.connect}</footer>`,
};
