// What the three directions of VD6 share: the words, the links, and the demo. The demo is the camera window of the shared prototype, not a copy.
import look from "../2026-12-25-design-system-overhaul/look.js";
import { CameraDesktop, defaults } from "../2026-12-25-design-system-overhaul/camera.js";
import { toast } from "../2026-12-25-design-system-overhaul/around.js";
import { appIcon } from "../2026-12-25-design-system-overhaul/icons.js";

const PICTURES = "../2026-12-25-design-system-overhaul/pictures/", FILM = `${PICTURES}entry-level.webm`;
export const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const query = new URLSearchParams(location.search);

// ---------- links ----------

const REPO = "https://github.com/98kb/bambu-cam", LATEST = `${REPO}/releases/latest/download`;
export const LINKS = { exe: `${LATEST}/bambu-cam-setup.exe`, deb: `${LATEST}/bambu-cam_amd64.deb`, repo: REPO, issues: `${REPO}/issues`, licence: `${REPO}/blob/main/LICENSE`, releases: `${REPO}/releases`,
  pictures: "https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset", cc: "https://creativecommons.org/licenses/by/4.0/" };
const COMMANDS = `sudo wget -qO /etc/apt/keyrings/bambu-cam.gpg https://bambu-cam.98kb.dev/bambu-cam.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/bambu-cam.gpg] https://github.com/98kb/bambu-cam/releases/latest/download /" | sudo tee /etc/apt/sources.list.d/bambu-cam.list
sudo apt update && sudo apt install bambu-cam`;
/** The system of the visitor gets the main button. Everyone else gets Windows. */
export const system = query.get("system") || (/Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent) ? "linux" : "windows");

// ---------- words ----------

export const HEAD = "Your print, always in view.";
export const LEAD = "A small live camera window for Bambu Lab printers. It floats on top of your other work.";
export const NOTE = "Free and open source. Unofficial, and not affiliated with Bambu Lab.";
export const TOUR = {
  details: ["Point at it to see how the print is going", "At rest, it shows the time left. Point at it, and you also see the job, the percent, and the nozzle and bed temperatures."],
  light: ["Switch the chamber light from your desk", "One click on the bulb turns the light in the printer on or off. Try it on the demo."],
  size: ["Make it as big or as small as you like", "Drag it to any corner. A double-click makes it large, and a second one puts it back. In the app, the mouse wheel changes the size too."],
  timelapse: ["Get a timelapse of every print", "Turn it on once in the settings. Then each print becomes a video in your Videos folder. Just keep the app running and the chamber light on."],
  alerts: ["It tells you when a print needs you", "You get a notification when a print finishes, fails or pauses, or when the printer goes silent.", "The print watcher can also look for a failed print in the picture. It is experimental: it can miss a failure, and it can give a false alarm."],
  network: ["It stays on your own network", "You need no cloud account. The app connects straight to your printer and remembers its certificate, so your access code goes to that printer only.", "The only request it makes to the internet on its own asks GitHub for the latest release, once a day. Turn it off in the settings, under <b>Bambu Cam</b>."],
};
export const text = (key) => TOUR[key].slice(1).map((t) => `<p>${t}</p>`).join("");

// ---------- pieces ----------

