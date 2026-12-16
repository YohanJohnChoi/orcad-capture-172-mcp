# What this server cannot do

**English** | [한국어](LIMITATIONS.ko.md)

These are things users often expect from an AI working in OrCAD Capture 17.2, but which this server **does not support**.
If you ask for one of them, the assistant cannot do it with these tools.
For everything that *is* supported, see [TOOLS.md](TOOLS.md).

## Environment

| You might expect | Reality |
|---|---|
| Working on a `.dsn` file without Capture running | **Not possible.** Capture must be running, with the project open and the design active. The server edits the design open in Capture, not the file. |
| Undoing the assistant's changes with Ctrl+Z | **Not guaranteed.** Changes made through the API may not appear in Capture's undo history. Use the automatic backups instead. They contain the last *saved* file only. |
| Other OrCAD versions (16.3, 17.4, 22.x, 23.x / OrCAD X) | **Not supported.** This repository targets Capture 17.2 only; for 16.6 use [orcad-capture-166-mcp](https://github.com/YohanJohnChoi/orcad-capture-166-mcp). |
| macOS / Linux, or controlling Capture on another PC | **Not possible.** Windows only, same PC only. |
| Working on several open designs or Capture windows at once | **Not possible.** Only the active design of the first Capture window is used. |
| Several AI apps driving Capture at the same time | **Not supported.** Capture handles one request at a time. |

## Drawing

| You might expect | Reality |
|---|---|
| "Connect U1 pin 3 to U2 pin 5 with a wire" (wire routing) | **Not supported.** Pins are connected with short stubs and net labels only. |
| Placing power / ground symbols (VCC, GND) | **Not supported.** A net label with the same name is used instead. |
| Placing no-connect (X) markers on unused pins | **Not supported.** Existing markers are read, but none are placed. |
| Buses, hierarchical blocks, hierarchical ports, off-page connectors | **Not supported.** |
| Placing a specific section of a multi-section part (e.g. U1B of U1) | **Not supported.** The default section is placed with a new reference. |
| Moving property text (reference, value) to fix overlaps | **Not supported.** Only the whole part can be moved. |
| Wires following a part when it is moved | **Not supported.** Attached wires stay where they were. |
| Deleting wires or net labels, renaming a net | **Not supported.** Only parts can be deleted. |
| Creating pages, projects or designs; changing page size; editing the title block | **Not supported.** Existing pages only. |
| Adding text notes or graphics (lines, boxes) | **Not supported.** |
| "Do this to the parts I selected" | **Not possible.** The server cannot see Capture's selection. Name the parts or give an area in coordinates. |

## Checking and output

| You might expect | Reality |
|---|---|
| An electrical rule check (ERC / DRC: output conflicts, unconnected power pins, ...) | **Not supported.** `capture_check_page` checks the **drawing** (overlaps, grid, crossings, unconnected pins), not electrical rules. Run Capture's own Design Rules Check yourself. |
| A netlist for production (Allegro or any other format) | **Not supported.** The netlist tools are for review: page-level names, without resolving hierarchical ports. Use Capture's own netlister for production. |
| Applying ECO changes back into the schematic automatically | **Not supported.** `capture_compare_with_pads` lists the differences; applying them is up to you. |
| Checking that footprints exist in the PCB library | **Not supported.** Only empty footprints can be found. |
| Print-quality images of the schematic without extra software | **Not possible.** The built-in preview draws parts as boxes. Real graphics need Capture's PDF export, which is experimental and needs Ghostscript. |

## Libraries and other tools

| You might expect | Reality |
|---|---|
| Creating or editing part symbols (.olb), e.g. from a datasheet | **Not supported.** |
| Capture CIS database queries, PSpice simulation | **Not supported.** |
| PCB layout, or cross-probing to Allegro / OrCAD PCB Editor | **Not supported.** |
| Hierarchical occurrence properties | **Not supported.** Instance properties only. |

---
Some features are not yet confirmed on a real Capture 17.2 and may also turn out not to work. Those are marked 🧪 in [TOOLS.md](TOOLS.md).
