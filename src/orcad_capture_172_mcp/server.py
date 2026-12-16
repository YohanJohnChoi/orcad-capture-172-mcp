"""MCP tools for OrCAD Capture, driven through the in-application Tcl bridge."""

from __future__ import annotations

import hashlib
import os
from importlib import resources
from pathlib import Path
from typing import Any

from eda_mcp_core import BridgeError, TclBridgeClient, require_write, tcl_quote
from eda_mcp_core.config import configure_logging
from eda_mcp_core.formats import pads_ascii
from eda_mcp_core.server import EXPORT, MUTATING, READ_ONLY, create_server

from . import __version__
from ._edition import DEFAULT_PORT, PRODUCT, SERVER_NAME

log = configure_logging(SERVER_NAME)

INSTRUCTIONS = f"""\
Controls a running {PRODUCT} session through a Tcl bridge loaded inside Capture.
Start with capture_status. Structured tools (list_parts, get_part, get_netlist, ...)
work on the design that is active in Capture's Project Manager.
When a structured tool is missing or fails on this Capture build, use
capture_find_commands and capture_describe_object to discover the DBO API, then
capture_exec_tcl to run Tcl directly (Tcl 8.4: no dict, no {{*}}).
Changes are not written to disk until capture_save_design is called.
"""

mcp = create_server(SERVER_NAME, INSTRUCTIONS, __version__)


def _api_script() -> tuple[str, str]:
    text = resources.files(__package__).joinpath("tcl/capture_api.tcl").read_text(encoding="utf-8")
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    version = f"{__version__}-{digest}"
    return text.replace("@API_VERSION@", version), version


class CaptureSession:
    def __init__(self) -> None:
        port = int(os.environ.get("ORCAD_CAPTURE_BRIDGE_PORT", DEFAULT_PORT))
        self.client = TclBridgeClient(
            port=port,
            token=os.environ.get("EDA_MCP_BRIDGE_TOKEN"),
            timeout=float(os.environ.get("ORCAD_CAPTURE_TIMEOUT", "120")),
        )
        self.api_script, self.api_version = _api_script()

    def ensure_api(self) -> None:
        loaded = self.client.execute(
            'if {[info commands ::mcpcap::version] ne ""} {::mcpcap::version} else {return ""}'
        )
        if loaded != self.api_version:
            log.info("loading capture_api.tcl %s into Capture", self.api_version)
            self.client.execute(self.api_script)

    def call(self, proc: str, *args: Any) -> Any:
        self.ensure_api()
        script = " ".join([f"::mcpcap::{proc}"] + [tcl_quote(a) for a in args])
        return self.client.execute_json(script)


session = CaptureSession()


# ------------------------------------------------------------------ status --


@mcp.tool(annotations=READ_ONLY)
def capture_status() -> dict:
    """Check the bridge connection and report the Capture/Tcl versions and active design."""
    try:
        info = session.call("status")
    except BridgeError as exc:
        return {"connected": False, "error": str(exc), "port": session.client.port}
    return {"connected": True, "port": session.client.port, **info}


# --------------------------------------------------------------- discovery --


@mcp.tool(annotations=READ_ONLY)
def capture_find_commands(pattern: str = "*Dbo*") -> list[str]:
    """List Tcl commands available inside Capture matching a glob pattern.

    Useful patterns: '*Dbo*', 'DboTclHelper_*', 'Menu*', 'Place*', 'capGet*', 'Get*'.
    """
    return session.client.execute_json(
        f"::mcpjson::strarr [lsort [info commands {tcl_quote(pattern)}]]"
    )


@mcp.tool(annotations=MUTATING)
def capture_describe_object(tcl_expression: str) -> dict:
    """List the methods of a DBO object, e.g. tcl_expression='GetActivePMDesign'.

    The expression is evaluated as Tcl and must return a SWIG object pointer.
    """
    require_write("capture_describe_object (evaluates Tcl)")
    session.ensure_api()
    return session.client.execute_json(f"::mcpcap::describe [{tcl_expression}]")


@mcp.tool(annotations=MUTATING)
def capture_exec_tcl(script: str, timeout_seconds: float = 120) -> str:
    """Run arbitrary Tcl inside Capture at global level and return its result.

    Helpers available: ::mcpcap::activeDesign, ::mcpcap::schematics, ::mcpcap::pages,
    ::mcpcap::partInsts, ::mcpcap::pins, ::mcpcap::refOf, ::mcpcap::prop,
    ::mcpcap::cstr / ::mcpcap::str (CString helpers), ::mcpjson::* (JSON encoding).
    """
    require_write("capture_exec_tcl")
    session.ensure_api()
    return session.client.execute(script, timeout=timeout_seconds)


# ------------------------------------------------------------------ design --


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
    """Set a property on a placed part (e.g. 'Value', 'PCB Footprint', or a user property)."""
    require_write("capture_set_part_property")
    return session.call("setPartProp", ref, name, value)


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
    """Save the active design to disk."""
    require_write("capture_save_design")
    return session.call("saveDesign")


@mcp.tool(annotations=MUTATING)
def capture_run_menu(menu_path: str) -> str:
    """Run a Capture menu command by path, e.g. 'File::Save' or 'Edit::Select All'.

    Commands that open a dialog wait for the user; the call may time out meanwhile.
    """
    require_write("capture_run_menu")
    return session.client.execute(f"Menu {tcl_quote(menu_path)}")


# -------------------------------------------------------------- export/eco --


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
    text = pads_ascii.write_netlist(
        {r: (p.part_type, p.decal) for r, p in design.parts.items()},
        design.nets,
    )
    path = Path(output_path)
    path.write_text(text, encoding="utf-8")
    return {"path": str(path.resolve()), **design.summary()}


@mcp.tool(annotations=READ_ONLY)
def capture_compare_with_pads(pads_file: str) -> dict:
    """Compare the active schematic with a PADS netlist or PADS Layout ASCII (.asc) file.

    'a' is the schematic, 'b' is the PADS file.
    """
    return pads_ascii.diff_designs(_design_from_capture(), pads_ascii.parse_file(pads_file))
