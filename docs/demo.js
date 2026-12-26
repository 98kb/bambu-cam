// The demo: the camera window of the app, which follows the page until the visitor moves it.
// Then the filament and the footer that it prints. Without this file, all text and links still work.
const $ = (selector, root = document) => root.querySelector(selector), $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const narrow = () => innerWidth < 960;
const clamp = (low, n, high) => Math.max(low, Math.min(high, n));

// ---------- the camera window ----------

const hold = $(".hold"), cam = $("#cam"), again = $(".again"), video = $("video", cam), still = $("img", cam);
const GROW = "M14 4.5h5.5V10M19.5 4.5l-6 6M10 19.5H4.5V14M4.5 19.5l6-6", SHRINK = "M13.5 5v5.5H19M13.5 10.5l6-6M10.5 19v-5.5H5M10.5 13.5l-6 6";
const SMALL = 240, START = 42;
const SHOWS = { details: { keep: true }, light: { keep: true, light: false, point: true }, alerts: { failing: true, percent: 58 } };

const state = { light: true, pin: true, keep: false, point: false, failing: false, dismissed: false, percent: START };
let part = "hero", moved = false, box = { x: 0, y: 0, width: 480 }, home = null;

const height = (width) => Math.round((width * 9) / 16);
const isLarge = () => (narrow() ? box.width > hold.clientWidth * 0.8 : box.width >= 700);
const write = (node, text) => { if (node.textContent !== text) node.textContent = text; };

function render() {
  const { percent, failing } = state, minutes = 100 - percent, left = `${minutes >= 60 ? `1 h${minutes > 60 ? ` ${minutes - 60} min` : ""}` : `${minutes} min`} left`;
  const words = { left, percent: `${percent}%`, job: failing ? "Phone stand" : "Benchy" }, large = isLarge();
  for (const node of $$("[data-text]", cam)) write(node, words[node.dataset.text]);
  cam.setAttribute("aria-label", `Demo of the camera window: Printing, ${left}`);
  cam.style.setProperty("--percent", percent);
  cam.classList.toggle("keep", state.keep);
  cam.classList.toggle("point", state.point);
  cam.classList.toggle("docked", narrow());
  cam.classList.toggle("loose", !narrow() && !large);
  $(".message", cam).hidden = !failing || state.dismissed;
  video.hidden = failing; still.hidden = !failing;
  for (const name of ["light", "pin"]) $(`[data-do=${name}]`, cam).setAttribute("aria-pressed", state[name]);
  const size = $("[data-do=size]", cam);
  size.setAttribute("aria-label", large ? "Make smaller" : "Make larger");
  size.title = `${size.getAttribute("aria-label")} (+ and −)`;
  $("path", size).setAttribute("d", large ? SHRINK : GROW);
  document.body.dataset.lamp = state.light ? "on" : "off";       // the chamber light is the light of the page too
  document.body.classList.toggle("is-under", !state.pin);       // without "Keep on top", the papers cover the window
  Object.assign(cam.style, { left: `${box.x}px`, top: `${box.y}px`, width: `${box.width}px`, height: `${height(box.width)}px` });
}

/** The place of the window on a phone: at the top, on all of its width or small in the corner. */
function docked(small) {
  const W = hold.clientWidth, width = small ? Math.min(SMALL, W * 0.7) : W;
  return { x: W - width, y: hold.clientHeight - height(width), width };
}
/** The place of the window beside the text of a part. */
function spot() {
  if (narrow()) return docked(part === "size");
  const W = hold.clientWidth, H = hold.clientHeight;
  if (part === "size" || part === "install") return { x: W - 344, y: H - 204, width: 320 };
  if (part === "hero") {
    const plan = $(".hero .paper").getBoundingClientRect(), width = Math.min(440, plan.width);
    return { x: Math.min(W - width - 24, plan.right - width + 76), y: Math.min(H - height(width) - 20, Math.max(80, plan.bottom - hold.getBoundingClientRect().top - 96)), width };
  }
  const side = Math.max(40, (innerWidth - 1240) / 2), free = W - side - (innerWidth < 1160 ? 400 : 520) - 96;
  const width = Math.min(580, free, ((H - 120) * 16) / 9);
  return { x: W - width - Math.max(Math.min(side, 60), (free + 40 - width) / 2), y: (H - height(width)) / 2, width };
}
function settle(glide) {
  const s = spot();
  box = { ...s, width: Math.round(s.width) }; home = null;
  cam.classList.toggle("glide", glide);
  render();
}
const inside = (width, x, y) => ({ width, x: clamp(0, x, hold.clientWidth - width), y: clamp(0, y, hold.clientHeight - height(width)) });

