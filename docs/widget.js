// The demo widget: a simulated print on a canvas, under the same controls as the app.
const root = document.documentElement;
const widget = document.getElementById("widget");
const ctx = widget.querySelector("canvas").getContext("2d");
const button = (name) => widget.querySelector(`[data-do=${name}]`);
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- the print ----------

const W = 1280, H = 720;
const LAYERS = 150, SEGMENTS = 120;      // of the vase
const LAYER_H = 2.3, TILT = 0.3;         // px per layer; how far the camera looks down
const NOZZLE_Y = 268, CENTER_X = 610;    // the nozzle keeps its height and the bed moves down
const LAYER_MS = 1100, START = 0.42, PRINT_MINUTES = 143;
const CLIP_MS = 10000, CLIP_HOLD = 1.2;  // the timelapse shows the finished vase until 1.2 times its length

const vase = Object.assign(document.createElement("canvas"), { width: 520, height: 520 });
const vctx = vase.getContext("2d");
const VASE_X = 260, VASE_Y = 440;        // center of the first layer on the vase canvas

function outline(layer, angle) {
  const t = layer / LAYERS;
  const body = 104 + 62 * Math.sin(0.35 + t * 3.5) - 18 * t;
  const r = body * (1 + 0.085 * Math.cos(8 * angle + t * 5));
  return [Math.cos(angle) * r, Math.sin(angle) * r * TILT];
}

function extrude(layer, segment) {
  const a = (segment / SEGMENTS) * 2 * Math.PI, b = ((segment + 1.3) / SEGMENTS) * 2 * Math.PI;
  const [x0, y0] = outline(layer, a), [x1, y1] = outline(layer, b);
  // Light from the upper left. The far side shows its inner wall, which is darker.
  const nx = (y1 - y0) / TILT, ny = -(x1 - x0), n = Math.hypot(nx, ny) || 1;
  const facing = (-0.75 * nx - 0.5 * ny) / n;
  const light = y0 < 0 ? 21 + 7 * facing : 43 + 19 * facing;
  vctx.strokeStyle = `hsl(${22 + light * 0.12} 100% ${light + (layer % 2) * 2.5}%)`;
  vctx.beginPath();
  vctx.moveTo(VASE_X + x0, VASE_Y - layer * LAYER_H + y0);
  vctx.lineTo(VASE_X + x1, VASE_Y - layer * LAYER_H + y1);
  vctx.stroke();
}

let printed = 0;                         // segments on the vase canvas
function printTo(target) {
  if (target < printed) {
    vctx.clearRect(0, 0, vase.width, vase.height);
    printed = 0;
  }
  vctx.lineWidth = LAYER_H + 1.6;
  vctx.lineCap = "round";
  for (; printed < target; printed++) extrude(Math.floor(printed / SEGMENTS), printed % SEGMENTS);
}

// ---------- the printer ----------

function shape(fill, ...points) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  for (const [x, y] of points) ctx.lineTo(x, y);
  ctx.fill();
}

function ramp(x0, y0, x1, y1, ...colors) {
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  colors.forEach((c, i) => g.addColorStop(i / (colors.length - 1), c));
  return g;
}

function box(fill, x, y, w, h, r) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.fill();
}

function chamber() {
  shape(ramp(0, 0, 0, H, "#6d777b", "#353c3f", "#14181a"), [0, 0], [W, 0], [W, H], [0, H]);
  shape(ramp(0, 0, 210, 0, "#23292b", "#4b5457"), [0, 0], [210, 50], [210, 560], [0, H]);
  shape(ramp(W, 0, 1070, 0, "#191e20", "#3a4245"), [W, 0], [1070, 50], [1070, 560], [W, H]);
  shape("#a9b4b8", [18, 62], [186, 88], [186, 102], [18, 84]);        // light bar
  for (const x of [350, 870]) box(ramp(x, 0, x + 18, 0, "#8b969a", "#cfd8db", "#5a6467"), x, 0, 18, H, 0);
}

function bed(y) {
  const back = y - 104, front = y + 128;
  shape(ramp(0, front, 0, H, "#07090a", "#0b0e0f"), [92, front], [1128, front], [1128, H], [92, H]);
  shape(ramp(250, back, 900, front, "#8d8676", "#5d584d", "#35322c"), [232, back], [988, back], [1128, front], [92, front]);
  shape(ramp(92, 0, 1128, 0, "#4a4a46", "#2a2a28"), [92, front], [1128, front], [1122, front + 18], [98, front + 18]);
  const shade = ctx.createRadialGradient(0, 0, 60, 0, 0, 250);
  shade.addColorStop(0, "#000b");
  shade.addColorStop(1, "#0000");
  ctx.save();
  ctx.translate(CENTER_X + 34, y + 10);
  ctx.scale(1, TILT);
  ctx.fillStyle = shade;
  ctx.fillRect(-250, -250, 500, 500);
  ctx.restore();
}

function toolhead(x, y) {
  box(ramp(0, y - 118, 0, y - 94, "#dfe6e8", "#6b7578"), 0, y - 118, W, 9, 0);
  box("#3b4346", 0, y - 104, W, 7, 0);
  box(ramp(x - 78, 0, x + 78, 0, "#5b6467", "#30373a", "#1d2224"), x - 78, y - 190, 156, 150, 18);
  box(ramp(0, y - 172, 0, y - 80, "#171b1d", "#22282a"), x - 50, y - 166, 100, 84, 12);
  box("#ff7a1f", x - 50, y - 68, 100, 5, 2.5);
  shape("#8c8478", [x - 17, y - 40], [x + 17, y - 40], [x + 13, y - 20], [x - 13, y - 20]);
  shape(ramp(x - 9, 0, x + 9, 0, "#f3cf86", "#8f6420"), [x - 11, y - 20], [x + 11, y - 20], [x + 3, y - 1], [x - 3, y - 1]);
}

