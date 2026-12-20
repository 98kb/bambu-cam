# Bambu Cam

A floating, always-on-top camera widget for Bambu Lab printers on Linux.

It shows the printer camera in a small rounded window that you can drag
anywhere. Move the pointer over it to see the print status and the controls.

## Features

- Live camera from the printer on your local network. No cloud account is necessary.
- Printer status on hover: model, state, nozzle and bed temperature, job name,
  progress and time left.
- Chamber light on/off from the toolbar.
- Keep on top, three sizes, and resize with the mouse wheel.
- Tray icon with the full menu. Hide to tray, start at login.
- Setup window that finds printers on your network and reads the access code
  from Bambu Studio or OrcaSlicer if they have it.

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
