// Each state of round 1, grouped by the surface that needs a verdict. `see` says what the state shows; each direction shows it in its own place.
const OWN = { source: "own", address: "http://localhost:11434", model: "qwen3.5:4b" }, FAR = { source: "own", address: "https://api.example.com/v1", model: "vision-small", key: "example" };
const every = { detector: 30, own: 120 }, draft = (d) => ({ view: "watcher", draft: { source: "detector", address: "", model: "", key: "", every, ...d } });
const watcher = (label, saved, w) => [label, { see: "watcher", saved, w }];
export const STATES = [
  ["Right-click and tray menus", [
    ["Right-click, nothing special", { see: "menu" }],
    ["A possible failure, and an update", { see: "menu", s: { status: "suspected" }, w: { update: "available" }, saved: { watching: true, installed: true, source: "detector" } }],
    ["No connection", { see: "menu", s: { status: "lost" } }],
    ["An update downloads", { see: "menu", w: { update: "loading" } }],
    ["Tray", { see: "tray" }],
    ["Tray, a possible failure, window hidden", { see: "tray", s: { status: "suspected" }, hidden: true, saved: { watching: true, installed: true, source: "detector" } }],
  ]],
  ["Window size and look", [["Size and Keep on top", { see: "size" }], ["A size that is not in the list", { see: "size", s: { width: 620, pin: false } }]]],
  ["Timelapse and steady bed", [
    ["Off", { see: "timelapse" }],
    ["On, A1 printers", { see: "steady", w: { machine: "A1" }, saved: { timelapse: "same" } }],
    ["Changed during a print", { see: "timelapse", saved: { timelapse: "longer", clip: "same" } }],
    ["No ffmpeg", { see: "timelapse", w: { ffmpeg: false } }],
  ]],
  ["Print alerts", [["On, print watcher not set up", { see: "alerts" }], ["Both on", { see: "alerts", saved: { watching: true, installed: true, source: "detector" } }], ["Watcher off, own model saved", { see: "alerts", saved: { ...OWN, alerts: false } }]]],
  ["Print watcher setup, download and test", [
    watcher("First visit", draft()), watcher("Downloading", { ...draft(), phase: "loading", percent: 34 }),
    watcher("The download failed", { ...draft(), error: { title: "The detector is not installed.", text: "The download stopped (Connection reset by peer). Try again." } }),
    watcher("Installed", { ...draft(), installed: true, watching: true, source: "detector" }), watcher("Not for this system", draft(), { download: "none" }),
    watcher("My own model", draft({ source: "own" })), watcher("Testing", { ...draft(OWN), phase: "testing" }),
    watcher("The test failed", { ...draft(OWN), error: { title: "The test failed.", text: "localhost says: model “qwen3.5:4b” not found. Check its name on the server." } }),
    watcher("Nothing entered", { ...draft({ source: "own" }), error: { title: "Enter the address and the name of the model.", text: "" } }),
    watcher("An address that is not safe", { ...draft({ ...FAR, address: "http://api.example.com" }), error: { title: "api.example.com is on the internet, so the address must start with https://.", text: "" } }),
  ]],
  ["Consent to send pictures to the internet", [watcher("The question", { ...draft(FAR), phase: "ask" }), watcher("A long address", { ...draft({ ...FAR, address: "https://inference-gateway-europe-west.models.example.com/v1" }), phase: "ask" })]],
  ["Start at login, and updates", [["As installed", { see: "program" }], ["Checked for updates", { see: "program", saved: { login: true, checked: "latest" } }], ["An update is available", { see: "program", w: { update: "available" }, saved: { login: true, checked: "new" } }]]],
];
