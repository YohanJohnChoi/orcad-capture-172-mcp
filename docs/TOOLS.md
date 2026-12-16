# Tool reference: OrCAD Capture 17.2 MCP server

**English** | [한국어](TOOLS.ko.md)

Your AI assistant chooses and calls these tools for you; you just ask in plain language.
This page shows exactly what is possible, so you know what to ask for and what to expect.

- **Mode**: `R` works in read-only mode (`EDA_MCP_MODE=read`); `W` needs write mode (the default).
- **Changes design**: the tool changes the design in Capture's memory. Changes reach the `.dsn` file only after `capture_save_design`.
- All structured tools work on the **active design**, the one selected in Capture's Project Manager.

## At a glance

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
| 11 | `capture_set_part_property` | Set a part property | W | yes |
| 12 | `capture_save_design` | Save the active design | W | writes .dsn |
| 13 | `capture_run_menu` | Run a Capture menu command | W | possibly |
| 14 | `capture_describe_object` | List methods of a DBO object | W | possibly (evaluates Tcl) |
| 15 | `capture_exec_tcl` | Run any Tcl script inside Capture | W | possibly |

## What you can and cannot do

| Task | Supported? | How |
|---|---|---|
| Browse pages, parts, properties, pins, nets | ✅ | tools 2–7 |
| Find parts by reference / page (wildcards `U*`, `*PWR*`) | ✅ | `capture_list_parts` |
| BOM-style listing (ref, value, footprint) | ✅ | `capture_list_parts`; the assistant can group it into a BOM |
| Check for missing footprints / values | ✅ | `capture_list_parts` + the assistant's analysis |
| Edit Value, PCB Footprint, user properties | ✅ | `capture_set_part_property` |
| Save | ✅ | `capture_save_design` |
| Netlist for PADS, schematic-vs-board comparison | ✅ | tools 8–9 |
| Annotate, DRC, BOM report, Allegro/other netlists | ⚠️ through Capture's own commands | `capture_run_menu` / `capture_exec_tcl`. Dialogs need a person to click. |
| Place parts, wires, net aliases; delete objects | ⚠️ advanced | `capture_exec_tcl` with Capture's Tcl commands (discover them with `capture_find_commands`) |
| Edit library parts (.olb) | ⚠️ advanced | `capture_exec_tcl` only; not covered by structured tools |
| Open / create / close projects | ⚠️ advanced | `capture_run_menu` / `capture_exec_tcl` |
| Hierarchical occurrence properties | ❌ | not handled; instance properties only |
| Capture CIS database (part manager, CIS queries) | ❌ | not supported |
| PSpice simulation | ❌ | not supported |
| PCB layout (Allegro / OrCAD PCB Editor) | ❌ | separate tool, not covered here |
| Several Capture windows at once | ❌ | one bridge per port; the first Capture window owns it |
| Remote PC / network access | ❌ | by design, localhost only |

## Tool details

### 1. `capture_status`
Checks the connection without failing.

- **Parameters**: none
- **Returns**: `connected`, `port`, and when connected `api_version`, `tcl_version`, `executable`, `active_design` (full path of the .dsn). When not connected: `error`.
- **Ask**: "Is Capture connected?"

### 2. `capture_list_designs`
- **Parameters**: none
- **Returns**: list of design paths.
- **Limitation**: if this Capture build does not allow iterating the session's designs, only the active design is returned.

### 3. `capture_list_pages`
- **Parameters**: none
- **Returns**: `[{schematic, pages: [...]}]` for every schematic folder, including hierarchical child schematics.

### 4. `capture_list_parts`
| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `schematic` | text | `""` (all) | schematic folder name, wildcards allowed |
| `page` | text | `""` (all) | page name, wildcards allowed |
| `ref_pattern` | text | `""` (all) | reference pattern, e.g. `U*`, `R1?` |

Filters ignore upper/lower case.
- **Returns**: per part `ref`, `value`, `footprint`, `source_part`, `source_lib`, `schematic`, `page`.
- **Limitations**:
  - Multi-section parts (U1A, U1B) appear once per placed section.
  - A hierarchical block used several times lists its parts once, as drawn (occurrences are not expanded).
  - There is no paging: very large designs (thousands of parts) take longer.

### 5. `capture_get_part`
| Parameter | Type | Meaning |
|---|---|---|
| `ref` | text | reference designator, case-insensitive (e.g. `u5`) |

- **Returns**: `part` (as above), `properties` (all effective properties shown by Capture, name → value), `pins` (`number`, `name`, `net`).
- **Limitations**:
  - The first part with this reference is returned.
  - Pins that are not connected have an empty `net`.
  - Hidden power pins only show a net if Capture assigns one at page level.

### 6. `capture_list_nets`
| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `pattern` | text | `""` | net name filter, e.g. `*CLK*` |

- **Returns**: sorted, unique net names found on schematic pages.

