# Tool reference: OrCAD Capture 17.2 MCP server

**English** | [한국어](TOOLS.ko.md)

Your AI assistant chooses and calls these tools for you; you just ask in plain language.
This page lists what is possible, so you know what to ask for and what to expect.
Things users often expect but that are **not** possible are listed in **[LIMITATIONS.md](LIMITATIONS.md)**.

- **Mode**
  - `R` works in read-only mode (`EDA_MCP_MODE=read`).
  - `W` needs write mode (the default).
  - `X` also needs `EDA_MCP_ALLOW_EXEC=1`, because it runs raw Tcl.
- **Changes design**: the tool changes the design in Capture's memory. Changes reach the `.dsn` file only after `capture_save_design`.
- **Backup**: before every `W` tool changes anything, the saved `.dsn` is copied to `mcp_backups\` next to it (see [Backups](#backups)).
- All structured tools work on the **active design**, the one selected in Capture's Project Manager.
- Status: ✅ implemented and tested against a mock of the Capture API · 🧪 experimental, needs confirmation on your Capture build. Nothing has been verified on a real Capture 17.2 yet (see [Status](#status-and-verification)).

## Coordinates

Capture stores positions in **database units: 100 = 1 inch**.
- The default grid is 10 (0.1 inch); every coordinate a tool receives is **snapped to the grid**.
- x grows to the right and y grows **downwards**; (0, 0) is the top-left corner of the page.
- An A-size page is 1100 × 850.

## At a glance

### Read and review (v0.1)

| # | Tool | What it does | Mode | Changes design |
|---|---|---|---|---|
| 1 | `capture_status` | Bridge connection, Tcl version, active design | R | |
| 2 | `capture_list_designs` | Open designs | R | |
| 3 | `capture_list_pages` | Schematic folders and pages | R | |
| 4 | `capture_list_parts` | Placed parts with value, footprint, library, page | R | |
| 5 | `capture_get_part` | One part: all properties and pins with nets | R | |
| 6 | `capture_list_nets` | Net names | R | |
| 7 | `capture_get_netlist` | Pin-level connectivity of the design | R | |
| 8 | `capture_export_pads_netlist` | Write a PADS-PCB netlist file | R | no (writes a file) |
| 9 | `capture_compare_with_pads` | Diff schematic vs. PADS netlist / ASCII | R | |
| 10 | `capture_find_commands` | Search Tcl commands available in Capture | R | |
| 11 | `capture_set_part_property` | Set one part property | W | yes |
| 12 | `capture_save_design` | Save the active design | W | writes .dsn |
| 13 | `capture_run_menu` | Run a Capture menu command | W | possibly |
| 14 | `capture_describe_object` | List methods of a DBO object | X | possibly |
| 15 | `capture_exec_tcl` | Run any Tcl script inside Capture | X | possibly |

### Safety (new in 0.2)

| # | Tool | What it does | Mode | Status |
|---|---|---|---|---|
| 16 | `capture_get_settings` | Effective settings and the settings file path | R | ✅ |
| 17 | `capture_backup_design` | Back up the saved .dsn now | R | ✅ |
| 18 | `capture_list_backups` | Backups of the active design, newest first | R | ✅ |
| 19 | `capture_set_properties` | Many property changes at once, all or nothing; **dry run by default** | W | ✅ |
| 20 | `capture_delete_parts` | Delete parts; **dry run by default** | W | ✅ 🧪 |

### Placement (new in 0.2)

| # | Tool | What it does | Mode | Status |
|---|---|---|---|---|
| 21 | `capture_open_page` | Open a page in Capture's editor | W | 🧪 |
| 22 | `capture_place_part` | Place a library part; **returns its new reference** | W | 🧪 |
| 23 | `capture_rotate_part` | Rotate to 0/90/180/270° (property text follows) | W | ✅ |
| 24 | `capture_mirror_part` | Mirror / un-mirror | W | ✅ |
| 25 | `capture_move_part` | Move a part to a grid point | W | ✅ |
| 26 | `capture_place_wire` | Draw a wire | W | 🧪 |
| 27 | `capture_place_net_alias` | Put a net alias (label) on a wire | W | 🧪 |
| 28 | `capture_connect_pin_by_label` | Short stub wire from a pin + net alias, in the pin's direction | W | 🧪 |
| 29 | `capture_get_pin_geometry` | Absolute pin positions and directions | R | ✅ |
| 30 | `capture_get_part_bbox` | Part box, with and without property text | R | ✅ |

### Checking and visual feedback (new in 0.2)

| # | Tool | What it does | Mode | Status |
|---|---|---|---|---|
| 31 | `capture_get_page_geometry` | Raw page geometry: parts, pins, wires, aliases, symbols | R | ✅ |
| 32 | `capture_check_page` | Overlaps, off-grid, crossings, unconnected pins, dangling wires, alias conflicts, out of page | R | ✅ |
| 33 | `capture_render_preview` | PNG preview drawn from the database, problems circled in red | R | ✅ |
| 34 | `capture_pdf_environment` | What Capture's PDF export needs and what is missing | R | ✅ |
| 35 | `capture_export_pdf` | PDF through Capture's own exporter | R | 🧪 |
| 36 | `capture_pdf_to_images` | PDF page → overview + zoomed tiles | R | ✅ |

### Templates and automatic layout (new in 0.2)

| # | Tool | What it does | Mode | Status |
|---|---|---|---|---|
| 37 | `capture_list_templates` | Circuit-block templates and their parameters | R | ✅ |
| 38 | `capture_get_template` | One template's definition | R | ✅ |
| 39 | `capture_place_template` | Place a block (parts + labels) with parameters, roll back on failure | W | 🧪 |
| 40 | `capture_template_from_region` | Save part of a page as a new template | R | ✅ |
| 41 | `capture_auto_place` | Place functional groups in page zones without collisions, then label pins | W | 🧪 |

🧪 here means the tool relies on Capture's **UI-level Tcl commands** (`PlacePart`, `PlaceWire`, `PlaceNetAlias`, `OPage`). Their exact syntax can differ between Capture builds and is configurable (see [Settings file](#settings-file)). The database-level parts of the same tools (finding the new part, naming it, rotating, reading back and verifying) are ✅.

## What you can and cannot do

| Task | Supported? | How |
|---|---|---|
| Browse pages, parts, properties, pins, nets | ✅ | tools 2–7 |
| Find parts by reference / page (wildcards `U*`, `*PWR*`) | ✅ | `capture_list_parts` |
| BOM-style listing, missing footprints / values | ✅ | `capture_list_parts` + the assistant's analysis |
| Edit one property, or many at once with preview and rollback | ✅ | tools 11, 19 |
| Save, with an automatic backup of the previous file | ✅ | tool 12 |
| Netlist for PADS, schematic-vs-board comparison | ✅ | tools 8–9 |
| Place parts and get their reference immediately | ✅ 🧪 | tool 22 |
| Rotate, mirror, move parts | ✅ | tools 23–25 |
| Connect pins with net labels (stub + alias) | ✅ 🧪 | tool 28 |
| Place proven circuit blocks (divider, pull-up, RC, decoupling, crystal…) | ✅ 🧪 | tools 37–39 |
| Arrange groups of parts in page zones (power top, connectors left, signal flow left → right) | ✅ 🧪 | tool 41 |
| Check a page for overlaps, off-grid objects, crossings, unconnected pins… | ✅ | tool 32 |
| See the page as an image | ✅ | tool 33 (no extra software); tools 35–36 with Ghostscript |
| Delete parts | ✅ 🧪 | tool 20 (dry run first) |
| Route wires between distant pins (auto-router) | ❌ by design | connections use short stubs + net labels; this is more reliable and easier to read |
| Draw buses, hierarchical blocks, ports, off-page connectors | ⚠️ advanced | `capture_exec_tcl` only |
| Delete wires / aliases, undo a whole session | ⚠️ | restore a backup (tool 18) |
| Annotate, DRC, BOM report, Allegro/other netlists | ⚠️ through Capture's own commands | `capture_run_menu` / `capture_exec_tcl`. Dialogs need a person to click. |
| Edit library parts (.olb) | ⚠️ advanced | `capture_exec_tcl` only |
| Hierarchical occurrence properties | ❌ | instance properties only |
| Capture CIS database, PSpice, PCB layout | ❌ | not supported |
| Several Capture windows at once | ❌ | one bridge per port; the first Capture window owns it |
| Remote PC / network access | ❌ | by design, localhost only |

## How the assistant should draw (and how you can ask)

The server decides **where** things go; the assistant decides **what** goes in. In practice:

1. Prefer a **template** (`capture_place_template`) or **automatic layout** (`capture_auto_place`) over typing coordinates.
2. Connect with **net labels** (`capture_connect_pin_by_label`), not long wires.
3. After each step, run **`capture_check_page`**. When useful, also look at **`capture_render_preview`**. Fix what is reported, then check again.
4. For bulk edits and deletions, show the **dry run** first.

Example: *"On PAGE2, use auto place: input group with R 10k (pin 1 IN_A, pin 2 ADC0) and C 100n (ADC0, GND); a bypass cap 100n next to U1 below it (VCC, GND). Then check the page and show me a preview."*

## Tool details

### 1–15: reading, editing, export (from 0.1)

- **`capture_status`**
  - Never fails.
  - Returns `connected`, `port`, `api_version`, `tcl_version`, `executable` and `active_design` (the .dsn path), or `error`.
- **`capture_list_designs`** and **`capture_list_pages`**
  - Open designs.
  - `[{schematic, pages}]`, including hierarchical child schematics.
- **`capture_list_parts(schematic="", page="", ref_pattern="")`**
  - Filters are case-insensitive wildcards.
  - Returns `ref`, `value`, `footprint`, `source_part`, `source_lib`, `schematic`, `page`.
  - Multi-section parts (U1A, U1B) appear once per section.
  - Reused hierarchical blocks are listed once.
- **`capture_get_part(ref)`**
  - Returns all effective properties and the pins with their nets.
  - If several parts share the reference, the first one is returned.
- **`capture_list_nets(pattern="")`** and **`capture_get_netlist()`**
  - Return net names, and `{net: ["U1.7", ...]}`.
  - Built from page-level names: aliases, power symbols and off-page connectors merge by name.
  - Hierarchical port renaming is **not** resolved, so use it for review rather than production.
- **`capture_export_pads_netlist(output_path)`**
  - Writes a `*PADS-PCB*` netlist.
  - Part type = Value, with spaces turned into `_`; decal = PCB Footprint.
- **`capture_compare_with_pads(pads_file)`**
  - Compares the schematic (`a`) with a PADS netlist or `.asc` file (`b`).
  - Shows parts, part types, nets and pin moves.
  - Matching is by name, so a renamed net shows as one removed and one added.
- **`capture_find_commands(pattern="*Dbo*")`**: searches the Tcl commands of your build.
- **`capture_set_part_property(ref, name, value)`** (W)
  - Sets an instance property and reads it back.
  - Returns the backup information as well.
- **`capture_save_design()`** (W)
  - Saves the design: `method` is `dbo`, or `menu` as a fallback.
  - The previously saved file is backed up first.
- **`capture_run_menu(menu_path)`** (W)
  - Runs a menu command, e.g. `File::Save`. English UI names are expected.
  - A command that opens a dialog waits for a person.
- **`capture_describe_object(tcl_expression)`** and **`capture_exec_tcl(script, timeout_seconds=120)`** (X)
  - Run raw Tcl. **Disabled unless `EDA_MCP_ALLOW_EXEC=1`** (see [Security](#security)).
  - Capture 17.2 embeds Tcl 8.4: no `dict`, `{*}` or `lmap`.
  - Helpers available in scripts:
    - Navigation: `::mcpcap::activeDesign`, `::mcpcap::schematics`, `::mcpcap::pages`, `::mcpcap::partInsts`, `::mcpcap::pins`, `::mcpcap::locate`
    - Parts: `::mcpcap::refOf`, `::mcpcap::prop`, `::mcpcap::instGeom`, `::mcpcap::pageGeometry`
    - JSON output: `::mcpjson::*`

### 16. `capture_get_settings`
Returns the effective settings: built-in defaults merged with your settings file. The result shows the file path (`_path`) and whether the file exists (`_exists`).

### 17–18. `capture_backup_design`, `capture_list_backups`
- `capture_backup_design` copies the saved `.dsn` now.
- `capture_list_backups` returns `path`, `size` and `time`, newest first.
- To restore a backup:
  1. Close the design in Capture.
  2. Copy the backup over the `.dsn`.
  3. Reopen it.

### 19. `capture_set_properties(changes, dry_run=True)`
| Parameter | Meaning |
|---|---|
| `changes` | `[{"ref": "R1", "name": "Value", "value": "4k7"}, ...]` |
| `dry_run` | `true` (default): only returns the `old → new` table |

- All references are checked first. If any change fails, the changes already applied are **restored**, and the error says so.
- Returns `changes` (ref, property, old, new) and `applied`.

### 20. `capture_delete_parts(refs, dry_run=True)`
- With the dry run (default), lists what would be deleted.
- If any reference does not exist, **nothing** is deleted.
- Deletion cannot be undone through the API; the automatic backup is the way back.
- 🧪 Tries the `DeletePartInst`, `DeleteObject` and `Delete` methods in that order.
- Wires and labels attached to the deleted parts stay on the page; run `capture_check_page` afterwards.

### 21. `capture_open_page(schematic, page)` 🧪
Opens the page in Capture's editor; placement commands act on the open page. If the settings template `ui.open_page` is empty, this step is skipped and you open the page yourself.

### 22. `capture_place_part(lib, part, x, y, rotation=0, mirror=False, reference="", value="", properties={}, schematic="", page="")` 🧪
| Parameter | Meaning |
|---|---|
| `lib` | library file name (e.g. `DISCRETE.OLB`) or full path. A bare name is searched in `library_dirs` from the settings and in Capture's `tools\capture\library` |
| `part` | part name in that library |
| `x`, `y` | origin in database units (snapped to the grid) |
| `rotation` | 0, 90, 180, 270 |
| `reference` | empty: the next free number for the prefix (`R7`, `C12`, …) |
| `value`, `properties` | set right after placing |
| `schematic`, `page` | opened first when given; otherwise the page open in Capture is used |

- Returns the **reference**, the page, the resolved library path and the part's full geometry, so the next step can use the part by name at once.
- How it works:
  1. The UI command `PlacePart` places the part.
  2. The new part is found by comparing the design before and after.
  3. The reference, value, properties, rotation and mirror are set through the database API.
- If no part appeared, you get a clear error, and nothing else is changed.

### 23–25. `capture_rotate_part(ref, rotation)`, `capture_mirror_part(ref, mirror=True)`, `capture_move_part(ref, x, y)`
- Return the part's new geometry: origin, rotation, mirror, box, pins and property text.
- Property text rotates with the part: `RotateInstPropInContext` is switched on automatically, through `ui.init_commands`.
- Moving a part does **not** drag the wires attached to it. Prefer net labels, and check the page after moving.

### 26–27. `capture_place_wire(x1, y1, x2, y2)`, `capture_place_net_alias(x, y, name)` 🧪
- Act on the open page.
- Coordinates are snapped to the grid.
- An alias must sit on a wire.

### 28. `capture_connect_pin_by_label(ref, pin, net, stub_length=0)` 🧪
- `pin` is a pin number or a pin name.
- Draws a stub from the pin **in the pin's own direction**, taking rotation and mirroring into account.
- The stub is 30 units by default. For pins on the left side it is lengthened so the label text fits on the wire.
- Puts the alias near the free end, then **reads the page back** and returns `verified: true` when the wire and alias are there.
- Hidden power pins are refused: they connect through their net name.
- No routing is attempted.

### 29–30. `capture_get_pin_geometry(ref)`, `capture_get_part_bbox(ref)`
- **Pins** (`capture_get_pin_geometry`): absolute coordinates, `direction` (left/right/up/down), net and the hidden flag.
- **Box** (`capture_get_part_bbox`): `body`, plus `with_text`, which adds the visible property text, estimated from the text metrics in the settings.

### 31–32. `capture_get_page_geometry`, `capture_check_page(schematic="", page="", max_issues=200)`
If `schematic` and `page` are omitted and the design has only one page, that page is used. Otherwise the error lists the pages to choose from.

`capture_check_page` returns `ok`, a `summary` with counts per issue type, and `issues` (type, message, x, y, refs). Issue types:

| Type | Meaning |
|---|---|
| `overlap_part_part` | two part bodies overlap |
| `overlap_text` | property text overlaps another part or text |
| `off_grid` | part origin, pin or wire end not on the grid |
| `wire_crossing` | two wires cross (T-junctions and shared ends do not count) |
| `unconnected_pin` | visible pin without wire, net or no-connect mark |
| `dangling_wire` | wire end touching nothing (label stubs are not counted) |
| `conflicting_aliases` | one connected wire group carries two different net names |
| `out_of_page` | object outside the page border |

Text sizes are estimates (`text_metrics` in the settings), so `overlap_text` can be slightly off. Everything else is exact.

### 33. `capture_render_preview(schematic="", page="", region=None, highlight=True, max_px=1600)`
- Returns a **PNG image** and a JSON legend.
- Drawn from the database: grid, page border, part boxes with pins, wires (green), net labels (brown), property text, power and off-page symbols.
- Problems from `capture_check_page` are **circled and numbered in red**.
- `region=[left, top, right, bottom]` zooms in.
- It is a schematic sketch, not Capture's exact graphics. Use it to judge layout, and use `capture_check_page` for exact answers.

### 34–36. PDF
- **`capture_pdf_environment()`** reports whether PDF export can work and what to install or configure:
  - the Ghostscript location;
  - the printers, with PostScript printers marked;
  - Capture's PDF Tcl packages and procedures;
  - the configured `pdf.export_tcl`.
- **`capture_export_pdf(output_path)`** 🧪 runs the Tcl in `pdf.export_tcl` from the settings.
  - Placeholders: `{output}`, `{ps_printer}`, `{ghostscript}`.
  - Capture's PDF export command differs between builds, so this stays empty until you record it:
    1. In the Command Window, run `SetOptionBool Journaling TRUE`.
    2. Run **File ▸ Export ▸ PDF** once.
    3. Copy the recorded command into the settings.
- **`capture_pdf_to_images(pdf_path, page=1, dpi=200, tiles=2)`** turns any PDF page into images, using pypdfium2:
  - one overview;
  - `tiles × tiles` zoomed tiles with 8% overlap, so pin numbers stay readable.

### 37–40. Templates
Template file format (JSON, coordinates relative to the block origin):
```json
{
  "name": "pullup", "description": "...",
  "params": {"NET": {"default": "SDA"}, "RAIL": {"default": "+3V3"}, "R_VAL": {"default": "4k7"}},
  "parts": [{"id": "R", "lib": "${LIB}", "part": "R", "x": 0, "y": 0, "rotation": 90,
             "ref_prefix": "R", "value": "${R_VAL}"}],
  "pin_labels": [{"part": "R", "pin": "1", "net": "${RAIL}"}, {"part": "R", "pin": "2", "net": "${NET}"}],
  "wires": [[0, 0, 0, 20]], "labels": [{"x": 0, "y": 10, "net": "${NET}"}]
}
```
- **Built-in generic examples**: `voltage_divider`, `pullup`, `rc_lowpass`, `decoupling_x4` and `crystal_load_caps`.
  - They refer to `DISCRETE.OLB` R, C and CRYSTAL by default.
  - Change `LIB` and the part parameters to match your library.
- **Your own templates**: put them in a folder listed in `template_dirs`. A template there with the same name replaces the built-in one.
- **`capture_place_template(name, x, y, params, schematic, page, dry_run=False)`**
  - A dry run returns the absolute plan.
  - A real run places the parts with new references, draws the labels, verifies them, and runs a page check.
  - If any step fails, the parts placed so far are **deleted again**.
- **`capture_template_from_region(name, left, top, right, bottom, ...)`** turns everything fully inside the rectangle into a template:
  - values become `<REF>_VALUE` parameters;
  - net labels become parameters.

  It is saved to `template_save_dir`, by default `%APPDATA%\eda-mcp\orcad-capture-172\templates`, never into this repository.

> **Company templates** contain your company's design know-how. Keep them in a private folder or repository; do not commit them to a public fork of this project.

### 41. `capture_auto_place(spec, schematic="", page="", dry_run=False)` 🧪
```json
{"groups": [
  {"name": "LDO", "zone": "power", "parts": [
     {"lib": "DISCRETE.OLB", "part": "C", "value": "10u", "pins": {"1": "+3V3", "2": "GND"}},
     {"lib": "DISCRETE.OLB", "part": "C", "value": "100n", "pins": {"1": "+3V3", "2": "GND"},
      "near": {"ref": "U1", "side": "above"}}
  ]}],
 "connect": true}
