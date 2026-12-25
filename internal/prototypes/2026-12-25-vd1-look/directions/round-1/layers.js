// The bars of the icon are the interface: four bars fill from the bottom, like the print.
const bar = (h, i, key) => `<li style="--f:var(--f${i});--n:${3 - i}"><span class="fill"></span>${h.text(key, "span", "word")}${h.text(key, "span", "word on")}</li>`;
export default {
  id: "layers", name: "Layers",
  camera: (h) => `<ul class="stack">${bar(h, 3, "state")}${bar(h, 2, "timeleft")}${bar(h, 1, "job")}<li style="--f:var(--f0);--n:3"><span class="fill"></span>
      ${["word", "word on"].map((c) => `<span class="${c} heat">${h.icon("nozzle")}${h.text("nozzle")}${h.icon("bed")}${h.text("bed")}</span>`).join("")}</li></ul>
    <div class="flag">${h.text("alert")}${h.dismiss}</div><div class="tools">${h.buttons()}</div>`,
  dialog: (h) => `<div class="head">${h.preview}<svg class="mark" viewBox="40 60 180 136" aria-hidden="true"><rect x="46" y="161" width="110" height="24" rx="12"/><rect x="46" y="131" width="110" height="24" rx="12"/><rect x="46" y="101" width="110" height="24" rx="12"/><rect x="46" y="71" width="110" height="24" rx="12"/><path d="M166 119Q166 112 172.1 108.5L203.9 90.46Q210 87 210 94L210 162Q210 169 203.9 165.5L172.1 147.5Q166 144 166 137Z"/></svg></div><div class="body">${h.title}${h.sub}<div class="bars">${h.printer}${h.code}${h.connect}</div>${h.hint}<div class="rest">${h.rescan}${h.cancel}</div></div>`,
};
