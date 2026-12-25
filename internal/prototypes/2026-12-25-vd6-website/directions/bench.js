// The workbench: a cutting mat with papers on it, and one strand of filament from the spool to the nozzle that prints the footer. It feeds as you scroll.
import { NOTE, header, downloads, STEPS, install, printed, film, notice, calm, narrow } from "../site.js";
import { HEAD, LEAD, WORDS, say, float } from "../float.js";

export const BOAT = `<svg class="plan" viewBox="0 0 460 330" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M70 176c8 52 34 78 72 84h150c50-6 84-44 98-104l-86 20Z"/><path d="M150 176v-84h110v84M140 92h130v-14H140ZM196 78V48h26v30M168 110h26v34h-26ZM214 110h30v66M82 200h290"/><circle cx="330" cy="200" r="7"/></g>
  <g fill="none" stroke="currentColor" stroke-width="1"><path d="M70 270v34M390 166v138M70 296h320M78 292l-8 4 8 4M382 292l8 4-8 4M224 48h-190M66 260h-32M42 48v212M38 56l4-8 4 8M38 252l4 8 4-8"/></g><g fill="currentColor" font-family="B612 Mono" font-size="14"><text x="206" y="290">60.0</text><text transform="rotate(-90 36 154)" x="20" y="154">48.0</text></g></svg>`;
const SIZES = `<svg class="sizes" viewBox="0 0 440 262" role="img" aria-label="Three sizes: small, 320 pixels. Medium, 480. Large, 960."><g fill="none" stroke="currentColor" stroke-width="1.5"><rect x="1" y="20" width="430" height="241"/><rect x="216" y="140" width="215" height="121"/><rect x="288" y="180" width="143" height="81" stroke-width="3"/></g><g fill="currentColor" font-family="B612 Mono" font-size="13"><text x="10" y="42">Large 960</text><text x="224" y="160">Medium 480</text><text x="298" y="202">Small 320</text></g></svg>`;
export const SPOOL = `<svg class="spool" viewBox="0 0 300 300" aria-hidden="true"><circle cx="150" cy="150" r="148" fill="#0a0c0d"/><circle cx="150" cy="150" r="146" fill="none" stroke="#3a4448" stroke-width="3"/><circle cx="150" cy="150" r="118" fill="#ff7a1f"/><g fill="none" stroke="#1f0e03" stroke-opacity=".28" stroke-width="1.6">${Array.from({ length: 10 }, (_, i) => `<circle cx="150" cy="150" r="${62 + i * 6}"/>`).join("")}</g><circle cx="150" cy="150" r="58" fill="#14181a"/><circle cx="150" cy="150" r="24" fill="#2b3438"/><g fill="#14181a">${[0, 60, 120, 180, 240, 300].map((a) => `<rect x="143" y="6" width="14" height="22" rx="2" transform="rotate(${a} 150 150)"/>`).join("")}</g></svg>`;
export const NOZZLE = `<svg class="hotend" viewBox="0 0 96 132" aria-hidden="true"><path fill="#59666b" d="M12 6h72v62H12z"/><path fill="#74838a" d="M12 6h72v5H12z"/><path fill="#3a4448" d="M20 20h56v5H20zM20 31h56v5H20zM20 42h56v5H20zM20 53h56v5H20z"/><path fill="#8b969b" d="M41 68h14v12H41z"/><path fill="#a7b1b5" d="M22 80h52v24H22z"/><path fill="#7f8a8f" d="M22 98h52v6H22z"/><path fill="#c79a4b" d="M34 104h28v8l-10 17h-8l-10-17z"/><path fill="#e3bd74" d="M34 104h9v8l3 17h-2l-10-17z"/><path fill="#14181a" d="M41 0h14v8H41z"/></svg>`;
const sheet = (key, kind, more = "", before = "") => `<section class="part ${kind}" data-demo="${key}"><div class="paper-sheet"><i class="tape"></i>${before}<h2>${WORDS[key][0]}</h2>${say(key)}${more}</div></section>`;