const MARKS = {
  windows: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 3h8.5v8.5H3zM12.5 3H21v8.5h-8.5zM3 12.5h8.5V21H3zM12.5 12.5H21V21h-8.5z"/></svg>',
  linux: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" d="M2.5 4.5h19v15h-19ZM7 9l3 3-3 3M13 15h4"/></svg>',
  github: '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/></svg>',
};
export const SAYS = { windows: ["Download for Windows", "Windows 10 or 11, 64-bit, 71 MB"], linux: ["Install on Linux", "Debian or Ubuntu, 64-bit, with apt"] };
export const button = (key, main, tag = "a") => `<${tag} class="get ${main ? "main" : ""}" ${tag === "a" ? `href="${key === "windows" ? LINKS.exe : "#install-linux"}"` : ""}>${MARKS[key]}<span><b>${SAYS[key][0]}</b><small>${SAYS[key][1]}</small></span></${tag}>`;
export const downloads = () => `<div class="downloads">${button("windows", system === "windows")}${button("linux", system === "linux")}</div>`;
export const header = () => `<header class="top"><a class="brand" href="#top">${appIcon("layer", 48)}Bambu Cam</a><nav aria-label="Page"><a href="#install">Install</a><a class="star" href="${LINKS.repo}" aria-label="Star Bambu Cam on GitHub">${MARKS.github}Star</a></nav></header>`;
export const install = {
  windows: `<ol><li><a href="${LINKS.exe}">Download the installer</a> and run it. It needs no administrator rights.</li>
    <li>Windows shows <b>Windows protected your PC</b>, because the installer is not signed. Select <b>More info</b>, then <b>Run anyway</b>.</li><li>Start <b>Bambu Cam</b> from the Start menu.</li></ol>
    <p class="quiet">The Windows version is new. It is not yet tested with a real printer, or on Windows 10 and 11. Please <a href="${LINKS.issues}">report any problem</a>.</p>`,
  linux: `<ol><li>In a terminal, add the apt repository and install the package:
    <div class="shell"><pre tabindex="0" aria-label="Install commands"><code>${COMMANDS.replace(/&/g, "&amp;")}</code></pre><button type="button" class="copy">Copy</button></div></li>
    <li>Start <b>Bambu Cam</b> from the application menu.</li></ol>
    <p>You get updates with <code>sudo apt update &amp;&amp; sudo apt upgrade</code>.</p>
    <p>Or <a href="${LINKS.deb}">download the package</a> (35 MB) and run <code>sudo apt install <span class="file">./bambu-cam_amd64.deb</span></code> in the download folder. It adds the same repository.</p>
    <p class="quiet">X1 printers and the timelapse need <code>ffmpeg</code>. The Windows installer already includes it.</p>`,
  connect: `<p>Pick your printer from the list and enter its access code. The code is on the printer screen, under <b>Settings → Network (WLAN) → Access Code</b>. The printer and the computer must be on the same network.</p><p>On X1 printers, also turn on <b>LAN Mode Liveview</b>.</p>`,
  printers: "<p>X1, X1 Carbon, X1E, P1P, P1S, A1 and A1 mini.</p>",
};
export const STEPS = [["windows", "Windows"], ["linux", "Debian and Ubuntu"], ["connect", "Connect your printer"], ["printers", "Supported printers"]];
export const rows = () => `<section class="install" id="install" data-demo="install"><h2>Install it</h2>${STEPS.map(([k, t]) => `<div class="step" id="install-${k}"><h3>${t}</h3><div>${install[k]}</div></div>`).join("")}</section>`;
const legal = () => `<p>Bambu Cam is not affiliated with or endorsed by Bambu Lab.</p>
  <p class="links"><a href="${LINKS.repo}">Source code</a> <a href="${LINKS.licence}">MIT license</a> <a href="${LINKS.releases}">All releases</a></p>
  <p class="quiet">Camera pictures: <a href="${LINKS.pictures}">Bambu Timelapse Dataset</a> by Ali Abbas and contributors, <a href="${LINKS.cc}">CC BY 4.0</a>, cut, saved again, and with names blurred.</p>`;
export const footer = () => `<footer>${legal()}</footer>`;
/** The footer as a print: an orange block that stands on the plate. */
export const printed = () => `<footer class="print"><div class="block"><h2>Put your next print in view.</h2>${downloads()}</div><div class="plate">${legal()}</div></footer>`;
/** The timelapse, as a video player shows it. */
export const film = () => `<figure class="film"><video src="${FILM}" poster="${PICTURES}entry-level.jpg" muted loop playsinline controls aria-label="Timelapse of a small boat, from the first layer to the last"></video><figcaption>A whole print as one video</figcaption></figure>`;
/** A notification, as Windows draws it. It is a picture here, so it takes no focus. */
export const notice = () => `<div class="notice" role="img" aria-label="A notification: Failed at 58%, Phone stand, with the camera picture"><div inert></div></div>`;

