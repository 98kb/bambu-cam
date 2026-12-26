// What Bambu Cam says around the desktop, signed off in VD5. The look uses says.state; the VD5 page still shows the other two. The states follow Alerts, Watch, Saver, Updates and App.ask_print in bambu_cam.py.
import { NEW } from "./settings.js";

export const COMMAND = "sudo apt update && sudo apt upgrade";
export const STATES = { live: "Live", clip: "Timelapse is running", none: "No connection", hidden: "Hidden, camera not in use" };
export const tip = (state) => `Bambu Cam · ${STATES[state]}`;

/** Every notification. pic: the camera picture that goes with it, or nothing for the app icon. go: what a click does. */
const EVENTS = {
  finished: { group: "print", label: "A print finishes", pic: "entry", go: "show" },
  failed: { group: "print", label: "The printer reports a failure", pic: "failed", go: "show" },
  paused: { group: "print", label: "A print pauses", pic: "entry", go: "show" },
  lost: { group: "print", label: "The printer goes silent for 2 minutes", pic: "entry", go: "show" },
  back: { group: "print", label: "The printer is back", pic: "entry", go: "show" },
  suspected: { group: "watcher", label: "Possible spaghetti", pic: "failed", go: "show" },
  detached: { group: "watcher", label: "Possible detached part", pic: "failed", go: "show" },
  dark: { group: "watcher", label: "The picture is too dark", pic: "dark", go: "show" },
  nocamera: { group: "watcher", label: "No camera picture", go: "show" },
  nocontact: { group: "watcher", label: "No contact, and print alerts are off", go: "show" },
  nomodel: { group: "watcher", label: "The model does not answer", go: "show" },
  notsaved: { group: "timelapse", label: "Timelapse not saved" },
  unsteady: { group: "timelapse", label: "Timelapse not steady" },
  incomplete: { group: "timelapse", label: "Timelapse incomplete" },
  found: { group: "update", label: "A new version", go: "update" },
  loading: { group: "update", label: "The download starts" },
  waits: { group: "update", label: "A print started during the download", go: "update", only: "page" },
  broke: { group: "update", label: "The update fails", go: "release" },
};
export const GROUPS = { print: "Print", watcher: "Print watcher", timelapse: "Timelapse", update: "Update" };
export const events = EVENTS;

const WHY = { dark: "The picture is too dark. Turn on the chamber light.", nocamera: "There is no camera picture.", nocontact: "There is no connection to the printer.", nomodel: "The model does not answer: 192.168.1.20 did not answer in time." };
const CLIP = { notsaved: ["not saved", "No space left on device"], unsteady: ["not steady", "The bed was hard to see in most pictures."], incomplete: ["incomplete", "No space left on device"] };
const state = (id, n) => ({ finished: "Finished", failed: `Failed at ${n}%`, paused: `Paused at ${n}%`, lost: `No connection since ${n}%`, back: "Connected again", suspected: `Possible spaghetti at ${n}%`, detached: `Possible detached part at ${n}%` }[id]);
const update = (id) => ({ found: [`Bambu Cam ${NEW} is available`, "Click to see how to update. It is also in the settings."], loading: [`Downloading Bambu Cam ${NEW}`, "It installs when the download is done."], waits: [`Bambu Cam ${NEW} waits for your print`, "It installs when the print ends."], broke: ["Update failed", `Bambu Cam ${NEW} was not installed. Click to open the release page.`] }[id]);

/** The three ways to order the same facts. Each gives [title, text]. */
export const says = {
  // today's order: the print, then what happened
  name: (id, job, n) => EVENTS[id].group === "update" ? update(id) : CLIP[id] ? [`Timelapse ${CLIP[id][0]}`, `${job}: ${CLIP[id][1]}`]
    : WHY[id] ? [job, id === "dark" ? "Too dark to check the print. Turn on the chamber light." : `The print is not watched. ${WHY[id]}`] : [job, id === "back" ? `Connected again. Printing, ${n}%` : state(id, n)],
  // what happened, then the print
  state: (id, job, n) => EVENTS[id].group === "update" ? update(id) : CLIP[id] ? [`Timelapse ${CLIP[id][0]}`, `${job}: ${CLIP[id][1]}`]
    : WHY[id] ? ["The print is not watched", WHY[id]] : [state(id, n), id === "back" ? `${job}, printing, ${n}%` : job],
  // one sentence
  talk: (id, job, n) => EVENTS[id].group === "update" ? { found: [`Bambu Cam ${NEW} is ready for you`, "Click to see how to update. It is also in the settings."], loading: [`Bambu Cam ${NEW} is on its way`, "It installs when the download is done."], broke: [`Bambu Cam ${NEW} was not installed`, "Update failed. Click to open the release page."] }[id] || update(id)
    : CLIP[id] ? [`The timelapse of ${job} is ${CLIP[id][0]}`, CLIP[id][1]] : WHY[id] ? [`${job} is not watched now`, WHY[id]]
    : { finished: [`${job} is finished`, "Click to look at it."], failed: [`${job} failed at ${n}%`, "Click to look at it."], paused: [`${job} is paused at ${n}%`, "Click to look at it."], lost: [`No connection to the printer since ${n}%`, `It was printing ${job}.`], back: ["Connected to the printer again", `It is printing ${job}, ${n}%.`], suspected: [`${job}: possible spaghetti at ${n}%`, "Click to look at it."], detached: [`${job}: possible detached part at ${n}%`, "Click to look at it."] }[id],
};

