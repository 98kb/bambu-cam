# Bambu Cam

- Release: before you build, tag, publish or edit a release, read [RELEASING.md](RELEASING.md).
- `docs/` is the public website. GitHub Pages publishes it on each push to `main`, so keep internal documents out of it.
- Look and words: [DESIGN.md](DESIGN.md) has the rules for the app and the website, and [PRODUCT.md](PRODUCT.md) says who they are for. Before you change what the user sees, read [internal/visual-decisions.md](internal/visual-decisions.md): it has the prototype procedure and says how to use `impeccable`.
- Visual evidence: a pull request that changes what the user sees (a window, a menu, a notification) shows each change as a still, base beside head. A committed recipe in `packaging/evidence/` renders it offscreen, and `packaging/evidence/evidence.py` publishes it to the orphan `evidence` branch (its docstring has the commands and setup). Put the stills inline in the PR body and link them from the ledger rows they support. An item with no still says why. A look that depends on one desktop (Windows, GNOME, KDE) stays "check on the device".

## Specialized agents

- **prototyper** (overlay: `internal/prototyper-overlay.md`): builds prototype directions for one visual decision and commits its sign-off record. Delegate when a visual decision opens.