// ---------- the demo ----------

const SHOWS = { hero: {}, details: { keep: true }, light: { keep: true, light: false }, size: {}, timelapse: {}, alerts: { status: "suspected", picture: "failed", percent: 58 }, network: {}, install: {} };

export class SiteCamera extends CameraDesktop {
  /** site.spot(show, W, H) gives { x, y, width, height? }. site.docked() is true when the window has a fixed place, as on a phone. */
  constructor(el, site, state) {
    super(el, { ...look, solo: true, site }, { ...defaults, picture: "moving", percent: 42, ...state });
    el.classList.add("demo"); this.show = "hero";
    this.el.querySelector(".again").textContent = "Show the camera window";
    this.cam.querySelectorAll("img, video").forEach((n) => n.setAttribute("draggable", "false"));
    // the page scrolls when the pointer is over the demo, so the wheel and a finger do not reach the window
    for (const type of ["wheel", "touchstart"]) el.addEventListener(type, (e) => e.stopPropagation(), { capture: true, passive: true });
    el.addEventListener("pointerdown", (e) => { if ((this.tall || e.pointerType === "touch") && !e.target.closest("button")) e.stopPropagation(); }, { capture: true });
    el.addEventListener("pointermove", (e) => { if (e.buttons && !this.tall && this.cam.contains(e.target)) this.held = true; }, { capture: true });
    el.addEventListener("keydown", (e) => { if (this.tall && /^Arrow/.test(e.key)) e.stopPropagation(); else if (/^Arrow|^[+=-]$/.test(e.key)) this.held = true; }, { capture: true });
    this.settle(false);
    this.resizing = () => { if (this.held && !site.docked?.()) { this.keepIn(); this.place(); } else this.settle(false); };
    new ResizeObserver(this.resizing).observe(el);
    if (!this.still) this.play();
  }
  get still() { return Boolean(this.look.site.still); }
  get large() { return this.look.site.docked?.() ? this.state.width > this.el.clientWidth * 0.8 : super.large; }
  size() { return this.tall ? { w: this.state.width, h: this.tall } : super.size(); }

  // --- the picture: a real print, slow for the live picture ---
  async play() {
    const v = this.video = this.cam.querySelector("video");
    v.poster = `${PICTURES}entry-level.jpg`;
    v.src = URL.createObjectURL(await (await fetch(FILM)).blob());   // a plain test server cannot seek in a file
    await new Promise((r) => { v.onloadeddata = r; });
    v.currentTime = (v.duration * this.state.percent) / 100;
    this.ready = true; this.render();
    if (!this.look.site.scrolls && !calm) setInterval(() => this.follow(), 400);
  }
  follow() {
    const n = Math.max(1, Math.min(99, Math.round((this.video.currentTime / this.video.duration) * 100)));
    if (this.state.picture === "moving" && this.state.status === "printing" && n !== this.state.percent) this.set({ percent: n });
  }
  /** The scroll position is the progress of the print. */
  print(percent) {
    const n = Math.round(Math.max(1, Math.min(99, percent)));
    this.scrolled = n;
    if (this.ready && Math.abs(this.video.currentTime - (n / 100) * this.video.duration) > 0.25) this.video.currentTime = (Math.min(n, 97.5) / 100) * this.video.duration;
    if (this.state.picture === "moving" && this.state.percent !== n) this.set({ percent: n });
  }
  render() {
    super.render();
    const v = this.cam.querySelector("video");
    v.playbackRate = 0.2;
    if (calm || this.look.site.scrolls || this.still) v.pause();
    if (this.cam.dataset.solid !== String(Boolean(this.tall))) this.cam.dataset.solid = Boolean(this.tall);
    this.cam.style.height = `${this.size().h}px`;
    // without "Keep on top", the text of the page covers the window, as other windows do in the app
    document.body.dataset.lamp = this.state.light ? "on" : "off";   // the chamber light is the light of the room too, where a direction wants it
    document.body.classList.toggle("is-under", !this.state.pin); document.body.classList.toggle("is-small", !this.tall);
  }