### 7. `capture_get_netlist`
- **Parameters**: none
- **Returns**: `{ "GND": ["U1.7", "C3.2", ...], ... }`
- **Limitations**:
  - Built from **page-level net names**. Nets with the same name are merged, which matches how aliases, global power symbols and off-page connectors behave.
  - Renaming through **hierarchical ports is not resolved**.
  - It is not a substitute for Capture's official netlister when you send boards to production. Use it for review and comparison.

### 8. `capture_export_pads_netlist`
| Parameter | Type | Meaning |
|---|---|---|
| `output_path` | text | file to write, e.g. `C:\work\board.net` (overwritten if it exists) |

- **Writes**: a `*PADS-PCB*` netlist.
  - Part type = **Value** (falls back to the source part name); spaces become `_`.
  - Decal = **PCB Footprint**.
  - Connectivity comes from tool 7.
- **Returns**: path and counts.
- **Limitations**: the same as `capture_get_netlist`. Part types are derived from the Value, so check them against your PADS library before an ECO import.

### 9. `capture_compare_with_pads`
| Parameter | Type | Meaning |
|---|---|---|
| `pads_file` | text | PADS netlist (`*PADS-PCB*`) or PADS Layout ASCII export (`.asc`) |

- **Returns**: the differences, where `a` = schematic and `b` = PADS file:
  - parts only in one side, part type changes
  - nets only in one side
  - pins only in one side, pins on a different net
- **Limitation**: the comparison is by name. A renamed net shows up as one net removed and one added.

### 10. `capture_find_commands`
| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `pattern` | text | `*Dbo*` | Tcl glob, e.g. `Menu*`, `Place*`, `DboTclHelper_*`, `capGet*` |

- **Returns**: matching command names. The assistant uses this to discover the API of your exact Capture build.

### 11. `capture_set_part_property` (W)
| Parameter | Type | Meaning |
|---|---|---|
| `ref` | text | reference designator |
| `name` | text | property name, e.g. `Value`, `PCB Footprint`, `Tolerance` |
| `value` | text | new value |

- **Returns**: the value read back from Capture.
- **Limitations**:
  - Sets the **instance** property of the first matching part.
  - Read-only properties such as `Part Reference` on some builds are refused by Capture.
  - Not saved until tool 12. Undo (Ctrl+Z) may not cover changes made through the API, so save a backup first.

### 12. `capture_save_design` (W)
- **Parameters**: none
- **Returns**: `saved` and `method` (`dbo` = API save, `menu` = fallback through `File::Save`).

### 13. `capture_run_menu` (W)
| Parameter | Type | Meaning |
|---|---|---|
| `menu_path` | text | menu path as Capture records it, e.g. `File::Save`, `Edit::Select All` |

- **Limitations**:
  - Menu paths depend on the Capture version and UI language; English UI names are expected.
  - Commands that open a dialog wait until someone closes it, so the call may time out.

### 14. `capture_describe_object` (W)
| Parameter | Type | Meaning |
|---|---|---|
| `tcl_expression` | text | Tcl that returns a DBO object, e.g. `GetActivePMDesign` |

- **Returns**: the object's method names, parsed from SWIG's error message, plus the raw message.
- Needs write mode because the expression is executed.

### 15. `capture_exec_tcl` (W)
| Parameter | Type | Default | Meaning |
|---|---|---|---|
| `script` | text | | Tcl code, run at global level inside Capture |
| `timeout_seconds` | number | 120 | how long to wait |

- **Returns**: the script's result as text.
- **Helpers available to scripts**:
  - `::mcpcap::activeDesign`, `::mcpcap::schematics`, `::mcpcap::pages`, `::mcpcap::partInsts`, `::mcpcap::pins`
  - `::mcpcap::refOf`, `::mcpcap::prop`, `::mcpcap::cstr` / `::mcpcap::str` (CString helpers)
  - `::mcpjson::*` (build JSON)
- **Limitations**:
  - Capture 17.2 embeds **Tcl 8.4**: no `dict`, no `{*}`, no `lmap`.
  - Output of `puts` appears in Capture's Command Window, not in the result.
  - A script that runs past the timeout keeps running in Capture; only its result is lost.

## Limitations

**Verification**
- Tested against a mock of the DBO API, **not yet on a real Capture 17.2**.
- DBO method names that differ between releases are tried in order (e.g. `GetReferenceDesignator` → `GetReference`). Some may still need adjusting for your build.

**Environment**
- Windows only (Capture is Windows-only).
- One Capture instance per bridge port.
- The bridge only accepts connections from the same PC.
- Scripts run on Capture's user-interface thread, one at a time:
  - while a request runs, Capture is busy;
  - an open modal dialog blocks requests until it is closed.
- Capture must have a project open with the design active for all design tools.

**Data**
- Netlists use page-level names; hierarchical port renaming and occurrence data are not resolved.
- Text encoding: non-ASCII text (e.g. Korean) may come back incorrectly if Capture passes it in the Windows code page.
- Large designs: each request walks the design, so thousands of parts can take several seconds.

**Safety**
- `EDA_MCP_MODE=read` blocks tools 11–15.
- In write mode the assistant can run any Tcl inside Capture, with the same rights as you. Review what it proposes for important designs and keep backups.
