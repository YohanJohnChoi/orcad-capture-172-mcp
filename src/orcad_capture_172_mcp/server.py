"""MCP tools for OrCAD Capture, driven through the in-application Tcl bridge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eda_mcp_core import BridgeError, require_exec, require_write, tcl_quote
from eda_mcp_core.formats import pads_ascii
from eda_mcp_core.schematic import templates as tpl
from eda_mcp_core.schematic.checks import check_page
from eda_mcp_core.schematic.model import part_rect_with_text
from eda_mcp_core.server import EXPORT, MUTATING, READ_ONLY, Image, create_server
from eda_mcp_core.tclutil import tcl_list

from . import __version__
from ._edition import PRODUCT, SERVER_NAME
from .session import CaptureSession, postscript_printers

INSTRUCTIONS = f"""\
Controls a running {PRODUCT} session through a Tcl bridge loaded inside Capture.
Start with capture_status. Structured tools work on the design that is active in
Capture's Project Manager. Coordinates are Capture database units: 100 = 1 inch,
default grid 10; tools snap every coordinate to the grid.

Drawing readable schematics - you decide WHAT, the tools decide WHERE:
- Prefer capture_place_template (proven circuit blocks) and capture_auto_place
  (functional groups placed in page zones) over computing coordinates yourself.
- Connect pins with capture_connect_pin_by_label (short stub wire + net alias)
  instead of routing long wires.
- After every change run capture_check_page (numbers) and, when useful,
  capture_render_preview (image). Fix what the report lists, then check again.
- Every tool that changes the design first backs up the saved .dsn.
- Bulk edits and deletions default to dry_run=true: show the plan, then repeat
  with dry_run=false.
