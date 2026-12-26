---
title: Agent Connection Build - Plan
type: feat
date: 2026-12-26
topic: agent-connection
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
origin: internal/plans/2026-12-26-1333-feat-agent-connection-plan.md
execution: code
---

# Agent Connection Build - Plan

## Goal Capsule

- **Objective:** A Bambu Cam user who works with an AI agent on the same computer, such as Claude Code, can let the agent read how the print is going, while every action that changes the printer stays with the user, and the user sees at a glance when an agent is connected.
- **Means:** an MCP server over stdio that the agent starts as `bambu-cam --mcp`, which relays tool calls to the running app over a user-only local socket (KTD1, KTD2).
- **Product authority:** the Product Contract below, copied from the requirements artifact `internal/plans/2026-12-26-1333-feat-agent-connection-plan.md` (owner-confirmed 2026-12-26), then VD1's sign-off and the DESIGN.md rules of commit bc06795. Where they differ, DESIGN.md is right for the look.
- **Product Contract preservation:** Product Contract unchanged, except the VD1 line, which now says that VD1 is signed off. The requirements artifact stays as it is; this file is the plan of record for the build.
- **Stop conditions:** stop when a requirement can be met only with a printer action, a network listener, or a new dependency; stop when the MCP stdio transport cannot run from the Windows build and no fix is in reach (then ship Linux and record Windows as a residual only if the owner agrees).
- **Execution profile:** one PR, from branch `t3/agent-native-mcp-feasibility` to `main`. `ce-work` implements, the lfg pipeline reviews and opens the PR, the owner merges.

---

## Product Contract

### Summary

Bambu Cam gets an optional, read-only connection for AI agents on the same computer, such as Claude Code. It is off by default. When the user turns it on, an agent can read print status, alerts and timelapses. It can see camera pictures only after a second opt-in.

### Problem Frame

The owner designs parts with an AI agent. The agent's work ends at the model file: the agent cannot see whether the part prints well, and the user is the only link between the agent and the printer.

An agent cannot start, pause or stop a print anyway. Since 2025, Authorization Control in the firmware of the X1, P1 and A1 printers rejects these commands from software that Bambu has not signed. The chamber light stays open. Developer Mode lifts this, but it needs LAN Only mode and has no support from Bambu. Bambu Studio has no API that another program can drive.

The owner also does not want an agent to change a print on its own. A wrong print or a wrong stop cannot be undone the way a software error can.

Bambu Cam already has the facts an agent needs: the live status, the alerts, the watcher, the timelapses and the camera picture. Today only a person can read them.

### Key Decisions

