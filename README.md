<p align="center">
  <a href="https://bambu-cam.98kb.dev/"><img src="docs/og.jpg" width="100%" alt="Bambu Cam: a floating camera window that shows a 3D print in progress, with the headline Stop walking to the printer"></a>
</p>

<p align="center">
  <a href="https://github.com/98kb/bambu-cam/releases/latest/download/bambu-cam-setup.exe"><img src=".github/readme/windows.png" height="66" alt="Download for Windows"></a>
  &nbsp;
  <a href="#debian-and-ubuntu"><img src=".github/readme/linux.png" height="66" alt="Install on Linux"></a>
</p>

<p align="center">
  <img src=".github/readme/beta.svg" width="40" height="20" alt="Beta" align="top">&nbsp; A small live camera window for Bambu Lab printers. It stays on top of your other windows.<br>
  <a href="https://bambu-cam.98kb.dev/"><b>Try the demo</b></a> ·
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#build">Build</a>
</p>

<p align="center"><sub>Unofficial. Bambu Cam is not affiliated with or endorsed by Bambu Lab.</sub></p>

## What it does

- **Live camera.** The picture comes straight from the printer on your local network. You need no cloud account.
- **Print status.** Point at the window to see the state, job, progress, time left, and nozzle and bed temperatures.
- **Chamber light.** Switch the light on and off in the camera window.
- **Automatic timelapse.** Get one video of each print. You start and stop nothing.
- **Print alerts.** Get a desktop notification with a camera picture when a print finishes, fails, pauses or the printer goes silent.
- **Print watcher (experimental).** A model looks at the camera picture during a print and alerts you to possible spaghetti.
- **Agent connection (optional).** An AI agent on this computer, such as Claude Code, can read how the print is going. It cannot change anything.
- **Always in view.** Keep it on top of other windows, at any size.
- **Updates.** Learn when a new version is out. On Windows, the app can install it for you.

It supports the X1, X1 Carbon, X1E, P1P, P1S, A1 and A1 mini.

## Install

### Windows