Changes reach the .dsn only after capture_save_design.
If a structured tool fails on this Capture build, capture_find_commands helps to
discover the API; capture_exec_tcl (raw Tcl 8.4) is disabled unless the user set
EDA_MCP_ALLOW_EXEC=1.
"""

mcp = create_server(SERVER_NAME, INSTRUCTIONS, __version__)
session = CaptureSession()


def _guarded(action: str) -> dict[str, Any]:
    return session.write_guard(action)


# ================================================================== status ==


@mcp.tool(annotations=READ_ONLY)
def capture_status() -> dict:
    """Check the bridge connection and report the Capture/Tcl versions and active design."""
    try:
        info = session.call("status")
    except BridgeError as exc:
        return {"connected": False, "error": str(exc), "port": session.client.port}
    return {"connected": True, "port": session.client.port, **info}


@mcp.tool(annotations=READ_ONLY)
def capture_get_settings() -> dict:
    """Effective settings (grid, units, UI command syntax, layout zones, backups, paths)
    and the settings file location."""
    return session.settings


# =============================================================== discovery ==


@mcp.tool(annotations=READ_ONLY)
def capture_find_commands(pattern: str = "*Dbo*") -> list[str]:
    """List Tcl commands available inside Capture matching a glob pattern.

    Useful patterns: '*Dbo*', 'DboTclHelper_*', 'Menu*', 'Place*', 'capGet*', 'Get*'.
    """
    return session.client.execute_json(f"::mcpjson::strarr [lsort [info commands {tcl_quote(pattern)}]]")


@mcp.tool(annotations=MUTATING)
def capture_describe_object(tcl_expression: str) -> dict:
    """List the methods of a DBO object, e.g. tcl_expression='GetActivePMDesign'.

    Evaluates Tcl, so it needs EDA_MCP_ALLOW_EXEC=1.
    """
    require_exec("capture_describe_object")
    session.ensure_api()
    return session.client.execute_json(f"::mcpcap::describe [{tcl_expression}]")


@mcp.tool(annotations=MUTATING)
def capture_exec_tcl(script: str, timeout_seconds: float = 120) -> str:
    """Run arbitrary Tcl inside Capture (disabled unless EDA_MCP_ALLOW_EXEC=1).

    Helpers: ::mcpcap::activeDesign, ::mcpcap::schematics, ::mcpcap::pages,
    ::mcpcap::partInsts, ::mcpcap::pins, ::mcpcap::refOf, ::mcpcap::prop,
    ::mcpcap::locate, ::mcpcap::instGeom, ::mcpcap::cstr / ::mcpcap::str, ::mcpjson::*.
    """
    require_exec("capture_exec_tcl")
    session.write_guard("capture_exec_tcl")
    return session.client.execute(script, timeout=timeout_seconds)


# ================================================================== design ==


@mcp.tool(annotations=READ_ONLY)
def capture_list_designs() -> list[str]:
    """List designs (.dsn) currently open in Capture."""
    return session.call("listDesigns")


@mcp.tool(annotations=READ_ONLY)
def capture_list_pages() -> list[dict]:
    """List the schematic folders and their pages in the active design."""
    return session.call("listPages")


@mcp.tool(annotations=READ_ONLY)
def capture_list_parts(schematic: str = "", page: str = "", ref_pattern: str = "") -> list[dict]:
    """List placed parts (ref, value, footprint, source part/library, schematic, page).

    Filters are case-insensitive glob patterns, e.g. ref_pattern='U*'.
    """
    return session.call("listParts", schematic, page, ref_pattern)


@mcp.tool(annotations=READ_ONLY)
def capture_get_part(ref: str) -> dict:
    """Get one part by reference designator: properties and pins with their nets."""
    return session.call("getPart", ref)


@mcp.tool(annotations=MUTATING)
def capture_set_part_property(ref: str, name: str, value: str) -> dict:
    """Set one property on a placed part (e.g. 'Value', 'PCB Footprint', or a user property)."""
    backup = _guarded("capture_set_part_property")
    return {**session.call("setPartProp", ref, name, value), **backup}


@mcp.tool(annotations=MUTATING)
def capture_set_properties(changes: list[dict], dry_run: bool = True) -> dict:
    """Set several properties at once, all or nothing.

    changes: [{"ref": "R1", "name": "Value", "value": "4k7"}, ...]
    With dry_run=true (default) only the old -> new table is returned. If any change
    fails, the ones already applied are restored.
    """
    flat: list[str] = []
    for c in changes:
        flat += [str(c["ref"]), str(c["name"]), str(c["value"])]
    backup = {} if dry_run else _guarded("capture_set_properties")
    return {**session.call_raw("bulkSetProps", tcl_list(flat), "1" if dry_run else "0"), **backup}


@mcp.tool(annotations=MUTATING)
def capture_delete_parts(refs: list[str], dry_run: bool = True) -> dict:
    """Delete placed parts. dry_run=true (default) lists what would be deleted.

    All references are checked before anything is deleted. Deletions cannot be
    undone through the API: the .dsn backup is the way back.
    """
    index = {e["ref"].upper(): e for e in session.call("index")}
    missing = [r for r in refs if r.upper() not in index]
    if missing:
        raise ValueError("not found (nothing deleted): " + ", ".join(missing))
    targets = [index[r.upper()] for r in refs]
    if dry_run:
        return {"dry_run": True, "would_delete": targets}
    backup = _guarded("capture_delete_parts")
    return {"dry_run": False, "deleted": session.delete([t["ref"] for t in targets]), **backup}


@mcp.tool(annotations=READ_ONLY)
def capture_list_nets(pattern: str = "") -> list[str]:
    """List net names used on schematic pages (optional glob filter)."""
    return session.call("listNets", pattern)


@mcp.tool(annotations=READ_ONLY)
def capture_get_netlist() -> dict:
    """Pin-level connectivity of the active design: {net: ["U1.1", ...]}.

    Built from page nets; nets with the same name are merged (as aliases and
    off-page connectors do). Hierarchical port renaming is not resolved.
    """
    return session.call("netlist")


@mcp.tool(annotations=MUTATING)
def capture_save_design() -> dict:
    """Save the active design to disk (the previously saved file is backed up first)."""
    backup = _guarded("capture_save_design")
    return {**session.call("saveDesign"), **backup}


@mcp.tool(annotations=MUTATING)
def capture_run_menu(menu_path: str) -> str:
    """Run a Capture menu command by path, e.g. 'File::Save' or 'Edit::Select All'.

    Commands that open a dialog wait for the user; the call may time out meanwhile.
    """
    _guarded("capture_run_menu")
    return session.client.execute(f"Menu {tcl_quote(menu_path)}")


# ================================================================ backups ==


@mcp.tool(annotations=EXPORT)
def capture_backup_design() -> dict:
    """Back up the saved .dsn now (also done automatically before every change)."""
    dsn = session.design_path()
    if not dsn:
        raise RuntimeError("no active design")
    return session.backups.backup(dsn, session.settings, force=True)


@mcp.tool(annotations=READ_ONLY)
def capture_list_backups() -> list[dict]:
    """List backups of the active design, newest first. To restore one, close the design
    in Capture and copy the backup over the .dsn."""
    return session.backups.list(session.design_path(), session.settings)


# ============================================================== placement ==


@mcp.tool(annotations=MUTATING)
def capture_open_page(schematic: str, page: str) -> dict:
    """Open a schematic page in Capture's editor (placement commands act on the open page)."""
    require_write("capture_open_page")
    session.open_page(schematic, page)
    return {"opened": f"{schematic}/{page}"}


