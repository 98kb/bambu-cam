---
decision: VD2
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: open
---

# The camera window: record

Open. On 2026-12-25 the owner chose **Four corners**, with a clean picture and the edge line. The other surfaces wait for a verdict.

Open `index.html` over HTTP, from the directory above this one.

## Round 1

- **Four corners**: each fact has its own corner, at every size.
- **One card**: all facts in one card top left, all controls bottom right.
- **Frame** (the wildcard): the edge of the window is the progress bar, and there are no words at rest while it prints. It departs from `DESIGN.md`: no tag at rest, no bar on the lower edge, and a moving line while it connects.

All three have the same behaviour and the same choices for the picture finish and the edge line.

## Verdicts

| Surface | Verdict |
|---|---|
| Edge, shadow and picture texture | Accepted: edge line, clean picture |
| Layout | Accepted: Four corners |
| Status in all states | Waiting |
| Toolbar | Waiting |
| Printer label | Waiting |
| Temperatures | Waiting |
| Job progress | Waiting |
| No-picture background | Waiting |
| Failure message | Waiting |
| Sizes | Waiting |
| Move, resize, hide and keyboard use | Waiting |

## Changes after the choice

The contrast was calculated on a fully white and a fully black picture. Text is at least 5.8:1. Two parts were too weak on a white picture, and changed:

- Live light: 2.8:1 on glass. It now has a 1 px dark outline.
- Red progress tip of a failed print: 1.5:1 on the bar. The tip is now grey, and the status tag is red.