```
- **Zones** come from `layout.zones` in the settings, as fractions of the page. The defaults are:
  - power along the top;
  - connectors on the left;
  - input → processing → output from left to right.
- Each part is placed and measured, including its property text and the room its label stubs will need.
- Parts are then packed in rows with `layout.gap` between them, avoiding everything already on the page.
- `near` places a part next to an existing one. If the requested side has no room, the other sides are tried.
- If a zone is full, an error says so and the parts placed so far are removed.
- Returns the zones, the placed parts and the connections, plus a page check summary.

## Settings file

Create the file with `uv run orcad-capture-172-mcp init-settings`. It is saved at `%APPDATA%\eda-mcp\orcad-capture-172\settings.json`; `ORCAD_CAPTURE_CONFIG` points to another file. Keys left out use the defaults.

| Key | Default | Meaning |
|---|---|---|
| `grid` | `10` | grid in database units (0.1 inch) |
| `units_per_inch` | `100` | database units per inch |
| `page_size` | `1100 × 850` | used when the page size cannot be read |
| `stub_length` | `30` | label stub length |
| `text_metrics` | `char_width 6, height 8` | text size estimate for overlap checks |
| `library_dirs` | `[]` | folders searched for `.olb` files (subfolders included) |
| `cdsroot` | `""` | Cadence folder, found automatically from Capture otherwise |
| `template_dirs` | `[]` | your template folders |
| `template_save_dir` | `""` | where extracted templates go (default: settings folder `\templates`) |
| `layout.zones` | see above | `{name: [left, top, right, bottom]}` as page fractions (replaces the whole default set) |
| `layout.gap` | `80` | space between placed parts |
| `layout.near_depth` | `200` | depth of the band used for `near` |
| `backup.enabled` / `dir` / `keep` | `true` / `""` / `30` | automatic backups; `dir` empty = `mcp_backups` next to the .dsn |
| `responsive_timeout` | `5` | seconds before "Capture is not responding (dialog open?)" |
| `ui.place_part` | `PlacePart {x} {y} {lib} {part} "" FALSE` | Tcl template for placing a part |
| `ui.place_wire` | `PlaceWire {x1} {y1} {x2} {y2}` | Tcl template for a wire |
| `ui.place_net_alias` | `PlaceNetAlias {x} {y} {name}` | Tcl template for a net alias |
| `ui.open_page` | `OPage {schematic} {page}` | Tcl template to open a page (empty: you open pages yourself) |
| `ui.coordinate_scale` | `0.01` | database units → units of the UI commands (inches) |
| `ui.offsets_relative` | `true` | pin offsets from DBO are relative to the part origin |
| `ui.init_commands` | `["SetOptionBool RotateInstPropInContext TRUE"]` | run once per Capture session |
| `pdf.ghostscript` / `ps_printer` / `export_tcl` | `""` | PDF export (see tools 34–35) |

**Adapting the `ui.*` commands to your build**
1. In Capture's Command Window, run `SetOptionBool Journaling TRUE`.
2. Place a part, a wire and a net alias by hand.
3. Look at the recorded Tcl in the journal or the Command Window.
4. If it differs from the defaults, copy the syntax into the settings. Keep the `{x}` and similar placeholders.

## Backups

- **When:** before the first change, the saved `.dsn` is copied to `mcp_backups\<name>.<YYYYmmdd-HHMMSS>.dsn` next to the design. This applies to every `W` tool, including save.
- **Deduplication:** each saved version is copied only once; a new copy is made after the file is saved again.
- **Retention:** the newest `backup.keep` copies (default 30) are kept.
- **What is covered:** the backup is the file on disk. Unsaved changes in Capture's memory are not in it, so save regularly.
- **Restoring:** close the design in Capture, copy the backup over the `.dsn`, and reopen it.

## Security

- **Network:** the bridge listens on **127.0.0.1 only**; other computers cannot connect.
- **Access token:** `install-bridge` writes a random token into the bridge and into `bridge_token.txt` in your settings folder. Requests without it are refused, so other programs on the PC cannot drive Capture through the bridge.
- **Raw Tcl execution** (`capture_exec_tcl`, `capture_describe_object`) is **off by default**.
  - Turn it on with `EDA_MCP_ALLOW_EXEC=1` only when you need it.
  - When on, the assistant can run anything Capture can, with your rights: files, other programs.
- **Read-only mode:** `EDA_MCP_MODE=read` blocks every tool that changes the design.
- **Your data goes to the AI service.** Part lists, netlists, previews and template contents are sent to the AI service your client uses, as part of the conversation. Make sure that is allowed for the designs you open, under your company's policy.

## Limitations

**Verification**
- Everything is tested against a mock of the Capture DBO API and Tcl 8.6, **not yet on a real Capture 17.2**.
- DBO method names that differ between releases are tried in order. Some may still need adjusting for your build.
- The UI-level commands (🧪) are the most likely to need a settings change.

**Environment**
- Windows only, with one Capture instance per bridge port.
- Scripts run on Capture's user-interface thread:
  - while a request runs, Capture is busy;
  - an open modal dialog blocks requests; this is detected before changes, with the `responsive_timeout` setting.
- Capture must have a project open with the design active.

**Drawing**
- Connections are stub + net label only; there is no wire routing between distant pins.
- Moving a part does not drag its wires.
- Deleting parts leaves their wires and labels.
- If a template or auto-layout fails midway, the parts are removed again, but wires and labels drawn before the failure stay. Restore the backup if needed.
- The preview is drawn from the database: symbol graphics are boxes, and the text size is estimated.

**Data**
- Netlists use page-level names; hierarchical port renaming and occurrence data are not resolved.
- Non-ASCII text (e.g. Korean) may come back incorrectly if Capture passes it in the Windows code page.
- Large designs: each request walks the design, so thousands of parts can take several seconds.

## Status and verification

| Area | Implemented | Tested with the mock | Confirmed on real Capture |
|---|---|---|---|
| Reading, netlist, PADS export/compare | ✅ | ✅ | not yet |
| Backups, dry runs, rollback, dialog detection, token, exec switch | ✅ | ✅ | not yet |
| Rotation, mirror, move, pin geometry, bounding boxes | ✅ | ✅ | not yet |
| Placement, wires, aliases, labels, templates, auto layout | ✅ | ✅ | not yet; the UI command syntax may need settings |
| Page check, preview image, PDF → images | ✅ | ✅ | the check itself is pure Python and independent of Capture |
| PDF export through Capture | 🧪 diagnosis + configurable command | partly | not yet |

A step-by-step checklist for trying all of this on a real Capture is in **[manual-test.md](manual-test.md)**. Please report the results.