@mcp.tool(annotations=MUTATING)
def capture_place_part(
    lib: str, part: str, x: float, y: float, rotation: int = 0, mirror: bool = False,
    reference: str = "", value: str = "", properties: dict[str, str] | None = None,
    schematic: str = "", page: str = "",
) -> dict:
    """Place a library part and return its new reference, so it can be edited by name at once.

    lib: library file name (searched in settings.library_dirs and Capture's library
    folder) or full path; part: part name in that library. x/y in database units
    (snapped to the grid); rotation 0/90/180/270. reference: omit to get the next free
    number (R7, C12, ...). schematic/page: opened first when given, otherwise the page
    currently open in Capture is used.
    """
    backup = _guarded("capture_place_part")
    if schematic and page:
        session.open_page(schematic, page)
    return {**session.place_part(lib, part, x, y, rotation, mirror, reference, "", value, properties), **backup}


@mcp.tool(annotations=MUTATING)
def capture_rotate_part(ref: str, rotation: int) -> dict:
    """Set a part's rotation to 0, 90, 180 or 270 degrees (property text rotates with it)."""
    if int(rotation) % 360 not in (0, 90, 180, 270):
        raise ValueError("rotation must be 0, 90, 180 or 270")
    backup = _guarded("capture_rotate_part")
    return {"part": session.call("setRotation", ref, int(rotation) % 360), **backup}


@mcp.tool(annotations=MUTATING)
def capture_mirror_part(ref: str, mirror: bool = True) -> dict:
    """Mirror (or un-mirror) a part."""
    backup = _guarded("capture_mirror_part")
    return {"part": session.call("setMirror", ref, 1 if mirror else 0), **backup}


@mcp.tool(annotations=MUTATING)
def capture_move_part(ref: str, x: float, y: float) -> dict:
    """Move a part's origin to (x, y) in database units (snapped to the grid).
    Wires attached to its pins are not dragged along."""
    backup = _guarded("capture_move_part")
    return {"part": session.call("moveInst", ref, session.snap(x), session.snap(y)), **backup}


@mcp.tool(annotations=MUTATING)
def capture_place_wire(x1: float, y1: float, x2: float, y2: float, schematic: str = "", page: str = "") -> dict:
    """Draw a wire between two points (snapped to the grid) on the open page."""
    backup = _guarded("capture_place_wire")
    if schematic and page:
        session.open_page(schematic, page)
    pts = [session.snap(v) for v in (x1, y1, x2, y2)]
    session.ui("place_wire", x1=pts[0], y1=pts[1], x2=pts[2], y2=pts[3])
    return {"wire": pts, **backup}


@mcp.tool(annotations=MUTATING)
def capture_place_net_alias(x: float, y: float, name: str, schematic: str = "", page: str = "") -> dict:
    """Place a net alias (net label) on the wire passing through (x, y) on the open page."""
    backup = _guarded("capture_place_net_alias")
    if schematic and page:
        session.open_page(schematic, page)
    session.ui("place_net_alias", x=x, y=y, name=name)
    return {"alias": name, "at": [x, y], **backup}


