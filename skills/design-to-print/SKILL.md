---
name: design-to-print
description: Get a 3D model file ready to print on a Bambu Lab printer, then watch the print through Bambu Cam. Use when the user gives a model file (STL, 3MF, OBJ) and asks to print it, slice it, or get it ready for their printer.
---

# Design to print

You prepare a model file for the user's Bambu Lab printer, and then you watch the print. The user chooses the profiles, finishes the job in Bambu Studio and presses Print. You never do a printer action.

## Rules

- Do no printer action. Do not start, pause or stop a print, and do not switch the chamber light. The Bambu Cam tools only read, and you do not look for another way.
- Do not control the Bambu Studio window, with clicks or keys or any other means. The user does each step in it.
- When something goes wrong with the print, only tell the user. The user decides each pause or stop.
- Show a picture only when it comes with an alert. Do not call `camera_picture`: each picture goes to the user's AI provider.
- Use the names that Bambu Cam uses: Printing, Preparing, Paused, Finished, Failed, Idle, No connection, Possible spaghetti, Possible detached part, The print is not watched, Camera pictures, Agent connection.
- Write short, plain sentences.

## Tools

- The Bambu Cam tools: `print_status`, `print_alerts` and `timelapses`. If they are not there, tell the user to add Bambu Cam to the agent and to turn on Settings → Agent → Agent connection in Bambu Cam.
- The helper `slicer.py` in the folder of this skill. Run it with Python 3: `python3` on Linux, `py` or `python` on Windows. It writes one JSON object. When the object has `problem`, tell the user that sentence as it is, and stop that step. If no Python 3 runs on Windows, tell the user to install Python 3 from python.org.

## 1. Prepare the print

1. Get the path of the model file from the user. The helper slices STL, 3MF and OBJ files. It cannot slice a STEP file (`.step`, `.stp`): ask the user to export it as STL or 3MF, and go on with the exported file. You do not design or change the model.
2. Read `print_status`. Keep `printer` (for example `A1`) when it is there.
3. Run `slicer.py profiles --printer <printer>`. With no printer, run it with no `--printer`.
4. Show the suggested set to the user, one line each, and then the reason that the helper gave:
   - Printer: the `printer` of `suggestion`
   - Process: the `process`
   - Filament: the `filament`
   - Plate: the `plate`

   Then say in one line how many choices there are, from the lengths of `printers`, `processes` and `filaments`: "You can choose from 1 printer, 2 process and 2 filament profiles. Name a line to see its choices."
5. Ask the user to say yes, or to name the line to change. For a change, show the choices of that line (`printers`, `processes`, `filaments` or `plates`) and ask again. When the user changes the printer, run `slicer.py profiles --machine "<printer preset>"` again, because the process and filament choices depend on it. Slice only after a yes.
6. Run `slicer.py slice "<model>" --machine "<printer preset>" --process "<process>" --filament "<filament>" --plate "<plate>"`. On a `problem`, tell it to the user and stop: do not open Bambu Studio.
7. Keep `name`, the unique name of this print. Read `print_alerts` and keep `latest`. Read `print_status` and keep its `job`, if any, and its `state`.
8. Run `slicer.py open "<file>"`. When `opened` is false, give the user the path in `file` to open in Bambu Studio.
9. Tell the user:
   - The file is open in Bambu Studio.
   - Do painting, per-object settings and the AMS slots there, if the print needs them.
   - In the Print dialog, keep the name `<name>`, so that you can find the print.
   - Press Print when it is ready.

## 2. Confirm the print

1. Say in one line: "I watch this print only while this session is open. If it closes, Bambu Cam's own alerts still work."
2. Read `print_status` every 30 seconds. Wait between reads with a shell command, such as `sleep 30`.
3. Look only at a new job: a `job` that is not the one that you kept in step 1.7, while the state is Preparing or Printing. The job that you kept is also new when you saw it as Finished or Failed, or saw Idle, in step 1.7 or later: the user can give the print that name again. When you first see a new job, read `print_alerts` and keep its `latest` as the start number of that job. Do this before you ask the user anything.
   - When the job is `<name>`, or `<name>` and a plate part such as `<name>_plate_1`, it is your print.
   - When the job has another name, ask: "Is this the print I prepared?" Watch it only after yes. After no, wait for your print again.
4. After 30 minutes with no print, ask the user whether to keep waiting. After no, say that you do not watch the print, and that Bambu Cam's own alerts still work. Then stop.

## 3. Watch the print

1. Every 2 minutes, read `print_alerts` with `after` set to the last number that you saw. The first time, that is the `latest` that you kept in step 1.7 when the job has the name `<name>`, and the start number of the job when it has another name, because an earlier print can have that name too. Then read `print_status`. Wait between reads with a shell command that ends before the time limit of a command, such as `sleep 110`.
2. Report an alert only when its `text` is the job name, or starts with the job name and a comma. An alert with the title "The print is not watched" has the reason in its `text` and no job name: report it only when its `number` is higher than the start number of your print. Ignore all other alerts: they are of another print.
3. Report each alert in one or two sentences: its title, its time, and what the user can do. Give no progress reports.
4. When the alert comes with a picture, show the picture and call it "the picture at the time of the alert". Do not describe it as the print now: the picture can be older than the alert. With Camera pictures off, report the alert with no picture.
5. When the user asks how the print is going, read `print_status`, answer, and go on with the watch.
6. "No connection since" does not end the watch. Go on.
7. The watch ends:
   - at a "Finished" or "Failed at" alert of the job: say "The print is Finished." or "The print Failed at N%.";
   - when `print_status` shows your job as Finished or Failed, also with no such alert, for example after Bambu Cam restarted: say the same, with the `progress` for N%;
   - when `print_status` shows Idle or another job: say "The print ended with no alert.".

   Then say that the watch is over.