/** The corner nearest to the edge of the screen stays where it is. */
function resize(to, glide) {
  const width = Math.round(clamp(SMALL, to, hold.clientWidth - 32)), { x, y } = box;
  const right = x + box.width / 2 > hold.clientWidth / 2, low = y + height(box.width) / 2 > hold.clientHeight / 2;
  box = inside(width, right ? x + box.width - width : x, low ? y + height(box.width) - height(width) : y);
  cam.classList.toggle("glide", glide);
  render();
}
function toggleSize() {
  if (narrow()) {
    box = docked(isLarge());
    cam.classList.add("glide");
    return render();
  }
  moved = true;
  if (!isLarge()) {
    const from = box;
    resize(960, true);
    home = { from, at: box };
  } else if (home && home.at.x === box.x && home.at.y === box.y) {   // nobody moved the large window: back to where it was
    box = inside(home.from.width, home.from.x, home.from.y);
    cam.classList.add("glide");
    render();
  } else resize(480, true);
}

/** The page shows another part. */
function tell(next) {
  if (next === part) return;
  part = next;
  if (narrow()) moved = false;
  Object.assign(state, { light: true, keep: false, point: false, failing: false, dismissed: false }, video.readyState && !calm ? {} : { percent: START }, SHOWS[part]);
  if (moved) render(); else settle(true);
}

const ACTS = {
  light() { state.light = !state.light; state.point = false; render(); },
  pin() { state.pin = !state.pin; render(); },
  size: toggleSize,
  hide() { cam.hidden = true; again.hidden = false; again.focus({ preventScroll: true }); },
  dismiss() { state.dismissed = true; render(); cam.focus({ preventScroll: true }); },
};
cam.addEventListener("click", (e) => ACTS[e.target.closest("[data-do]")?.dataset.do]?.());
again.addEventListener("click", () => { cam.hidden = false; again.hidden = true; cam.focus({ preventScroll: true }); });
cam.addEventListener("dblclick", (e) => { if (!e.target.closest("button")) toggleSize(); });
cam.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey) return;
  const step = e.shiftKey ? 1 : 20, move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
  if (e.key === "Escape") ACTS.hide();
  else if (narrow()) return;                                      // the window has a fixed place there, so the arrows scroll the page
  else if (move) { box = inside(box.width, box.x + move[0], box.y + move[1]); cam.classList.remove("glide"); render(); }
  else if (/^[+=-]$/.test(e.key)) resize(e.key === "-" ? box.width / 1.1 : box.width * 1.1, false);
  else return;
  moved ||= e.key !== "Escape";
  e.preventDefault();
});
let from = null;
cam.addEventListener("pointerdown", (e) => {
  if (e.button || narrow() || e.target.closest("button")) return;
  if (e.pointerType === "touch" && isLarge()) return;               // a finger scrolls the page there, because little of it is free
  from = { x: e.clientX - box.x, y: e.clientY - box.y };
  cam.setPointerCapture(e.pointerId);
});
cam.addEventListener("pointermove", (e) => {
  if (!from) return;
  box = inside(box.width, e.clientX - from.x, e.clientY - from.y); moved = true;
  cam.classList.remove("glide"); render();
});
for (const type of ["pointerup", "pointercancel"]) cam.addEventListener(type, () => { from = null; });
new ResizeObserver(() => { if (moved && !narrow()) resize(box.width, false); else settle(false); }).observe(hold);
cam.hidden = false;

// the live picture is a recorded print. It loads after the page, and its position is the progress of the print
if (!calm) {
  video.addEventListener("loadedmetadata", () => { video.currentTime = (video.duration * START) / 100; video.playbackRate = 0.2; video.play().catch(() => {}); }, { once: true });
  video.addEventListener("timeupdate", () => {
    const percent = clamp(1, Math.round((video.currentTime / video.duration) * 100), 99);
    if (!state.failing && !video.seeking && percent !== state.percent) { state.percent = percent; render(); }
  });
  const load = () => { video.preload = "auto"; video.src = video.canPlayType("video/webm; codecs=vp9") ? "print.webm" : "print.mp4"; };
  if (document.readyState === "complete") load(); else addEventListener("load", load, { once: true });
}

// ---------- the page ----------

// the system of the visitor gets the main button
if (/Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent)) for (const link of $$("[data-system]")) link.classList.toggle("main", link.dataset.system === "linux");