@mcp.tool(annotations=MUTATING)
def capture_connect_pin_by_label(ref: str, pin: str, net: str, stub_length: float = 0) -> dict:
    """Connect a pin to a net with a short stub wire plus a net alias.

    The stub leaves the pin in the pin's own direction (left/right/up/down,
    rotation and mirroring included); no wire routing is attempted. pin: number
    or name. stub_length: database units (default from settings, 30 = 0.3 inch).
    Returns verified=true when the wire and alias were read back from the page.
    """
    backup = _guarded("capture_connect_pin_by_label")
    return {**session.connect_pin_by_label(ref, pin, net, stub_length or None), **backup}


@mcp.tool(annotations=READ_ONLY)
def capture_get_pin_geometry(ref: str) -> dict:
    """Absolute pin coordinates of a part and the direction each pin points
    (rotation and mirroring included)."""
    from eda_mcp_core.schematic.model import pin_direction

    g = session.call("partGeometry", ref)
    part = g["part"]
    return {
        "ref": part["ref"], "schematic": g["schematic"], "page": g["page"],
        "origin": [part["x"], part["y"]], "rotation": part["rotation"], "mirror": part["mirror"],
        "pins": [{"number": p["number"], "name": p["name"], "x": p["x"], "y": p["y"],
                  "direction": pin_direction(p, part), "net": p["net"], "hidden": p["hidden"]}
                 for p in part["pins"]],
        "warnings": g.get("warnings", []),
    }


@mcp.tool(annotations=READ_ONLY)
def capture_get_part_bbox(ref: str) -> dict:
    """Bounding box of a part body and of the body plus its visible property text
    ([left, top, right, bottom], database units)."""
    g = session.call("partGeometry", ref)
    part = g["part"]
    return {"ref": part["ref"], "body": part["bbox"],
            "with_text": [round(v, 2) for v in part_rect_with_text(part, session.metrics())],
            "props": part["props"], "warnings": g.get("warnings", [])}


# ========================================================= checks / visual ==


@mcp.tool(annotations=READ_ONLY)
def capture_get_page_geometry(schematic: str = "", page: str = "") -> dict:
    """Raw geometry of a page: parts (bbox, pins, property text), wires, aliases, symbols."""
    sch, pg = session.resolve_page(schematic, page)
    return session.page_geometry(sch, pg)


def _check(sch: str, pg: str) -> tuple[dict, dict]:
    geom = session.page_geometry(sch, pg)
    report = check_page(geom, grid=session.grid(), metrics=session.metrics())
    report["page"] = f"{sch}/{pg}"
    if geom.get("warnings"):
        report["warnings"] = geom["warnings"]
    return geom, report


@mcp.tool(annotations=READ_ONLY)
def capture_check_page(schematic: str = "", page: str = "", max_issues: int = 200) -> dict:
    """Check a page and return numbers: part/text overlaps, off-grid objects, wire
    crossings, unconnected pins (NC excluded), dangling wire ends, different aliases
    on one connected net, objects outside the page. ok=true means no issue."""
    sch, pg = session.resolve_page(schematic, page)
    _, report = _check(sch, pg)
    report["issues"] = report["issues"][:max_issues]
    return report


@mcp.tool(annotations=READ_ONLY, structured_output=False)
def capture_render_preview(
    schematic: str = "", page: str = "", region: list[float] | None = None,
    highlight: bool = True, max_px: int = 1600,
) -> list:
    """Preview image of a page drawn from the database (no Ghostscript needed).

    Parts are drawn as boxes with pins, wires (green), aliases (brown) and property
    text; check_page issues are circled in red and numbered when highlight=true.
    region: [left, top, right, bottom] in database units to zoom in.
    Use it for a qualitative look; use capture_check_page for exact answers.
    """
    from eda_mcp_core.schematic.render import render_png

    sch, pg = session.resolve_page(schematic, page)
    geom, report = _check(sch, pg)
    png, info = render_png(geom, report["issues"] if highlight else (), region, max_px=max_px,
                           grid=session.grid(), metrics=session.metrics())
    legend = [f"{i}. {it['type']}: {it['message']}" for i, it in enumerate(report["issues"] if highlight else [], 1)]
    text = {"page": f"{sch}/{pg}", **info, "summary": report["summary"], "issues": legend[:100]}
    return [Image(data=png, format="png"), json.dumps(text, ensure_ascii=False)]


