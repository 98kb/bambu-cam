<p align="center">
  <img src="packaging/bambu-cam.svg" width="112" alt="Bambu Cam icon">
</p>

<h1 align="center">Bambu Cam</h1>

<p align="center">
  <b>Your Bambu Lab printer, always in view.</b><br>
  A floating, always-on-top camera widget for Linux and Windows.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/printers-X1%20%C2%B7%20P1%20%C2%B7%20A1-00AE42?style=flat-square&labelColor=24292f" alt="Printers: X1, P1, A1">
  <img src="https://img.shields.io/badge/platform-Linux%20%C2%B7%20Windows-3b434b?style=flat-square&labelColor=24292f" alt="Platform: Linux, Windows">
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
    <td width="50%" valign="top"><b>📷 Live camera</b><br>Straight from the printer on your local network. No cloud account.</td>
    <td width="50%" valign="top"><b>📊 Print status</b><br>Hover to see the state, job, progress, time left, and nozzle and bed temperature.</td>
  </tr>
  <tr>
    <td valign="top"><b>💡 Chamber light</b><br>Switch the light on and off from the toolbar.</td>
    <td valign="top"><b>📌 Stays out of the way</b><br>Keep on top, in one of three sizes.</td>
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

Download `bambu-cam_<version>_amd64.deb` from the
[latest release](https://github.com/98kb/bambu-cam/releases/latest), then
install it:

```sh
sudo apt install ./bambu-cam_1.6.0_amd64.deb
```

Then start **Bambu Cam** from the application menu.

The package bundles Python and Qt in `/opt/bambu-cam`, so it has no Python
dependencies on the system.

### Build the package

```sh
VERSION=1.6.0 ./build-deb.sh          # needs uv and dpkg-deb
sudo apt install ./dist/bambu-cam_1.6.0_amd64.deb
```

### Windows installer

Download `bambu-cam-<version>-setup.exe` from the
[latest release](https://github.com/98kb/bambu-cam/releases/latest) and run it.
It installs for your user only (no administrator rights) and adds
**Bambu Cam** to the Start menu.

The installer is not signed. Windows SmartScreen shows *Windows protected
your PC*. Select **More info**, then **Run anyway**.

The installer bundles Python, Qt and `ffmpeg` (FFmpeg 8.1, LGPL build from
[BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds)). Their licenses
are in the `licenses` folder of the installation.

### Build the Windows installer

The GitHub Actions workflow *Windows build* builds it. To build on Windows,
run this in Git Bash (needs uv and Inno Setup 6):

```sh
VERSION=1.6.0 ./build-windows.sh
```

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

The setup window writes `~/.config/bambu-cam/config.toml`
(on Windows, `%APPDATA%\bambu-cam\config.toml`):

```toml
ip = "192.168.1.50"
access_code = "12345678"
model = "auto"   # auto | x1 | p1  (p1 also covers the A1 series)
cert_sha256 = "…"  # the printer's TLS certificate, pinned at the first connection
```

To change it later, use *Printer settings…* in the menu.

The app sends the access code only to the printer with the pinned certificate.
If the printer gets a new certificate (for example, after a reset), the widget
shows *printer certificate changed*. Then use *Printer settings…* to connect
again.

## Notes

- On Wayland the widget runs through XWayland, so it can stay on top and
  position itself. Set `QT_QPA_PLATFORM=wayland` to opt out.
- The app is one file, `bambu_cam.py`, plus `bambu_ca.pem`: Bambu Lab's
  printer CA certificates, which discovery uses to tell real printers from fakes.

## License

[MIT](LICENSE)

Bambu Cam is not affiliated with or endorsed by Bambu Lab.