const copy = $(".copy");
let copied;
copy.hidden = false;
copy.addEventListener("click", async () => {
  const code = $("#install-linux pre code");
  try { await navigator.clipboard.writeText(`${code.textContent}\n`); copy.textContent = "Copied"; } catch { getSelection().selectAllChildren(code); copy.textContent = "Press Ctrl+C"; }
  clearTimeout(copied);
  copied = setTimeout(() => { copy.textContent = "Copy"; }, 2000);
});

// the film plays while it is in view, and stays paused after the visitor pauses it
const film = $(".film");
let seen = false, plays = true;
film.defaultPlaybackRate = film.playbackRate = 2.5;
if (!calm) new IntersectionObserver(([{ isIntersecting }]) => {
  if (isIntersecting) { seen = true; if (plays) film.play().catch(() => {}); } else if (seen) { plays = !film.paused; film.pause(); }
}, { threshold: 0.4 }).observe(film);

const tour = new IntersectionObserver((list) => { for (const { isIntersecting, target } of list) if (isIntersecting) tell(target.dataset.demo); }, { rootMargin: "-55% 0px -45%" });
for (const section of $$("[data-demo]")) tour.observe(section);

// ---------- the filament: from the spool, under each paper, to the nozzle that prints the footer ----------

const mat = $(".mat"), strand = $(".strand"), paths = [...strand.children], run = paths.slice(0, 3), tail = paths.slice(3);
const footer = $("footer"), nozzle = $(".nozzle"), bead = $(".bead");
let length = 0, W = 0, H = 0, end = [0, 0];

function lay() {
  const o = mat.getBoundingClientRect(), wide = !narrow();
  const at = (node) => { const r = node.getBoundingClientRect(); return { left: r.left - o.left, right: r.right - o.left, top: r.top - o.top, bottom: r.bottom - o.top, middle: (r.top + r.bottom) / 2 - o.top }; };
  W = o.width; H = mat.offsetHeight;
  const spool = at($(".spool"));
  let x = wide ? spool.right - 40 : W - 30, y = wide ? spool.middle : at($(".hero")).bottom - 44, d = `M${x} ${y}`;
  $$(".part .paper, .step .paper").map(at).forEach((s, i) => {
    const out = i % 2 ? Math.max(6, s.left - (wide ? 34 : 9)) : Math.min(W - 8, s.right + (wide ? 60 : 9)), top = s.top - (wide ? 24 : 9), middle = (s.left + s.right) / 2;
    d += ` C${x} ${y + (top - y) * 0.6} ${out} ${top - (top - y) * 0.4} ${out} ${top + 20} S${out} ${s.middle} ${middle} ${s.middle}`;
    x = middle; y = s.middle;
  });
  strand.setAttribute("width", W); strand.setAttribute("height", H); end = [x, y];
  for (const p of run) p.setAttribute("d", d);
  length = run[1].getTotalLength();
  footer.classList.toggle("waits", footer.offsetHeight < innerHeight * 0.85);   // a footer that is almost as tall as the screen scrolls as usual
  feed();
}
const draw = (lines, total, part) => { for (const p of lines) { p.style.strokeDasharray = total; p.style.strokeDashoffset = total * (1 - part); } };
function feed() {
  const near = clamp(0, 3 - (2 * (H - scrollY)) / innerHeight, 1), front = calm ? H : scrollY + innerHeight * (0.72 + 0.28 * near), [x, y] = end;
  draw(run, length, Math.min(1, front / y));
  // the page rises from the footer, so the footer grows from the plate up, with the nozzle on its top edge
  const shown = clamp(0, (scrollY + innerHeight - mat.offsetTop - H) / footer.offsetHeight, 1), grown = calm ? 1 : shown;
  const tip = 60 + (W * (narrow() ? 0.78 : 0.56) - 60) * grown, top = H - nozzle.clientHeight - 6;
  if (shown > 0) tell("install");                                               // the End key jumps past the install part
  nozzle.style.translate = `${tip - nozzle.clientWidth / 2}px 0`; bead.style.width = `${tip + 5}px`;
  for (const p of tail) p.setAttribute("d", `M${x} ${y} C${x + (tip - x) * 0.5 + 180} ${y} ${tip} ${top - 170} ${tip} ${top + 6}`);
  draw(tail, tail[1].getTotalLength(), clamp(0, (front - y) / (H - y - 60), 1));
}
// the keyboard must not land on a part that the page still covers
footer.addEventListener("focusin", () => { if (footer.matches(".waits")) scrollTo({ top: document.documentElement.scrollHeight }); });
new ResizeObserver(lay).observe(mat);
addEventListener("resize", lay);
let queued = 0;
addEventListener("scroll", () => { queued ||= requestAnimationFrame(() => { queued = 0; feed(); }); }, { passive: true });