# ======================================================= templates/layout ==


@mcp.tool(annotations=READ_ONLY)
def capture_list_templates() -> list[dict]:
    """List circuit-block templates (built-in generic examples plus the folders in
    settings.template_dirs / template_save_dir) with their parameters."""
    return tpl.list_templates(session.template_dirs())


@mcp.tool(annotations=READ_ONLY)
def capture_get_template(name: str) -> dict:
    """Show a template's full definition (parts, relative coordinates, connections, parameters)."""
    return tpl.load_template(name, session.template_dirs())


@mcp.tool(annotations=MUTATING)
def capture_place_template(
    name: str, x: float, y: float, params: dict[str, Any] | None = None,
    schematic: str = "", page: str = "", dry_run: bool = False,
) -> dict:
    """Place a template block with its origin at (x, y): parts, wires, aliases and
    pin labels, with net names and values from params (e.g. {"VIN": "+5V"}).
    New references are numbered automatically. On failure the parts already placed
    are deleted again. dry_run=true returns the absolute plan without changing anything.
    """
    if dry_run:
        return session.place_template(name, x, y, params, dry_run=True)
    backup = _guarded("capture_place_template")
    if schematic and page:
        session.open_page(schematic, page)
    result = session.place_template(name, x, y, params)
    sch, pg = session.resolve_page(schematic, page)
    _, report = _check(sch, pg)
    return {**result, "check_summary": report["summary"], **backup}


@mcp.tool(annotations=EXPORT)
def capture_template_from_region(
    name: str, left: float, top: float, right: float, bottom: float,
    schematic: str = "", page: str = "", description: str = "", save: bool = True,
) -> dict:
    """Turn a proven area of a page into a template: every part, wire and alias fully
    inside the rectangle, with coordinates relative to its top-left corner. Values and
    alias names become parameters. Saved to settings.template_save_dir (or the user
    settings folder) - never into this repository."""
    from .settings import template_save_dir

    sch, pg = session.resolve_page(schematic, page)
    geom = session.page_geometry(sch, pg)
    t = tpl.from_page_region(geom, (left, top, right, bottom), name, description)
    out: dict[str, Any] = {"template": t}
    if save:
        out["saved_to"] = str(tpl.save_template(t, template_save_dir(session.settings)))
    return out


@mcp.tool(annotations=MUTATING)
def capture_auto_place(spec: dict[str, Any], schematic: str = "", page: str = "", dry_run: bool = False) -> dict:
    """Place functional groups of parts into page zones without collisions, then
    connect their pins by label.

    spec = {"groups": [{"name": "LDO", "zone": "power", "parts": [
               {"lib": "DISCRETE.OLB", "part": "C", "value": "10u",
                "pins": {"1": "+3V3", "2": "GND"},
                "near": {"ref": "U1", "side": "above"}}   # optional
            ]}], "connect": true}
    Zones come from settings.layout.zones (default: power on top, connectors at the
    left, then input -> processing -> output, left to right). Parts are packed row by
    row with settings.layout.gap between them. On failure the placed parts are
    deleted again. dry_run=true shows the zones and groups only.
    """
    if dry_run:
        return session.auto_place(spec, schematic, page, dry_run=True)
    backup = _guarded("capture_auto_place")
    result = session.auto_place(spec, schematic, page, dry_run=False)
    sch, pg = result["page"].split("/", 1)
    _, report = _check(sch, pg)
    return {**result, "check_summary": report["summary"], **backup}


# ==================================================================== pdf ==