- **Read-only: the agent gets no printer action, and this includes the chamber light.** The user presses Print, and the user decides each pause or stop. (session-settled: user-directed — chosen over an approval prompt in Bambu Cam and over a split by risk: an instruction cannot stop an agent, so only a missing control can.) Governs R5.
- **On trouble, the agent only tells the user.** (session-settled: user-directed — chosen over "get Bambu Studio ready to pause" and over "pause on high-confidence trouble": the watcher misses failures and gives false alarms, and the user pauses.) Governs R5, R8.
- **A feature for all Bambu Cam users, off by default.** (session-settled: user-directed — chosen over a Linux-only experiment for the owner.) Governs R1, R2, R12.
- **Pictures need a second opt-in. Status, job names and alerts do not.** Principle 5 in `PRODUCT.md` names pictures, and an agent's model provider receives what the agent reads. Governs R3, R4.
- **Timelapse videos count as pictures.** (session-settled: user-directed — chosen over always giving the video path and over dropping timelapses: a path lets the agent open the video and see the print.) Governs R7.
- **The connection lives in Bambu Cam, and the design-to-print loop is a separate agent skill.** Only Bambu Cam has the live facts. The slicing needs no app code: an agent can run the Bambu Studio CLI by itself. (session-settled: user-approved — chosen over a handoff check built into Bambu Cam and over driving the Bambu Studio GUI: it keeps the app small and gives no screen control.)
- **Same computer only.** The connection is for agents that the user runs on their own computer. Governs R2.
- **A small sign shows while an agent is connected.** (session-settled: user-directed — chosen over no sign and over a sign only while pictures are on: the user must see at a glance that an agent reads, as Principle 1 asks.) Governs R12, R14.
- **The plan states the read-only limit and adds no new protection in Bambu Cam.** (session-settled: user-directed — chosen over storing the access code in the system keyring and over saying nothing: an agent with shell access can read the settings file, and only the agent's permissions can stop that.) Governs R15, R16.
- **The new surfaces go through the visual-decision procedure** in `internal/visual-decisions.md`, as VD1 below. Governs R1, R3, R4, R14.

### Visual Decisions

The directory is under `internal/prototypes/`. VD1 is signed off: direction a, "In the state tag" (`internal/prototypes/2026-12-26-vd1-agent-connection/signoff.md`). DESIGN.md has its rules.

| ID | Decision | Surfaces that each need a verdict | Directory |
|---|---|---|---|
| VD1 | Agent connection | The connection setting and the picture setting with their text (R1, R3, R4, R16); the sign that an agent is connected, its place and its states (R14) | `2026-12-26-vd1-agent-connection/` |

<!-- ce-section: work-relationships -->
### How This Work Fits Together

This plan covers the agent connection in Bambu Cam. The list below is the current understanding, not a committed roadmap.

- The agent connection (this plan).
  - The design-to-print agent skill: it slices with the Bambu Studio CLI and the user's profiles, opens the result in Bambu Studio, and stops so that the user can check and press Print. Then it confirms that the printer runs that job, and it watches and reports. It **depends on** this connection for the job name, the status and the alerts. It gets its own plan.
  - GUI automation of Bambu Studio, for settings the CLI cannot set. **Still to decide**, and only if the skill needs it.

### Actors

- A1. The user: turns the connection and the picture opt-in on and off, and does every printer action in Bambu Studio or on the printer.
- A2. The agent: a program that the user runs on the same computer, such as Claude Code. It reads through the connection.
- A3. Bambu Cam: holds the facts and gives only what R3 to R8 allow.

### Requirements

**Turning it on**

- R1. The connection is off by default and is turned on in Bambu Cam's settings. While it is on, Bambu Cam keeps the printer status connection open.
- R2. Only programs that the user runs on the same computer can use the connection. Nothing on the network can reach it. A web page in the user's browser cannot use it either.
- R3. Camera pictures are a second, separate setting. It is off by default and can be turned on only while the connection is on. Turning the connection off also turns pictures off.
- R4. The setting text says in plain words that what the agent reads can leave the computer through the agent's AI provider, and that pictures leave through the connection only when R3 is on.

**What the agent can read**

- R5. The connection lets the agent read and never change anything: not the printer, not the chamber light, and not Bambu Cam's settings.
- R15. The connection never gives the printer's access code, IP address or serial number.
- R6. The agent can read the print status: the printer model, its state, the job name, progress, time left, and nozzle and bed temperatures, as the camera window shows them.
- R7. The agent can read which prints have a timelapse that Bambu Cam saved, with the print and date. It gets the path to a video only while R3 is on, because a video is pictures.
- R8. The agent learns of each alert that Bambu Cam's alert rules find (finished, failed, paused, the printer went silent, a possible failure from the watcher) with its time and text, also when the user has turned off Bambu Cam's own alerts.
- R9. With R3 on, the agent can get the newest camera picture. An alert that has a picture includes it.
- R10. With R3 off, the agent gets no picture. It learns that pictures are off, so that it can tell the user how to turn them on.

**Behavior and help**

- R11. When the printer is not connected, the agent learns that, and it gets no old facts that look current.
- R12. Bambu Cam's own alerts do not change. The connection adds to what the user sees only the settings in R1, R3 and R4 with the R16 text, and the sign in R14.
- R13. The README and the website tell the user how to add Bambu Cam to an agent such as Claude Code, in plain words, on Linux and Windows.
- R16. The setup text says that read-only applies to the connection only. The agent's own permission settings decide what else it can reach, such as Bambu Cam's settings file, which holds the access code, the camera, and the saved timelapse videos. The text shows in the connection setting next to the R4 text, and in the README and website help (R13).
- R14. While an agent is connected, Bambu Cam shows a small sign that the user can see at a glance. It does not alert, move or ask for attention. VD1 settles where it is and how it looks.

### Acceptance Examples

- AE1. **Covers R3, R9, R10.** **Given** the connection is on and pictures are off, **when** the watcher sees possible spaghetti, **then** the agent learns of the alert without a picture and learns that pictures are off.
- AE2. **Covers R5.** **Given** the connection is on, **when** the agent asks to pause the print or to turn on the light, **then** no such action exists, and the printer does not change.
- AE3. **Covers R11.** **Given** the printer stopped reporting 10 minutes ago, **when** the agent reads the status, **then** it learns that the printer is not connected, not the last progress as if it were current.
- AE4. **Covers R1, R2.** **Given** a new install, **when** an agent, another computer on the network, or a web page in the user's browser tries to connect, **then** it cannot.
- AE5. **Covers R7.** **Given** pictures are off, **when** the agent asks for the timelapses, **then** it learns which prints have one and when, and gets no path to any video.
- AE6. **Covers R14.** **Given** the connection is on, **when** an agent connects, **then** the sign shows, and **when** the last agent disconnects, **then** the sign goes away.

### Success Criteria

- With the connection on, an agent can answer "how is my print?" with the job, state, progress and time left, without the user looking at the printer.
- The agent can read the job name that the printer reports for the running print, so that a later skill can match it to the file it prepared.

### Scope Boundaries

**Deferred for later**

- The design-to-print agent skill (its own plan).
- GUI automation of Bambu Studio.
- Access for an agent on another computer.

**Outside this product's identity**

- Any printer control: pause, resume, stop, start, temperatures, moves, the light. Authorization Control blocks most of it, and the owner keeps every printer action with the user.
- Developer Mode, the Bambu Connect URL scheme, and the Bambu Connect key that leaked in 2025.
- Slicing in Bambu Cam.

### Dependencies / Assumptions

- The job name that the printer reports in `subtask_name` matches the name of the file that Bambu Studio sends, so that the skill can confirm its job. A matching name alone does not identify the job: a reprint of the same file has the same name. So the skill gives each job a unique name. This is not proved. Planning proves on a real printer that the unique name reaches the printer unchanged and tells two consecutive jobs apart, before it depends on it.
- An agent with shell access can read the access code from Bambu Cam's settings file and talk to the printer without the connection. Without Developer Mode, the firmware lets it change only the light. With Developer Mode, it could start or stop a print. R16 tells the user.
- The agent must be running to tell the user of an alert. Bambu Cam's own alerts stay the safety net (R12).

### Outstanding Questions

**Deferred to Planning**

- How the agent learns of alerts: Bambu Cam pushes them, or the agent asks for those since a time.
- What the agent gets when Bambu Cam is not running.
- How the connection makes sure that only the user's own programs can use it (R2).
- How many recent alerts the agent can read back.

### Sources / Research

- `bambu_cam.py`: `REPORT_FIELDS` lists the report fields the app reads, `subtask_name` included. `print_facts` gives what the camera window says. `Alerts` holds the alert rules. `printer_reports` and `set_light` are the only MQTT path, and `ledctrl` is the only command it sends.
- `internal/ideation/2026-12-22-features-ideation.html`: printer control was rejected earlier because of Authorization Control.
- `PRODUCT.md`: Principle 5 (private by default) and the users, who are not network experts.
- Bambu Lab, third-party integration and Authorization Control: https://wiki.bambulab.com/en/software/third-party-integration
- Bambu Lab, Developer Mode: https://wiki.bambulab.com/en/knowledge-sharing/enable-developer-mode
- Bambu Studio CLI: https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage (for the skill: it slices, but it cannot send a print).
- Similar work: `DMontgomery40/bambu-printer-mcp` slices with the Bambu Studio CLI and controls printers in Developer Mode.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Transport: an MCP server over stdio, started by the agent as `bambu-cam --mcp`.** MCP is what Claude Code and other agents add with one command (`claude mcp add bambu-cam -- bambu-cam --mcp`). stdio has no port, so nothing on the network and no web page can reach it (R2). The `--mcp` process is a thin relay: it speaks MCP JSON-RPC on stdin and stdout, and it holds no printer connection and reads no config file. Rejected: a localhost HTTP server. It needs a port, origin and DNS-rebinding checks to keep web pages out, and a token for other users; stdio needs none of this.
- KTD2. **The relay talks to the running app over a second `QLocalServer`, `bambu-cam-agent`, next to the single-instance socket.** On Linux it is a Unix socket in the user's 0700 runtime directory, on Windows a named pipe with `UserAccessOption` (an ACL for the user only), as `main()` does for the single instance. So only the user's own programs can connect (R2). The app listens only while **Agent connection** is on (R1). Each open relay connection is one agent session; the app counts them for the sign (R14, AE6). The relay connects when it starts and keeps the connection open, and while it has none it tries again every 5 seconds, so the sign shows also when Bambu Cam starts after the agent.
- KTD3. **The app answers; the relay only forwards.** The relay sends one JSON line `{"tool": name, "args": {…}}` and gets back one line `{"content": [...]}` in MCP content form. The answers come from pure functions in `bambu_cam.py` (`agent_answer` and its helpers), which test without Qt windows. The tool list is fixed in the relay, so `tools/list` works while the app is not running.
- KTD4. **Four tools, all read-only, with no argument that names a file or a command:** `print_status` (R6, R11), `print_alerts` with an optional `after` number (R8, R9, R10), `timelapses` (R7), and `camera_picture` (R9, R10). No tool reaches `Status.set_light` or the outbox, and no answer has the IP address, access code or serial (R5, R15, AE2). The tools have `readOnlyHint: true`.
- KTD5. **Alerts: the agent asks; the app keeps the last 50.** Each alert gets a growing number, its wall-clock time and its text. `print_alerts(after=n)` gives the newer ones. Push was rejected: MCP clients such as Claude Code do not act on server notifications, so a push would reach no one. 50 covers more than a day of normal alerts, and a JPEG each (about 100 KB) keeps memory near 5 MB.
- KTD6. **The agent's alerts come from their own `Alerts` instance**, fed while the connection is on, so they also come while **Print alerts** is off (R8) and Bambu Cam's own alerts do not change (R12). The print watcher's alerts are recorded where `Watch` sends them; they exist only while the user has the watcher on.
- KTD7. **When Bambu Cam is not running, or the connection is off, each tool says so in one text:** "Bambu Cam is not running, or its agent connection is off. Ask the user to open Bambu Cam and turn on Settings → Agent → Agent connection." The agent can then tell the user (deferred question 2).
- KTD8. **Stale facts:** `print_status` gives facts only while `CamWidget.data` is true, which `Status` clears when the printer link fails (at most 60 s without a packet). Otherwise it says "The printer is not connected." and no old progress (R11, AE3).
- KTD9. **While the connection is on, the status connection stays open** (`CamWidget.keep(status=True)`, R1). The camera stays open while the window is hidden only when pictures are on and at least one agent is connected, so `camera_picture` can give a recent picture; otherwise the app does not open the camera for the agent.
- KTD10. **Settings are QSettings keys `agent` and `agent/pictures`, both false by default** (R1, R3). Turning `agent` off writes `agent/pictures` false (R3). `config.toml` does not change.
- KTD11. **The sign is painted in `CamWidget._paint_facts`** with `draw_tag`'s existing `("icon", name, on)` items: a new `prompt` icon (`M4.5 7 9.5 12l-5 5M12 17.5h7.5`, from the prototype's `agent.js`) and the existing `eye` icon. It goes at the end of both state tags (at rest and on hover); without a picture it gets its own tag at top left. Its tooltip comes from a `QEvent.ToolTip` over its place, and the window's accessible name adds "An agent is connected". The tray tooltip adds "· Agent connected" or "· 2 agents connected" (settled 8).
- KTD12. **A `CheckBox` that is not available paints a `soft` edge and `soft` text** (DESIGN.md, Settings). Today it changes only the text colour.
- KTD13. **No new dependency.** The relay uses `json`, `threading` and `QLocalSocket` from the PySide6 already bundled, and creates a `QCoreApplication`, not a `QApplication`, so it opens no window and no tray.

