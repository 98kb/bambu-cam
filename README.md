<p align="center">
  <img src="packaging/bambu-cam.svg" width="112" alt="Bambu Cam icon">
</p>

<h1 align="center">Bambu Cam</h1>

<p align="center">
  <b>Your Bambu Lab printer, always in view.</b><br>
  A floating, always-on-top camera widget for Linux.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/printers-X1%20%C2%B7%20P1%20%C2%B7%20A1-00AE42?style=flat-square&labelColor=24292f" alt="Printers: X1, P1, A1">
  <img src="https://img.shields.io/badge/platform-Linux-3b434b?style=flat-square&labelColor=24292f" alt="Platform: Linux">
  <img src="https://img.shields.io/badge/python-3.11%2B-3b434b?style=flat-square&labelColor=24292f" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Qt-PySide6-3b434b?style=flat-square&labelColor=24292f" alt="Qt: PySide6">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3b434b?style=flat-square&labelColor=24292f" alt="License: MIT"></a>
</p>

<p align="center">
  <img src="docs/preview.svg" width="680" alt="Bambu Cam on hover: printer state, temperatures, toolbar and print progress">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="#configuration">Configuration</a>
</p>

---

## Features

<table>
  <tr>
    <td width="33%" valign="top"><b>📷 Live camera</b><br>Straight from the printer on your local network. No cloud account.</td>
    <td width="33%" valign="top"><b>📊 Print status</b><br>Hover to see the state, job, progress, time left, and nozzle and bed temperature.</td>
    <td width="33%" valign="top"><b>💡 Chamber light</b><br>Switch the light on and off from the toolbar.</td>
  </tr>
  <tr>
    <td valign="top"><b>📌 Stays out of the way</b><br>Keep on top, three sizes, resize with the wheel. Clicks on the shadow pass through.</td>
    <td valign="top"><b>🫧 Liquid glass</b><br>Controls appear only on hover, in glass that bends the image behind it.</td>
    <td valign="top"><b>🔍 Quick setup</b><br>Finds printers on your network and reads the access code from Bambu Studio or OrcaSlicer.</td>
  </tr>
</table>

## Supported printers

| Printer | Camera |
|---|---|
| X1, X1 Carbon, X1E | RTSPS on port 322 (needs `ffmpeg`) |
| P1P, P1S, A1, A1 mini | JPEG stream on port 6000 |

Status and light control use the printer's local MQTT server on port 8883.

The printer must be on the same network as your computer. You need its
**access code**. The printer shows it on its screen, in the network (WLAN)
settings.

## Install

### Debian / Ubuntu package

The package bundles Python and Qt in `/opt/bambu-cam`, so it has no Python
dependencies on the system.

```sh
VERSION=1.5.1 ./build-deb.sh          # needs uv and dpkg-deb
sudo apt-get install ./dist/bambu-cam_1.5.1_amd64.deb
```

Then start **Bambu Cam** from the application menu.

### Run from source

```sh
uv run bambu_cam.py
```

`uv` reads the dependencies from the script header. Without `uv`, install
`PySide6-Essentials` (6.7 or later) and run `python3 bambu_cam.py`.

## Use

| Action | Result |
|---|---|
| Drag | Move the widget |
| Mouse wheel | Resize |
| Double-click | Switch between medium and large |
| Hover | Show the toolbar and printer status |
| Right-click or tray icon | Full menu |
| Esc | Hide to tray |

Only one instance runs. Starting it again shows the widget.

## Configuration

The setup window writes `~/.config/bambu-cam/config.toml`:

```toml
ip = "192.168.1.50"
access_code = "12345678"
model = "auto"   # auto | x1 | p1  (p1 also covers the A1 series)
```

To change it later, use *Printer settings…* in the menu.

## Notes

- On Wayland the widget runs through XWayland, so it can stay on top and
  position itself. Set `QT_QPA_PLATFORM=wayland` to opt out.
- The whole app is one file, `bambu_cam.py`.

## License

[MIT](LICENSE)

Bambu Cam is not affiliated with or endorsed by Bambu Lab.