1. [Download the installer](https://github.com/98kb/bambu-cam/releases/latest/download/bambu-cam-setup.exe) and run it. It installs for your user only and needs no administrator rights.
2. The installer is not signed, so Windows SmartScreen shows *Windows protected your PC*. Select **More info**, then **Run anyway**.
3. Start **Bambu Cam** from the Start menu.

> [!NOTE]
> The Windows version is new. An automated test on Windows Server 2025 showed the video of a simulated X1.
> A real printer, the tray icon, automatic start, and Windows 10 and 11 are not tested yet.
> Please [report any problem](https://github.com/98kb/bambu-cam/issues).

### Debian and Ubuntu

1. Add the apt repository and install the package:

   ```sh
   sudo wget -qO /etc/apt/keyrings/bambu-cam.gpg https://bambu-cam.98kb.dev/bambu-cam.gpg
   echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/bambu-cam.gpg] https://github.com/98kb/bambu-cam/releases/latest/download /" | sudo tee /etc/apt/sources.list.d/bambu-cam.list
   sudo apt update && sudo apt install bambu-cam
   ```

2. Start **Bambu Cam** from the application menu.

Or [download the package](https://github.com/98kb/bambu-cam/releases/latest/download/bambu-cam_amd64.deb)
and run `sudo apt install ./bambu-cam_amd64.deb` in the download folder. It adds the same repository.
In both cases, you get updates with `sudo apt update && sudo apt upgrade`.

#### Nightly builds

Nightly builds are made from `main` each night that it changed. They are not tested. To get them with apt, set **Updates** to **Nightly** in the settings, or run this once:

```sh
sudo wget -qO /etc/apt/keyrings/bambu-cam-nightly.gpg https://bambu-cam.98kb.dev/bambu-cam-nightly.gpg \
  && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/bambu-cam-nightly.gpg] https://github.com/98kb/bambu-cam/releases/download/nightly /" \
  | sudo tee /etc/apt/sources.list.d/bambu-cam-nightly.list \
  && sudo apt update && sudo apt upgrade
```

To go back to stable releases, run this. You keep the nightly build until a newer stable release is out.

```sh
sudo rm /etc/apt/sources.list.d/bambu-cam-nightly.list /etc/apt/keyrings/bambu-cam-nightly.gpg && sudo apt update
```

X1 printers and the [timelapse](#timelapse) need `ffmpeg`. The Windows installer already includes it.

### Connect your printer

Pick your printer from the list and enter its **access code**. The code is on the
printer screen, under *Settings → Network (WLAN) → Access Code*. The printer and
the computer must be on the same network. On X1 printers, also turn on *LAN Mode
Liveview*.

## Use

| Action | Result |
|---|---|
| Drag, or the arrow keys | Move the camera window |
| Mouse wheel, or + and − | Change the size |
| Double-click | Make it large, and back |
| Point at it, or press Tab | Show the print status and the buttons |
| Right-click | Open the settings |
| Tray icon | Show or hide the camera window, open the settings, quit |
| Esc | Hide to tray, or go back from the settings |

### Timelapse

Select a mode in the settings, under **Timelapse**:

| Mode | Video |
|---|---|
| Off | None (default) |
| Same length | About 30 seconds for each print, shorter for a print under 30 minutes |
| Longer for longer prints | 12 seconds for each hour of printing |

- **Keep the chamber light on.** The app does not switch it, and a dark chamber gives a dark video.
- The app must run during the print. You can hide the camera window: the top layer of the tray icon is orange until the video is saved.
- Pauses are not in the video.
- The videos are in the *Bambu Cam* folder in your *Videos* folder. The app never deletes them.
- The computer stays awake while the printer prints. On desktops without a way to ask for this, such as COSMIC, turn off automatic suspend.

On the A1 and A1 mini the bed moves front to back, so the object shakes in a video. Under **Timelapse** > **Steady bed**, choose how the app steadies it:

| Steady bed | Video |
|---|---|
| Off | Each frame as captured |
| Pick frames | Frames where the bed is at about the same place, not changed (default) |
| Move frames | Frames picked the same way, then moved so that the bed lines up. The video loses a small strip at the edges |

- The app only watches the camera. It sends no command to the printer and adds no print time.
- A frame that cannot be steadied is left out, so a steady video can be a little shorter.
- When too few frames can be steadied, the app saves the normal video and a notification says why.
- A change applies from the next print.

### Print alerts

The app sends a desktop notification when a print finishes, fails or pauses, and when it gets nothing from the printer for 2 minutes during a print. When the printer talks again, a second notification gives its state.

- Turn alerts on and off in the settings, under **Alerts**. They are on by default.
- Alerts also come while the camera window is hidden to the tray. Without a tray, hiding the window quits the app, so alerts come only while it is open.
- Each alert names the print, and most alerts give the percent. The alert shows the newest camera picture where your desktop can show one. Click the alert to show the camera window.
- A sleeping computer sends no alert. The app does not keep the computer awake for alerts.
- A print that ended before the app started gives no alert.

### Print watcher

> [!WARNING]
> The print watcher is experimental. It can miss a failure, and it can give false alarms. It does not pause or stop the print.

A model checks the camera picture while the printer prints. When two checks in a row show a failure, you get a notification, and the camera window shows a message. It is off until you set it up in the settings, under **Alerts**. Choose one of these:

| Choice | What it finds | Where the pictures go |
|---|---|---|
| Obico detector | Spaghetti | They stay on this computer. The detector of [Obico](https://github.com/TheSpaghettiDetective/obico-server) is a download of about 250 MB and needs about 450 MB of memory during a print |
| My own model | Spaghetti and detached parts | To the server that you enter, for example [Ollama](https://ollama.com) on this computer, or a cloud service with the OpenAI chat API. The app asks you before it sends pictures to a server on the internet |

- **Not a failure**, in the message, in the tray menu and in the settings, stops the checks for the rest of this print. Without it, the alert repeats every few minutes while the failure is visible.
- Turn the watcher on and off in the settings, under **Alerts**. It works with **Print alerts** on or off.
- You get one message when the checks stop working, for example when the picture is too dark or the model does not answer.
- The watcher stops while the computer sleeps. Without a tray, it works only while the camera window is open.
- The detector needs the Windows or Debian package. A copy run from source needs Python 3.12.
- To delete the detector, select **Remove** in the settings. The Windows uninstaller also deletes it.

### Agent connection

An AI agent that you run on this computer, such as Claude Code, can read the print status, the alerts and the list of timelapses. It cannot start, pause or stop a print, switch the light or change a setting. Only you do these.

1. In the settings, under **Agent**, turn on **Agent connection**. It is off by default.
2. Add Bambu Cam to the agent. For Claude Code, run this command in a terminal:

   ```sh
   claude mcp add bambu-cam -- bambu-cam --mcp
   ```

   On Windows, use the full path of the app: `claude mcp add bambu-cam -- "%LOCALAPPDATA%\Programs\Bambu Cam\bambu-cam.exe" --mcp`. Other agents that use MCP servers start the same command, `bambu-cam --mcp`.
3. Ask the agent, for example: *How is my print?*

| The agent reads | Notes |
|---|---|
| Print status | Printer model, state, job, progress, time left, nozzle and bed temperatures. When the printer is not connected, the agent learns that, and gets no old facts |
| Print alerts | Finished, failed, paused, no connection, and possible failures of the print watcher, with the time. Also when **Print alerts** is off. Bambu Cam keeps the last 50 |
| Timelapses | The print and the date of each saved video |
| Camera pictures | Only when you also turn on **Camera pictures**: the newest picture, the picture of an alert, and the path of each timelapse video |

- While an agent is connected, a `>_` sign shows in the state tag of the camera window, with an eye while **Camera pictures** is on. While the window is hidden, the tooltip of the tray icon says *Agent connected*.
- What an agent reads goes to its AI provider, so it leaves this computer. Pictures go only with **Camera pictures** on.
- Read-only is only for this connection. The agent's own permissions decide what else it can open, such as the settings file with the access code, the camera, and the timelapse videos. Set them in the agent.
- Only programs on this computer, run by you, can use the connection. Nothing on the network and no web page can reach it.
- Turning off **Agent connection** also turns off **Camera pictures**, ends each agent session and forgets the alerts kept for agents.

#### Get a model file ready to print

Bambu Cam comes with a skill for agents that read skill files, Claude Code first. Give the agent a model file. It suggests a set of your Bambu Studio profiles that suits the printer, and slices only after you choose. Then it opens the sliced file in Bambu Studio and watches the print through the agent connection. You press Print, and you decide each pause or stop. The agent tells you only of the alerts of this print and of its end, and only while its session is open.

1. Connect the agent as above.
2. Add the skill to the agent. For Claude Code on Linux, run this command in a terminal:

   ```sh
   mkdir -p ~/.claude/skills && ln -s /opt/bambu-cam/skills/design-to-print ~/.claude/skills/
   ```

   On Windows, run this command in Command Prompt:

   ```bat
   mkdir "%USERPROFILE%\.claude\skills" 2>nul & mklink /J "%USERPROFILE%\.claude\skills\design-to-print" "%LOCALAPPDATA%\Programs\Bambu Cam\skills\design-to-print"
   ```

   The link keeps the skill current with each update of Bambu Cam. On Windows, the skill also needs Python 3 from [python.org](https://www.python.org/downloads/).
3. Ask the agent, for example: *Get bracket.stl ready to print.*

- Do painting, per-object settings and the AMS slots in Bambu Studio, before you press Print. The skill does not set them.
- Agents that do not read skill files still read the print status, the alerts, the timelapses and the camera pictures through the agent connection, without the skill.

### Updates

The app asks GitHub for the latest release when it starts and then once a day. It is the only request the app makes to the internet on its own, and it sends no printer data and no data about you. To stop it, turn off **Check for updates automatically** in the settings, under **Bambu Cam**. **Check now** checks at once. A copy run from source does not check.

- When a newer version exists, one notification tells you, and **Update to X…** stays at the top of the tray menu.
- On Windows, **Update to X…** opens the update page. Select **Update** there. The app then downloads the installer, checks it against the SHA-256 in the release notes, installs it and starts the new version. During a print, the page also offers **After this print**, because an update ends the timelapse early.
- On Linux, **Update to X…** shows the command that installs the update: `sudo apt update && sudo apt upgrade`.
- **Updates** chooses **Stable**, the tested releases, or **Nightly**, a build of `main` each night that it changed. Stable is the default. On Linux, Nightly shows the command that adds the nightly apt source, and Stable shows the command that removes it. When you go back to Stable, you keep the nightly build until a newer stable release is out.

## Configuration

The app writes `~/.config/bambu-cam/config.toml`
(on Windows, `%APPDATA%\bambu-cam\config.toml`):

```toml
ip = "192.168.1.50"
access_code = "12345678"
model = "auto"   # auto | x1 | p1  (p1 also covers the A1 series)
cert_sha256 = "…"  # the printer's TLS certificate, pinned at the first connection
```

To change it later, use *Printer settings…* in the settings or in the tray menu.

The print watcher keeps its settings in `watcher.toml` in the same folder, with the key of your own model.

The app sends the access code only to the printer with the pinned certificate.
If the printer gets a new certificate (for example, after a reset), the camera
window shows *The printer's certificate has changed*. Then use *Printer settings…*
to connect again.

| Printer | Camera connection |
|---|---|
| X1, X1 Carbon, X1E | RTSPS on port 322 (needs `ffmpeg`) |
| P1P, P1S, A1, A1 mini | JPEG stream on port 6000 |

On Wayland the camera window runs through XWayland, so it can stay on top and position
itself. Set `QT_QPA_PLATFORM=wayland` to opt out.

## Build

**Run from source.** `uv` reads the dependencies from the script header. Without
`uv`, install `PySide6-Essentials` (6.7 or later) and run `python3 bambu_cam.py`.

```sh
uv run bambu_cam.py
```

**Debian package.** This needs uv and `dpkg-deb`. The result is in `dist/`.

```sh
VERSION=x.y.z ./build-deb.sh
```

**Windows installer.** The GitHub Actions workflow *Windows build* builds it. To
build on Windows, run this in Git Bash (needs uv and Inno Setup 6):

```sh
VERSION=x.y.z ./build-windows.sh
```

The installer bundles Python, Qt and `ffmpeg` (FFmpeg 8.1, LGPL build from
[BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds)). Their licenses
are in the `licenses` folder of the installation.

## License

[MIT](LICENSE). The B612 fonts in `fonts` and `docs/fonts` use the SIL Open Font License.

Camera pictures: [Bambu Timelapse Dataset](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset) by Ali Abbas and contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cut, saved again, and with names blurred.
