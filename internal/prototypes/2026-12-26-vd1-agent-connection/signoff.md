---
decision: VD1
plan: internal/plans/2026-12-26-1333-feat-agent-connection-plan.md
outcome: chosen
chosen: a
---

# Agent connection: sign-off

Signed off by the owner on 2026-12-26.

Chosen: direction a, **In the state tag**. The sign is a `>_` icon at the end of the top-left state tag, with an eye icon added while camera pictures are on. The settings are two check boxes on a new **Agent** page. The owner said: "Sign off the state tag direction, tooltip is enough". So while the camera window is hidden, the tray tooltip alone shows the sign.

Rejected: b (**A button in the toolbar**), because the owner chose a. b also joined the two settings in one choice row, against R3's "a second, separate setting". c (**Agent frame**, the wildcard), because the owner chose a. c needed a new colour, a frame and a mark on the tray icon. The owner gave no other reason.

Prototype game: `internal/prototypes/2026-12-26-agent-connection-game/`, now with direction a (`agent.js`, `agent.css`). `index.html` in this directory still shows all of round 1. Open it over HTTP, from `internal/prototypes/`.

## Accepted surfaces

| Surface | What the owner accepted |
|---|---|
| Connection setting and its text (R1, R4, R16) | Check box **Agent connection** on the **Agent** page, off by default. Its text says what agents can read, that they cannot change anything, and the present state: "Off.", "On. No agent is connected.", "On. An agent is connected." The R4 and R16 text is at the bottom of the page. |
| Picture setting (R3) | Check box **Camera pictures**. It is not available while the connection is off, and turning the connection off also turns it off. |
| Sign, its place and its states (R14) | No sign when the connection is off or no session is open. With a session: `>_` at the end of the state tag, at rest and on hover. With pictures: `>_` and an eye icon. When there is no picture: its own small tag at top left. In a hidden window: only the tray tooltip, "Bambu Cam · Live · Agent connected". It does not move. "Connected" means that a session keeps the connection open. |

## Tested

In headless Chrome, at 1440x900 with a mouse and at 390x844 with touch: rest, hover, pictures on, no connection, the 240 px window, the settings, the tooltip, and pictures going off with the connection. No overlap and no script errors.

Not tested: Qt, Windows, a real tray, and a screen reader. On a phone, the stand-in desktop is shown at 75% size.

## Proposed changes outside this directory

The owner answered "accept all" on 2026-12-26. All five are written into DESIGN.md.

- [accepted] DESIGN.md, Words: "Agent connection", "Camera pictures", and "Agent connected" or "2 agents connected". Use "connected", not "reading".
- [accepted] DESIGN.md, Layout: the settings pages are Window, Timelapse, Alerts, Agent, Bambu Cam.
- [accepted] DESIGN.md, Components: the agent sign. A 13 px `>_` prompt icon at the end of the state tag, and an eye icon while pictures are on. Its own tag when there is no picture. No motion and no colour.
- [accepted] DESIGN.md, Tray icon: the drawing does not change. Its tooltip adds "· Agent connected".
- [accepted] DESIGN.md, Settings: a check box that is not available has `soft` text and a `soft` edge.