export default {
  key: "bench", name: "Workbench", sheet: "light", styles: ["float.css"], classes: "floats",
  idea: "The page is a cutting mat with your papers on it. One strand of filament comes off the spool and runs under them to a nozzle. At the end of the page, the nozzle prints the footer as you scroll.",
  page: () => `<div class="mat"><svg class="strand" aria-hidden="true"><path class="shade"/><path class="wire"/><path class="shine"/><path class="shade"/><path class="wire"/><path class="shine"/></svg>${header()}<main><div class="tour"><div class="hold"></div>
    <section class="hero" data-demo="hero"><h1>${HEAD}</h1><p class="lead">${LEAD}</p>${downloads()}<p>${NOTE}</p>${SPOOL}<div class="blue paper-sheet" aria-hidden="true"><i class="tape"></i>${BOAT}</div></section>
    ${sheet("details", "lined")}${sheet("light", "plain")}${sheet("size", "graph", SIZES)}${sheet("timelapse", "plain", "", film())}${sheet("alerts", "lined", notice())}${sheet("network", "plain")}</div>
    <section class="install" id="install" data-demo="install"><h2>Install it</h2>${STEPS.map(([k, t], i) => `<div class="step ${["plain", "graph", "lined", "plain"][i]}" id="install-${k}"><div class="paper-sheet"><i class="tape"></i><h3>${t}</h3>${install[k]}</div></div>`).join("")}</section></main><div class="press" aria-hidden="true"><i class="bead"></i>${NOZZLE}</div></div>${printed()}`,
  start(page) {
    const plan = page.querySelector(".blue"), mat = page.querySelector(".mat"), strand = page.querySelector(".strand"), paths = [...strand.children];
    const demo = float(page, { column: () => (innerWidth < 1160 ? 400 : 520), big: 580, hero(W, H) {
      const r = plan.getBoundingClientRect(), o = page.querySelector(".hold").getBoundingClientRect(), width = Math.min(440, r.width);
      return { x: Math.min(W - width - 24, r.right - width + 76), y: Math.min(H - (width * 9) / 16 - 20, Math.max(80, r.bottom - o.top - 96)), width };
    } });
    // the strand: from the spool, under each paper, to the nozzle
    const foot = page.querySelector("footer"), nozzle = page.querySelector(".hotend"), bead = page.querySelector(".bead"), run = paths.slice(0, 3), tail = paths.slice(3);
    let length = 0, W = 0, H = 0, from = [0, 0];
    const lay = () => {
      const o = mat.getBoundingClientRect(), at = (n) => { const r = n.getBoundingClientRect(); return { l: r.left - o.left, r: r.right - o.left, t: r.top - o.top, b: r.bottom - o.top, m: (r.top + r.bottom) / 2 - o.top }; };
      W = o.width; H = mat.offsetHeight;
      const spool = at(page.querySelector(".spool")), sheets = [...page.querySelectorAll(".part .paper-sheet, .step .paper-sheet")].map(at), wide = !narrow();
      let x = wide ? spool.r - 40 : W - 30, y = wide ? spool.m : at(page.querySelector(".hero")).b - 44, d = `M${x} ${y}`;
      sheets.forEach((s, i) => {
        const out = i % 2 ? Math.max(6, s.l - (wide ? 34 : 9)) : Math.min(W - 8, s.r + (wide ? 60 : 9)), t = s.t - (wide ? 24 : 9), into = s.m;
        d += ` C${x} ${y + (t - y) * 0.6} ${out} ${t - (t - y) * 0.4} ${out} ${t + 20} S${out} ${into} ${(s.l + s.r) / 2} ${into}`; x = (s.l + s.r) / 2; y = into;
      });
      strand.setAttribute("width", W); strand.setAttribute("height", H); from = [x, y];
      run.forEach((p) => p.setAttribute("d", d)); length = run[1].getTotalLength();
      foot.classList.toggle("waits", foot.offsetHeight < innerHeight * 0.85);   // a footer that is taller than the screen scrolls as usual
      feed();
    };
    const draw = (all, total, k) => all.forEach((p) => { p.style.strokeDasharray = total; p.style.strokeDashoffset = total * (1 - k); });
    const feed = () => {
      const near = Math.max(0, Math.min(1, 3 - (2 * (H - scrollY)) / innerHeight)), front = calm ? H : scrollY + innerHeight * (0.72 + 0.28 * near), [x, y] = from;
      draw(run, length, Math.min(1, front / y));
      // the page rises from the footer, so the footer grows from the plate up, with the nozzle on its top edge
      const grown = calm ? 1 : Math.max(0, Math.min(1, (scrollY + innerHeight - mat.offsetTop - H) / foot.offsetHeight)), nx = 60 + (W * (narrow() ? 0.78 : 0.56) - 60) * grown, top = H - nozzle.clientHeight - 6;
      if (grown > 0) demo.tell("install");   // the End key jumps past the install part
      nozzle.style.translate = `${nx - nozzle.clientWidth / 2}px 0`; bead.style.width = `${nx + 5}px`;
      tail.forEach((p) => p.setAttribute("d", `M${x} ${y} C${x + (nx - x) * 0.5 + 180} ${y} ${nx} ${top - 170} ${nx} ${top + 6}`));
      draw(tail, tail[1].getTotalLength(), Math.max(0, Math.min(1, (front - y) / (H - y - 60))));
    };
    foot.addEventListener("focusin", () => { if (foot.matches(".waits")) scrollTo({ top: document.documentElement.scrollHeight }); });   // the keyboard must not land on a part that the page still covers
    new ResizeObserver(lay).observe(mat); addEventListener("resize", lay); addEventListener("scroll", () => requestAnimationFrame(feed), { passive: true }); lay();
  },
};
