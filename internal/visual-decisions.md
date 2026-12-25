# How to change what the user sees

Use this procedure for each visual change of the app or the website that has more than one good answer. A correction that follows [DESIGN.md](../DESIGN.md) exactly needs no prototype.

## Before you start

1. Read [PRODUCT.md](../PRODUCT.md) and [DESIGN.md](../DESIGN.md).
2. List the visual decisions of the effort, and the surfaces that each one settles.
3. Put them in order. The look comes before a surface, and a surface comes before its details.

## The shared prototype

- Each effort has its own shared prototype in `internal/prototypes/<date>-<effort>/`. All decisions of the effort build into it.
- Make it with the `ce-prototype` skill, at production quality in each round: real states, real motion and real words.
- Use real camera pictures with a licence that allows reuse. Record the source and the licence of each one. Include a bright chamber, a dark chamber, a pale print, a failed print and an entry-level camera. If no failed print has a suitable licence, show the failure message over another real picture.
- When the last decision is signed off, the shared prototype is the target for the build.

## One decision at a time

1. Only one decision is open. The next one starts when this one is signed off or dropped.
2. Show more than one direction. Exactly one is a wildcard that departs from DESIGN.md. The first round of a new look shows directions that differ clearly in colour, type, shape, density and motion.
3. The decision closes when the owner accepted, changed or dropped each surface on its list. A surface that stays open can become its own decision.
4. Put the chosen direction into the shared prototype at sign-off.
5. After the sign-off of a new look for the app, render the same content in Qt and compare it with the prototype. The next decision starts when the owner accepts the match.
6. If a later decision shows that a closed one is wrong, pause the current one and reopen only the closed one.

Plan the build only when each decision of the effort is signed off or dropped. If a signed-off design cannot be built, stop and ask the owner. Do not choose another direction yourself.

## The record

Each decision has a committed `internal/prototypes/<date>-<decision>/signoff.md` with:

- the outcome, and the accepted, changed and dropped surfaces;
- the chosen direction and the reasons for it, in the words of the owner;
- each rejected direction and the reason;
- each proposed change to DESIGN.md, with the answer of the owner.

## The `impeccable` skill

- `impeccable` made PRODUCT.md and DESIGN.md. Use it to change them.
- Use its critique and its quality rules for all surfaces, the app and the website.
- Use its automatic detector for the website only. It reads HTML and CSS, and the app has none.
- The owner and the sign-off records decide. When `impeccable` disagrees with them, they win.

## After the build

- `packaging/test_design.py` compares the values in the app and in `docs/style.css` with the top of DESIGN.md. Change DESIGN.md first, then the copies.
- Show each changed surface as a still, base beside head (see [AGENTS.md](../AGENTS.md)).
