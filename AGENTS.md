# Bambu Cam

- Release: before you build, tag, publish or edit a release, read [RELEASING.md](RELEASING.md).
- `docs/` is the public website. GitHub Pages publishes it on each push to `main`, so keep internal documents out of it.
- Visual evidence: a pull request that changes what the user sees (a window, a menu, a notification) shows each change as a still, base beside head. A committed recipe in `packaging/evidence/` renders it offscreen, and `packaging/evidence/evidence.py` publishes it to the orphan `evidence` branch (its docstring has the commands and setup). Put the stills inline in the PR body and link them from the ledger rows they support. An item with no still says why. A look that depends on one desktop (Windows, GNOME, KDE) stays "check on the device".