@mcp.tool(annotations=READ_ONLY)
def capture_pdf_environment() -> dict:
    """Diagnose PDF export: Ghostscript, PostScript printers, Capture's PDF Tcl
    packages/procedures, and the configured export command."""
    gs = session.find_ghostscript()
    printers = postscript_printers()
    try:
        capture_side = session.call("pdfInfo")
    except BridgeError as exc:
        capture_side = {"error": str(exc)}
    cfg = session.settings.get("pdf") or {}
    ready = bool(gs and any(p["postscript"] for p in printers) and cfg.get("export_tcl"))
    advice = []
    if not gs:
        advice.append("Install Ghostscript (AGPL, separate download) or set settings.pdf.ghostscript.")
    if not any(p["postscript"] for p in printers):
        advice.append("Install a PostScript printer driver (Capture ships one, e.g. ORCADPS) and set settings.pdf.ps_printer.")
    if not cfg.get("export_tcl"):
        advice.append("Set settings.pdf.export_tcl to the Tcl your Capture build records for File > Export > PDF "
                      "(turn on journaling: SetOptionBool Journaling TRUE, export once, copy the command).")
    if not ready:
        advice.append("Until then use capture_render_preview for visual checks.")
    return {"ready": ready, "ghostscript": gs, "printers": printers, "capture": capture_side,
            "configured_export_tcl": cfg.get("export_tcl", ""), "advice": advice}


@mcp.tool(annotations=EXPORT)
def capture_export_pdf(output_path: str, timeout_seconds: float = 300) -> dict:
    """Export the design to PDF with Capture's own exporter, using settings.pdf.export_tcl
    (placeholders {output} {ps_printer} {ghostscript}). Experimental: run
    capture_pdf_environment first. Then capture_pdf_to_images to look at it."""
    cfg = session.settings.get("pdf") or {}
    template = (cfg.get("export_tcl") or "").strip()
    if not template:
        raise RuntimeError("settings.pdf.export_tcl is not set; run capture_pdf_environment for instructions. "
                           "capture_render_preview works without any PDF setup.")
    out = Path(output_path).resolve()
    script = template.format(output=tcl_quote(out.as_posix()), ps_printer=tcl_quote(cfg.get("ps_printer", "")),
                             ghostscript=tcl_quote(session.find_ghostscript() or ""))
    session.ensure_api()
    result = session.client.execute(script, timeout=timeout_seconds)
    if not out.is_file():
        raise RuntimeError(f"export command ran (result: {result!r}) but {out} was not created")
    return {"pdf": str(out), "size": out.stat().st_size, "result": result}


@mcp.tool(annotations=READ_ONLY, structured_output=False)
def capture_pdf_to_images(pdf_path: str, page: int = 1, dpi: int = 200, tiles: int = 2) -> list:
    """Render one PDF page as images: an overview plus tiles x tiles zoomed tiles
    (tiles 1-4) so small text and pin numbers stay readable. Uses pypdfium2."""
    from eda_mcp_core.schematic.pdfimages import pdf_to_images

    images, info = pdf_to_images(pdf_path, page_number=page, dpi=dpi, tiles=tiles)
    return [Image(data=b, format="png") for b in images] + [json.dumps(info)]


# ============================================================= export/eco ==


def _design_from_capture() -> pads_ascii.Design:
    parts = session.call("listParts", "", "", "")
    nets = session.call("netlist")
    design = pads_ascii.Design(format="capture")
    for p in parts:
        if p["ref"]:
            # PADS tokens are whitespace separated: normalise the same way for export and compare.
            ptype = "_".join((p["value"] or p["source_part"] or "UNKNOWN").split())
            decal = "_".join(p["footprint"].split()) or None
            design.parts[p["ref"]] = pads_ascii.Part(p["ref"], ptype, decal)
    design.nets = nets
    return design


@mcp.tool(annotations=EXPORT)
def capture_export_pads_netlist(output_path: str) -> dict:
    """Write the active design as a PADS-PCB netlist (part type = Value, decal = PCB Footprint)."""
    design = _design_from_capture()
    text = pads_ascii.write_netlist({r: (p.part_type, p.decal) for r, p in design.parts.items()}, design.nets)
    path = Path(output_path)
    path.write_text(text, encoding="utf-8")
    return {"path": str(path.resolve()), **design.summary()}


@mcp.tool(annotations=READ_ONLY)
def capture_compare_with_pads(pads_file: str) -> dict:
    """Compare the active schematic with a PADS netlist or PADS Layout ASCII (.asc) file.

    'a' is the schematic, 'b' is the PADS file.
    """
    return pads_ascii.diff_designs(_design_from_capture(), pads_ascii.parse_file(pads_file))
