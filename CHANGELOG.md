# Changelog

## 0.2.0

Drawing, checking and safety features, implemented for OrCAD Capture 17.2.

### Safety
- Automatic `.dsn` backup before every change (`mcp_backups\`, keeps 30; `capture_backup_design`, `capture_list_backups`).
- Bulk property changes are all or nothing, with rollback (`capture_set_properties`); bulk edits and deletion default to dry run.
- Modal dialogs are detected before a change is attempted ("Capture is not responding").
- The bridge requires a random access token, created by `install-bridge`.
- Raw Tcl (`capture_exec_tcl`, `capture_describe_object`) is disabled unless `EDA_MCP_ALLOW_EXEC=1`.
- Error messages now reach the assistant with MCP SDK 2.x; before, it saw only "Error executing tool".

### Placement
- New tools: `capture_place_part` (returns the reference), `capture_rotate_part`, `capture_mirror_part`, `capture_move_part`, `capture_place_wire`, `capture_place_net_alias`, `capture_open_page`.
- `capture_connect_pin_by_label` draws a stub and alias in the pin's direction and verifies them.
- Pin geometry and bounding boxes: `capture_get_pin_geometry`, `capture_get_part_bbox`.
- Every coordinate is snapped to the grid, and property text rotates with the part (`RotateInstPropInContext`).

### Templates and layout
- JSON circuit-block templates with parameters, and 5 generic built-ins: `capture_list_templates`, `capture_get_template`.
- `capture_place_template` places a block and rolls back on failure.
- `capture_template_from_region` saves part of a page as a template.
- `capture_auto_place`: page zones, collision-free row packing that includes room for the label stubs, `near` placement, rollback.

### Checks and visual feedback
- `capture_get_page_geometry`.
- `capture_check_page`: 8 issue types.
- `capture_render_preview`: PNG drawn from the database, with issues marked.
- `capture_pdf_environment`, `capture_export_pdf` (experimental, configurable command), `capture_pdf_to_images` (pypdfium2; overview plus tiles).

### Other
- Settings file (`init-settings`, `paths`), with configurable UI command syntax for different Capture builds.
- `delete_parts`.
- Docs: manual test checklist, updated tool reference, security notes, and a list of what the server cannot do (`docs/LIMITATIONS.md`).

**Upgrade note:** run `install-bridge` again and restart Capture, so that the bridge gets its access token.

## 0.1.0

First release: reading designs, parts, pins and nets; property edits; save; PADS netlist export and compare; menu and Tcl execution.