  // --- the place of the window follows the page, until the visitor moves it ---
  settle(glide) {
    const { clientWidth: W, clientHeight: H } = this.el, s = this.look.site.spot(this.show, W, H);
    this.tall = s.height || 0; this.pos = { x: s.x, y: s.y }; this.home = null;
    this.cam.classList.toggle("glide", glide && !calm);
    this.set({ width: Math.round(s.width) });
  }
  tell(show) {
    if (show === this.show) return;
    this.show = show;
    if (this.look.site.docked?.()) this.held = false;
    this.set({ status: "printing", picture: "moving", light: true, keep: false, ...(this.look.site.scrolls ? { percent: this.scrolled ?? 1 } : this.ready && !calm ? {} : { percent: 42 }), ...SHOWS[show], ...this.look.site.shows?.[show] });
    if (!this.held) this.settle(true);
    this.look.site.told?.(show, this);
  }
  toggleSize() {
    this.held = true; this.tall = 0;
    if (!this.look.site.docked?.()) { if (this.state.width > this.el.clientWidth - 40) { this.show = "size"; this.settle(true); return; } return super.toggleSize(); }
    if (!this.large) { this.held = false; if (this.show === "size") { this.pos = { x: 0, y: 0 }; this.set({ width: this.el.clientWidth }); } else this.settle(true); return; }
    const W = this.el.clientWidth, width = Math.min(240, W * 0.7);
    this.pos = { x: W - width, y: this.el.clientHeight - (width * 9) / 16 };
    this.cam.classList.toggle("glide", !calm);
    this.set({ width });
  }
  resize(to, glide) { this.tall = 0; super.resize(to, glide); }
  keepIn(w, h) { super.keepIn(w, h); }
  context() { this.note("In the app, a right-click opens the settings."); }
  note(text) { say(text); }
}

// ---------- the page ----------

let saying;
/** A short message of the prototype itself, not of the website. */
export function say(text) {
  const n = document.querySelector(".proto-say") || document.body.appendChild(Object.assign(document.createElement("p"), { className: "proto-say", role: "status" }));
  n.textContent = text; n.hidden = false; clearTimeout(saying); saying = setTimeout(() => { n.hidden = true; }, 3500);
}

export function wire(root, tell) {
  for (const n of root.querySelectorAll(".notice > div")) n.append(toast(look, "failed", { system: "windows", job: "Phone stand", theme: document.body.dataset.sheet }));
  root.addEventListener("click", async (e) => {
    const a = e.target.closest("a"), copy = e.target.closest(".copy");
    if (a && /^https/.test(a.href) && a.origin !== location.origin) { e.preventDefault(); say(`On the website, this opens ${a.href.replace("https://", "")}`); }
    if (copy) {
      try { await navigator.clipboard.writeText(`${COMMANDS}\n`); copy.textContent = "Copied"; } catch { getSelection().selectAllChildren(copy.parentElement.querySelector("code")); copy.textContent = "Press Ctrl+C"; } setTimeout(() => { copy.textContent = "Copy"; }, 2000); }
  });
  const films = new IntersectionObserver((list) => { for (const { isIntersecting, target } of list) { target.playbackRate = 2.5; if (calm) continue; if (isIntersecting) target.play().catch(() => {}); else target.pause(); } }, { threshold: 0.4 });
  root.querySelectorAll(".film video").forEach((v) => films.observe(v));
  if (!tell) return;
  const tour = new IntersectionObserver((list) => { for (const { isIntersecting, target } of list) if (isIntersecting) { root.querySelectorAll("[data-now]").forEach((n) => delete n.dataset.now); target.dataset.now = ""; tell(target.dataset.demo); } }, { rootMargin: "-55% 0px -45%" });
  root.querySelectorAll("[data-demo]").forEach((s) => tour.observe(s));
}
export const narrow = () => innerWidth < 960;
export const texture = "textures/layers.webp";
