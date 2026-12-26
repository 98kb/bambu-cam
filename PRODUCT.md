# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One person with a Bambu Lab printer at home, often an entry-level model. They work on a computer on the same network while it prints.

They are comfortable installing an app but are not a network expert. They want to know at a glance that the print is fine, and otherwise forget the window is there.

## Product Purpose

Bambu Cam is a small live camera window that floats on top of other work. It shows the picture and the status of a print, and tells the user when something needs attention.

Entry-level printers do not come with good camera and AI features. Bambu Cam fills the gaps that are feasible to build.

It succeeds when the user stops walking to the printer to check on it.

## Positioning

- The picture comes straight from the printer on the local network. No cloud account is needed.
- It makes one timelapse of each print, with nothing to start or stop.
- It can watch the picture for a failed print, on the user's own computer.

## Operating Context

- A desktop app for Windows 10 and 11, and for Debian and Ubuntu. It is built with Qt Widgets, not web technology.
- A website that shows the app and gives the downloads.
- The camera window stays in view for hours, beside unrelated work. The dialogs open rarely: at first start and for settings.
- The app also speaks through a tray icon and desktop notifications. The operating system draws the notifications and the installer window.

"Platform: web" above is for the website. The design tool that reads this file has no value for a desktop app.

## Capabilities and Constraints

- Functions: live camera, print status, chamber light, automatic timelapse with steady bed, print alerts, print watcher, updates.
- Printers: X1, X1 Carbon, X1E, P1P, P1S, A1 and A1 mini. The design assumes one printer.
- The camera picture can be bright, dark, pale or low in quality. The app does not control it.
- The app packages contain no Qt Quick, so each surface must be possible with Qt Widgets and custom painting.
- The print watcher is experimental. It can miss a failure and give false alarms, and it does not pause or stop a print.
- The app only watches. The chamber light is the only thing it changes on the printer.
- Windows 10 and 11 are not tested on a real computer.

## Brand Commitments

- The name is Bambu Cam.
- It is unofficial. It is not affiliated with or endorsed by Bambu Lab, and it must not look like it is.
- Copy uses plain words before technical ones.

## Evidence on Hand

- Licensed camera pictures, with their sources: `internal/prototypes/2026-12-25-design-system-overhaul/pictures/`.
- Results of the failure detector test: `internal/detector-test.md`. It found 9 of 13 failed prints and gave a false alarm in 1 of 60 good ones.
- There are no testimonials, user counts, press quotes or usage figures. Do not invent them.

## Product Principles

1. A glance is enough. The user learns that the print is fine without a click.
2. Quiet until it matters. The product asks for attention only when the user must act.
3. Plain words first. Someone who is not a network expert can finish every step.
4. Entry-level first. The camera, timelapse and watcher are easy to find and good to use with a cheaper printer.
5. Private by default. Pictures stay on the user's network unless the user agrees to send them.

## Accessibility & Inclusion

- Each control that Bambu Cam draws can be reached and used with the keyboard, and has an accessible name.
- Text and controls stay readable on bright and dark camera pictures.
