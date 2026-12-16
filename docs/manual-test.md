# Manual test checklist: OrCAD Capture 17.2

**English** | [한국어](manual-test.ko.md)

The automated tests use a mock of Capture's API. This checklist confirms each feature on a **real Capture 17.2**.
Use a **throw-away copy** of a design. Tick each box and note your Capture build (Help ▸ About) when you report results.

Setup: the bridge is installed (`install-bridge`), Capture is restarted, `check` prints OK, and the server is registered in your AI app.
Every step is a sentence you type to the assistant. Check the result **in Capture**, not only in the reply.

## A. Basics and safety

- [ ] **A1.** "Check the Capture connection." Expect `connected: true` and the right `.dsn`.
- [ ] **A2.** "Show the settings." Check `grid` 10 and `_path`.
- [ ] **A3.** "Set the Value of R1 to 1k." Then, in File Explorer, check `mcp_backups\<design>.<date-time>.dsn` next to the design.
- [ ] **A4.** Open any dialog in Capture (e.g. **Options ▸ Preferences**) and leave it open. Ask "Rotate R1 by 90 degrees".
      Expect "*Capture is not responding: a modal dialog box is probably open*" within about 5 s, and **no change**. Close the dialog.
- [ ] **A5.** "Run Tcl `expr 1+1`." Expect a refusal that mentions `EDA_MCP_ALLOW_EXEC`.
- [ ] **A6.** "Change Value of R1 to 2k and of R9999 to 3k, not a dry run." Expect an error and R1 **unchanged**.

## B. Placement, rotation, mirror (brief 6-1)

- [ ] **B1.** "Open SCHEMATIC1 / PAGE1." The page opens in Capture.
      If not, record the Tcl that Capture journals for opening a page and set `ui.open_page`.
- [ ] **B2.** "Place R from DISCRETE.OLB at (500, 300) with value 10k." Check:
      - the reply gives a reference (e.g. R12);
      - the part sits on the grid at that point.

      If nothing is placed:
      1. Turn on journaling (`SetOptionBool Journaling TRUE`).
      2. Place a part by hand.
      3. Copy the recorded command into `ui.place_part`.
- [ ] **B3.** "Rotate it to 90", then 180, then 270, then 0. Each time the body, pins and **property text** turn together.
      If the text does not follow, report the build: `RotateInstPropInContext` may not exist there.
- [ ] **B4.** "Mirror it", then "un-mirror it."
- [ ] **B5.** "Show the pin geometry of the part." Compare the pin coordinates with Capture's status bar when you hover over the pin ends.

## C. Labels and connectivity (brief 6-2)

- [ ] **C1.** "Connect pin 1 of it to TEST_A and pin 2 to GND with net labels." Expect short stubs pointing away from the part and `verified: true`.
- [ ] **C2.** Repeat for a part rotated by 90°: the stubs must point up and down.
- [ ] **C3.** In Capture, create the netlist, or ask "which pins are on TEST_A?". The pin must appear on TEST_A.

## D. Templates (brief 6-3)

- [ ] **D1.** "List templates." Expect the 5 built-in ones.
- [ ] **D2.** "Place voltage_divider at (700, 300) with TOP=+5V and OUT=VSENSE." Expect 2 resistors, 4 labels, and `unverified_connections` empty.
- [ ] **D3.** "Check the page." Expect **no** issues that involve the new parts (other pre-existing issues may remain).
- [ ] **D4.** Make a template from a small proven area: "Make a template named my_block from the area (left, top, right, bottom)."
      The file appears in `%APPDATA%\eda-mcp\orcad-capture-172\templates`.

## E. Automatic layout

- [ ] **E1.** "Auto place on PAGE1, dry run: an input group with R 10k and C 100n." Check that the zones are listed.
- [ ] **E2.** Run it for real. The parts land inside the input zone, do not overlap anything, and are labelled.
- [ ] **E3.** Ask for so many parts that the zone overflows. Expect a clear "zone is full" error and the parts removed again.

## F. Visual feedback (brief 6-4, 6-5)

- [ ] **F1.** "Show me a preview of PAGE1." Compare the image with Capture's screen: positions, rotations and labels.
- [ ] **F2.** Move one part onto another by hand, then ask for the preview again. The overlap is circled in red and listed.
- [ ] **F3.** (Ghostscript installed) Ask for `capture_pdf_environment`, follow its advice, then export a PDF and ask for `capture_pdf_to_images` with tiles=2.
      Check that pin numbers are readable in the tiles.

## G. Bulk edits, deletion, rollback (brief 6-7)

- [ ] **G1.** "Change Value of all R* parts to 4.7k, dry run." You see the old → new table and nothing changes.
- [ ] **G2.** Run it for real, then check a few parts in Capture.
- [ ] **G3.** "Delete the parts you placed in B2, dry run", then for real. They disappear. Their labels stay; this is expected.
- [ ] **G4.** "List backups." Restore one:
      1. Close the design.
      2. Copy the backup over the `.dsn`.
      3. Reopen it.

      The design is back to the earlier state.

## Report

Please open an issue with the following:
- your Capture build;
- the boxes that failed and the error text;
- if you changed any `ui.*` settings, the values that worked.

This is what turns 🧪 into ✅ for everyone.