function glow(x, y, radius, color) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, radius);
  g.addColorStop(0, color);
  g.addColorStop(0.25, "#ff7a1f66");
  g.addColorStop(1, "#ff6a0000");
  ctx.fillStyle = g;
  ctx.fillRect(x - radius, y - radius, 2 * radius, 2 * radius);
}

let clip = null;                         // position in the timelapse, or null for the live picture
let lamp = 1;                            // brightness of the chamber light, 0 to 1
function draw(progress) {
  const total = LAYERS * SEGMENTS, done = Math.floor(progress * total);
  printTo(done);
  const layer = Math.floor(done / SEGMENTS);
  const bedY = NOZZLE_Y + layer * LAYER_H;
  const [dx, dy] = outline(layer, ((done % SEGMENTS) / SEGMENTS) * 2 * Math.PI);
  const x = CENTER_X + dx, y = NOZZLE_Y + dy;
  chamber();
  bed(bedY);
  ctx.drawImage(vase, CENTER_X - VASE_X, bedY - VASE_Y);
  toolhead(x, y);
  ctx.fillStyle = `rgb(6 5 6 / ${0.86 * (1 - lamp)})`;
  ctx.fillRect(0, 0, W, H);
  glow(x, y, 26 + 70 * (1 - lamp), `rgb(255 150 50 / ${0.85 - 0.25 * lamp})`);
  const edge = ctx.createRadialGradient(W / 2, H / 2, 380, W / 2, H / 2, 760);
  edge.addColorStop(0, "#0000");
  edge.addColorStop(1, "#000a");
  ctx.fillStyle = edge;
  ctx.fillRect(0, 0, W, H);

  const percent = Math.floor(progress * 100), left = Math.ceil((1 - progress) * PRINT_MINUTES);
  const job = widget.querySelector(".job");
  const text = `${percent}%  ·  ${left > 59 ? `${Math.floor(left / 60)}h ` : ""}${left % 60}m left`;
  if (job.lastChild.textContent !== text) job.lastChild.textContent = text;
  job.style.setProperty("--done", `${percent}%`);
}

// ---------- controls, as in the app ----------

function setLamp(on) {
  root.dataset.lamp = on ? "on" : "off";
  button("lamp").setAttribute("aria-pressed", on);
  document.querySelector("meta[name=theme-color]").content = on ? "#ff7a1f" : "#15100c";
  if (still) {
    lamp = on ? 1 : 0;
    draw(clip === null ? START : 1);
  }
}
const toggleSize = () => widget.classList.toggle("small");
const show = document.getElementById("show");
function setHidden(hidden) {
  widget.hidden = hidden;
  show.hidden = !hidden;
  (hidden ? show : button("hide")).focus({ preventScroll: true });
}

button("lamp").onclick = () => setLamp(root.dataset.lamp === "off");
button("size").onclick = toggleSize;
button("hide").onclick = () => setHidden(true);
show.onclick = () => setHidden(false);
button("pin").onclick = () => {
  const under = widget.parentElement.classList.toggle("under");
  button("pin").setAttribute("aria-pressed", !under);
};
widget.ondblclick = (e) => e.target.closest("button") || toggleSize();

let grip = null, at = { x: 0, y: 0 };
widget.onpointerdown = (e) => {          // a finger on the widget scrolls the page
  if (e.pointerType !== "mouse" || e.button || e.target.closest("button")) return;
  grip = { x: e.clientX - at.x, y: e.clientY - at.y };
  widget.setPointerCapture(e.pointerId);
};
widget.onpointermove = (e) => {
  if (!grip) return;
  at = { x: e.clientX - grip.x, y: e.clientY - grip.y };
  widget.style.setProperty("--x", `${at.x}px`);
  widget.style.setProperty("--y", `${at.y}px`);
};
widget.onpointerup = widget.onpointercancel = () => (grip = null);

function setTimelapse(on) {
  if (on === (clip !== null)) return;
  clip = on ? 0 : null;
  widget.querySelector(".live").textContent = on ? "TIMELAPSE" : "LIVE";
  if (still) draw(on ? 1 : START);
}

// Each part of the tour shows its feature on the widget.
const tour = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    const demo = target.dataset.demo;
    widget.classList.toggle("details", demo === "details" || demo === "dark");
    widget.classList.toggle("small", demo === "small");
    setLamp(demo !== "dark");
    setTimelapse(demo === "timelapse");
  }
}, { rootMargin: "-55% 0px -45%" });
document.querySelectorAll(".tour > section, .install").forEach((s) => tour.observe(s));

// ---------- install commands ----------

const copy = document.querySelector(".copy");
copy.onclick = async () => {
  await navigator.clipboard.writeText(document.querySelector("pre").textContent + "\n");
  copy.textContent = "Copied";
  setTimeout(() => (copy.textContent = "Copy"), 2000);
};

// ---------- run ----------

if (still) {
  draw(START);
} else {
  let progress = START, last = performance.now();
  requestAnimationFrame(function frame(now) {
    const dt = Math.min(now - last, 100);
    last = now;
    progress += dt / (LAYERS * LAYER_MS);
    if (progress >= 1) progress = 0;
    lamp += ((root.dataset.lamp === "on" ? 1 : 0) - lamp) * (1 - Math.exp(-dt / 140));
    if (clip !== null) clip = (clip + dt / CLIP_MS) % CLIP_HOLD;
    // One picture for each layer: the nozzle is always at the same place, so it does not flicker.
    if (!widget.hidden) draw(clip === null ? progress : Math.min(Math.floor(clip * LAYERS) / LAYERS, 1));
    requestAnimationFrame(frame);
  });
}