Settled decisions carried from the owner (session-settled):

- Read-only, no printer action, not even the chamber light. (session-settled: user-directed — chosen over an approval prompt in Bambu Cam and over a split by risk: an instruction cannot stop an agent; only a missing control can.)
- Off by default, for all users. (session-settled: user-directed — chosen over a Linux-only experiment for the owner: it is a product feature.)
- Same computer only. (session-settled: user-directed — chosen over access for an agent on another computer: deferred; the connection is for the user's own programs.)
- Camera pictures are a second, separate opt-in, and turning the connection off also turns pictures off. (session-settled: user-approved — chosen over one combined choice row, VD1 direction b: R3 asks for a second, separate setting.)
- Timelapse video paths count as pictures. (session-settled: user-directed — chosen over always giving the path and over dropping timelapses: a path lets the agent open the video.)
- The sign shows while a session keeps the connection open, and does not alert, move or ask for attention. (session-settled: user-directed — chosen over no sign and over a sign only while pictures are on: Principle 1, the user sees at a glance.)
- VD1 direction a, "In the state tag", with the Agent page between Alerts and Bambu Cam. (session-settled: user-approved — chosen over VD1 directions b, a toolbar button, and c, an agent frame with a new colour and a tray mark: the owner chose a.)
- While the window is hidden, the tray tooltip is enough. (session-settled: user-directed — chosen over a mark on the tray icon: the owner said "tooltip is enough".)
- The read-only limit is stated in text, with no new protection. (session-settled: user-directed — chosen over storing the access code in the system keyring: an agent with shell access can read the settings file anyway.)

No conflict with these decisions was found.

### High-Level Technical Design

```
agent (Claude Code) --stdio MCP--> bambu-cam --mcp (relay: initialize, tools/list, ping; forwards tools/call)
                                        |
                                        | QLocalSocket "bambu-cam-agent" (user-only; open = one session)
                                        v
Bambu Cam app: AgentServer (QLocalServer, listens only while Agent connection is on)
   -> agent_answer(tool, args, view)   view = facts of now: report if data, alerts log, pictures flag,
                                       newest JPEG, videos folder
   -> sessions changed -> CamWidget.set_agent(n, pictures), tray tooltip, Agent page text
```

Directional only. MCP over stdio is newline-delimited JSON-RPC 2.0; the relay answers `initialize` with protocol version `2025-06-18` (or the client's, when it is one of `2025-06-18`, `2025-03-26`, `2024-11-05`), `capabilities: {tools: {}}`, and short `instructions` that say the tools are read-only and to poll `print_alerts`.

### Assumptions

- The job name in `subtask_name` matches the file name that Bambu Studio sends. Not proved: this run has no printer. It does not block the read path; `print_status` gives the name the printer reports. Manual check before the design-to-print skill depends on it: print the same file twice with two unique names, and read `print_status` during each.
- A PyInstaller `console=False` build can serve stdio when its parent gives it pipes. The Windows CI proves it with the built `bambu-cam.exe --mcp` (U6). If it fails, the Windows help names the fallback and the PR records it.
- Windows named pipes with `UserAccessOption` admit only the user's own account, also over SMB; that is the same boundary as the single-instance pipe today.

### Implementation Constraints

- One file app: all app code stays in `bambu_cam.py`, as today.
- Words follow DESIGN.md (Words) and ASD-STE100-like plain English: "Agent connection", "Camera pictures", "Agent connected", "connected", never "reading".
- No change to the alert rules, the tray drawing, or `config.toml`.
- Do not modify `internal/plans/2026-12-26-1333-feat-agent-connection-plan.md`, `AGENTS.md` or `internal/prototyper-overlay.md` (another thread's work).

### Sources / Research

- `bambu_cam.py`: `main()` (single-instance `QLocalServer` with `UserAccessOption`, `runtime_dir()`), `Status` and `CamWidget.data` (stale facts), `Alerts` and `Watch` (the alert rules and their `send`), `App.follow()` (`keep`), `App.show_sign()` (tray tooltip), `draw_tag` and `ICONS` (the sign), `SettingsPage.PANES`, `AlertsPane` and `CheckBox` (the page), `videos_folder()` and `move_video()` (the timelapse names "job date.mp4").
- `internal/prototypes/2026-12-26-agent-connection-game/agent.js`: the words, the prompt icon path, and the page body.
- MCP specification, stdio transport and tools (modelcontextprotocol.io, revision 2025-06-18).

---

## Implementation Units

### U1. Agent answers (pure functions)

- **Goal:** the facts an agent can read, as MCP content, with no Qt window.
- **Requirements:** R5, R6, R7, R8, R9, R10, R11, R15; AE1, AE2, AE3, AE5.
- **Dependencies:** none.
- **Files:** `bambu_cam.py` (new section "agent connection"), `packaging/test_agent.py` (new).
- **Approach:** `AgentLog` keeps the last 50 alerts (number, time, title, text, JPEG or None). `agent_status(report, data)` gives model, state, job, percent, time left and temperatures from `print_facts` and `temps`, or "The printer is not connected." `agent_timelapses(folder, pictures)` lists `*.mp4` in the videos folder, newest first, with the print name and date parsed from "job date.mp4", and a path only while pictures are on. `agent_answer(tool, args, view)` dispatches the four tools and an unknown tool, and gives "Camera pictures is off…" texts when pictures are off (R10).
- **Test scenarios:** status while printing has job, state, percent, time left and temperatures and no ip, serial or access code (R15); status without data says not connected (AE3); alerts after n give only newer ones, at most 50 kept; with pictures off an alert has no image and the answer says pictures are off (AE1); with pictures on it has an image; timelapses with pictures off have no path (AE5), with pictures on have a path; camera picture off gives the off text, on gives an image; an unknown tool such as `set_light` gives an error text and nothing changes (AE2).
- **Verification:** `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_agent.py` passes.

### U2. Relay: `bambu-cam --mcp`

- **Goal:** an agent can add Bambu Cam as an MCP server.
- **Requirements:** R2, R5, R13; KTD1, KTD3, KTD7.
- **Dependencies:** U1 (tool names).
- **Files:** `bambu_cam.py` (`AGENT_TOOLS`, `mcp_reply`, `relay_mcp`, `main()` branch before `QApplication`), `packaging/test_agent.py`.
- **Approach:** `mcp_reply(message, call)` is pure: it answers `initialize`, `ping`, `tools/list`, `tools/call` (through `call`) and gives JSON-RPC error -32601 for other methods with an id, nothing for notifications. `relay_mcp()` reads stdin lines on a thread, keeps one `QLocalSocket` to `bambu-cam-agent`, tries again every 5 s while it has none, and writes replies to stdout. Logs go to stderr only.
- **Test scenarios:** initialize echoes a known protocol version and names the server; tools/list has the four tools, each read-only; a notification gets no reply; an unknown method gets -32601; a tools/call with no app gives the KTD7 text; a real `--mcp` subprocess against a running agent server answers `print_status` and its session counts as one connection, and ending the subprocess drops the count to zero (AE6).
- **Verification:** `packaging/test_agent.py` passes on Linux; U6 runs it against the Windows build.

### U3. App side: agent server, alerts and connections

- **Goal:** while the connection is on, the app serves the relay and keeps the facts current.
- **Requirements:** R1, R2, R3, R8, R11, R12, R14; KTD2, KTD5, KTD6, KTD8, KTD9, KTD10.
- **Dependencies:** U1.
- **Files:** `bambu_cam.py` (`AgentServer`, `App` wiring, `main()` socket name), `packaging/test_agent.py`.
- **Approach:** `AgentServer` owns a `QLocalServer` (`UserAccessOption`), reads one JSON line per request (at most 64 KB, else it drops the connection), answers through `App.agent_view()`, and signals the session count. `App.set_agent(on)` and `App.set_agent_pictures(on)` save the keys, start or stop the server, and call `follow()`. A second `Alerts` instance feeds `AgentLog`; the `Watch` send also records. `follow()` keeps the status connection while the connection is on, and the camera while pictures are on with a session. Sessions update the widget sign and the tray tooltip.
- **Test scenarios:** off by default and the server does not listen (AE4 for a new install); on: it listens; off: the sessions close and pictures turn off (R3); with Print alerts off, a finished print still enters the agent's log (R8) and no desktop notification is sent (R12); the tray tooltip says "Bambu Cam · Live · Agent connected", then "· 2 agents connected", then no agent words (AE6).
- **Verification:** `packaging/test_agent.py` passes; `packaging/test_alerts.py` and `packaging/test_settings.py` still pass.

### U4. The look: Agent page, sign and check box

- **Goal:** the user turns the connection on, reads what it allows, and sees when an agent is connected.
- **Requirements:** R1, R3, R4, R14, R16; KTD11, KTD12; DESIGN.md Agent sign, Settings, Tray icon, Words.
- **Dependencies:** U3.
- **Files:** `bambu_cam.py` (`ICONS["prompt"]`, `AgentPane`, `SettingsPage.PANES`, `CheckBox.paintEvent`, `CamWidget.set_agent`, `_paint_facts`, tooltip event, `sync` accessible name), `packaging/test_design.py` and `packaging/test_settings.py` (new checks).
- **Approach:** `AgentPane` has the check box "Agent connection" with "Agents on this computer, such as Claude Code, can read the print status, alerts and timelapses. They cannot change anything." and the state line ("Off." / "On. No agent is connected." / "On. An agent is connected." / "On. 2 agents are connected."), the check box "Camera pictures" with "Agents can also see the camera picture and the timelapse videos." or, while the connection is off, "Turn on the agent connection first." and not available; at the bottom the R4 and R16 text from the prototype ("What an agent reads goes to its AI provider, so it leaves this computer. Pictures go only with Camera pictures on. Read-only is only for this connection. The agent's own permissions decide what else it can open, such as the settings file with the access code."). The sign follows KTD11.
- **Test scenarios:** the pages are Window, Timelapse, Alerts, Agent, Bambu Cam in order; Camera pictures is not available while the connection is off, and turning the connection off unchecks it; the state line follows the session count; the sign items appear in the state tag only with a session, with the eye only while pictures are on; the window's accessible name has "An agent is connected"; the `prompt` icon is on the 24-unit grid with square ends (test_design).
- **Verification:** `packaging/test_design.py`, `packaging/test_settings.py` and `packaging/test_window.py` pass.

### U5. Help: README and website

- **Goal:** a user can add Bambu Cam to an agent on Linux and Windows, and knows the limits.
- **Requirements:** R13, R16, R4.
- **Dependencies:** U2 (the command).
- **Files:** `README.md` (a "What it does" line and an "Agent connection" section), `docs/index.html` (one short section or FAQ item, following its present structure).
- **Approach:** the steps: turn on Settings → Agent → Agent connection; run `claude mcp add bambu-cam -- bambu-cam --mcp` on Linux, or with the full path of `bambu-cam.exe` on Windows; ask "How is my print?". Then the R4 and R16 text, and what the four tools read.
- **Test scenarios:** none (docs); the evidence run (U7) renders the website if it changes.
- **Verification:** links and commands read correctly; `docs/` holds no internal document.

### U6. Windows CI: the relay from the build

- **Goal:** proof that the `console=False` build serves MCP on stdio.
- **Requirements:** R13 (Windows), the PyInstaller assumption.
- **Dependencies:** U2.
- **Files:** `.github/workflows/windows.yml` (one step), `packaging/test_agent.py` (an optional command argument, as `test_x1.py` takes the exe).
- **Approach:** `test_agent.py <command…>` runs the relay test against that command instead of `sys.executable bambu_cam.py --mcp`.
- **Test scenarios:** the built `bambu-cam.exe --mcp` answers initialize and tools/list, and gives the KTD7 text with no app running.
- **Verification:** the Windows workflow passes on the PR.

### U7. Visual evidence recipe

- **Goal:** base-beside-head stills of each visible change for the PR.
- **Requirements:** AGENTS.md visual evidence rule.
- **Dependencies:** U4.
- **Files:** `packaging/evidence/agent.py` (new).
- **Approach:** with the stage of `stage.py`: the Agent page off, on with no agent, on with an agent and pictures on; the camera window at rest and on hover with one agent, with pictures, and without a picture. On the base, the same camera states without a sign, and the Alerts page in place of the Agent page. The tray tooltip has no still (a tooltip of the real tray); its text is proved by test and says "check on the device".
- **Verification:** `python3 packaging/evidence/evidence.py capture packaging/evidence/agent.py --base origin/main --head HEAD --out /tmp/evidence` makes the stills, and `publish` gives the Markdown for the PR body.

---

## Verification Contract

- `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_agent.py`
- The same command for `packaging/test_design.py`, `packaging/test_settings.py`, `packaging/test_window.py`, `packaging/test_alerts.py` and `packaging/test_setup.py` (no regressions); run them under `QT_QPA_PLATFORM=offscreen` or Xvfb when no display.
- `python3 -m pyflakes bambu_cam.py packaging/test_agent.py` when pyflakes is available, else `python3 -m py_compile`.
- The evidence capture and publish of U7.
- The Windows workflow on the PR (U6).

## Definition of Done

- U1 to U7 are done and their verification passes, or a failure is recorded in the PR with its cause.
- With a new install, nothing listens; with the connection on, an `--mcp` relay answers the four tools and the sign shows; with it off, the sessions end and pictures are off.
- No tool, answer or code path sends a command to the printer for the agent.
- The README has the setup and the R4 and R16 text; the PR body has the stills and the evidence ledger.
- No dead-end or experimental code is left in the diff.