/** The update questions. main: the recommended answer. esc: what Esc does (nothing at all when it is not there). */
export const question = (kind, clip) => {
  const now = clip ? "Updating now ends its timelapse early." : "Bambu Cam closes while it updates.";
  return {
    update: { title: `Update to ${NEW}?`, text: "Bambu Cam closes, installs the update and starts again.", buttons: [["later", "Later"], ["run", "Update", "main"]] },
    print: { title: `Update to ${NEW}?`, text: `A print is running. ${now}`, buttons: [["now", "Update now", "edge"], ["after", "After this print", "main"]] },
    started: { title: "A print started", text: `Bambu Cam ${NEW} is downloaded. ${now}`, buttons: [["now", "Update now", "edge"], ["after", "After this print", "main"]] },
    waiting: { title: `Bambu Cam ${NEW} installs after this print`, text: now, buttons: [["drop", "Cancel the update", "edge"], ["now", "Update now", "edge"]] },
    apt: { title: `Bambu Cam ${NEW} is available`, text: "Run this in a terminal. Then open Bambu Cam again.", command: true, buttons: [["later", "Close"]] },
    loading: { title: `Downloading ${NEW}`, text: "You can go on. When the download is done, Bambu Cam closes, installs the update and starts again.", load: true, buttons: [["later", "Done"]] },
    broke: { title: "Update failed", red: `Bambu Cam ${NEW} was not installed.`, text: "Nothing changed. You can try again, or download it yourself from the release page.", buttons: [["release", "Release page"], ["run", "Try again", "main"]] },
  }[kind];
};

export const INSTALLER = {
  ready: { head: "Ready to Install", sub: "Setup is now ready to begin installing Bambu Cam on your computer.", text: ["Bambu Cam installs for you only. It needs no administrator rights.", "It is unofficial: not made or endorsed by Bambu Lab."] },
  busy: { head: "Installing", sub: "Please wait while Setup installs Bambu Cam on your computer." },
  done: { head: "Bambu Cam is installed", text: ["When it starts, it looks for your printer on the network.", "Have the access code ready. The printer shows it under Settings → Network (WLAN) → Access Code."], run: "Start Bambu Cam" },
};
export const ENTRY = { name: "Bambu Cam", generic: "3D Printer Camera", comment: "Live camera window for Bambu Lab printers", keywords: "bambu; 3d; printer; print; camera; timelapse; stream;",
  package: ["Live camera window for Bambu Lab printers", "It stays on top of your work, makes a timelapse of each print, and tells you when a print needs you.", "For X1, P1 and A1 printers. Unofficial: not made or endorsed by Bambu Lab."] };

export const load = (n) => `<p class="run"><i class="lamp"></i>Downloading… <span class="nums">${n}%</span></p><div class="load" role="progressbar" aria-label="Download" aria-valuenow="${n}"><b style="width:${Math.max(4, n)}%"></b></div>`;
const buttons = (list) => list.map(([act, label, kind = "plain"]) => `<button type="button" class="${{ main: "go", edge: "edge", plain: "cancel" }[kind]}" data-act="u-${act}">${label}</button>`).join("");
const command = (copied) => `<div class="command"><input class="nums" readonly aria-label="Command" value="${COMMAND.replace("&&", "&amp;&amp;")}"><button type="button" class="go" data-act="u-copy">${copied ? "Copied" : "Copy"}</button></div>`;
/** The parts of an update question. Each direction puts them in its own place. */
export const asked = (kind, { clip, percent, copied }) => { const q = question(kind, clip); return { ...q, load: q.load && load(percent), command: q.command && command(copied), actions: buttons(q.buttons), red: q.red && `<p class="red" role="alert">${q.red}</p>` }; };
