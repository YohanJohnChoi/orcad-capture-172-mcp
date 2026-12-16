"""User settings (JSON) for coordinates, UI command syntax, layout rules, backups.

Location: ORCAD_CAPTURE_CONFIG, or %APPDATA%\\eda-mcp\\<server>\\settings.json.
Missing keys fall back to DEFAULTS, so the file only needs the values you change.
Create a full file to edit with:  <server>-mcp init-settings
"""

from __future__ import annotations

import copy
import json
import os
import secrets
from pathlib import Path
from typing import Any

from eda_mcp_core.schematic.layout import DEFAULT_ZONES

from ._edition import SERVER_NAME

DEFAULTS: dict[str, Any] = {
    # Database units: Capture stores 1/100 inch. grid = 0.1 inch.
    "units_per_inch": 100,
    "grid": 10,
    "page_size": {"width": 1100, "height": 850},
    "text_metrics": {"char_width": 6, "height": 8},
    "stub_length": 30,
    "ui": {
        # UI-level commands act on the page open in Capture's editor. Their syntax
        # can differ between builds: confirm it with "SetOptionBool Journaling TRUE"
        # and adjust these templates. Coordinates are multiplied by coordinate_scale
        # (database units -> the units the UI commands expect, inches by default).
        "coordinate_scale": 0.01,
        "place_part": 'PlacePart {x} {y} {lib} {part} "" FALSE',
        "place_wire": "PlaceWire {x1} {y1} {x2} {y2}",
        "place_net_alias": "PlaceNetAlias {x} {y} {name}",
        "open_page": "OPage {schematic} {page}",
        # Pin / property-text offsets returned by DBO are relative to the part origin.
        "offsets_relative": True,
        # Run once per bridge session (16.3+: rotate property text with the part).
        "init_commands": ["SetOptionBool RotateInstPropInContext TRUE"],
    },
    "layout": {"zones": {k: list(v) for k, v in DEFAULT_ZONES.items()}, "gap": 80, "near_depth": 200},
    "backup": {"enabled": True, "dir": "", "keep": 30},
    "template_dirs": [],
    "template_save_dir": "",
    "library_dirs": [],
    "cdsroot": "",
    "pdf": {
        "ghostscript": "",
        "ps_printer": "",
        # Tcl run by capture_export_pdf; placeholders {output} {ps_printer} {ghostscript}.
        # Leave empty until confirmed for your build (see docs/TOOLS.md, capture_pdf_environment).
        "export_tcl": "",
    },
    "responsive_timeout": 5,
}


def config_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "eda-mcp" / SERVER_NAME


def settings_path() -> Path:
    env = os.environ.get("ORCAD_CAPTURE_CONFIG")
    return Path(env) if env else config_dir() / "settings.json"


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and k != "zones":
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_settings() -> dict[str, Any]:
    path = settings_path()
    data: dict[str, Any] = {}
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
    s = _merge(DEFAULTS, data)
    s["_path"] = str(path)
    s["_exists"] = path.is_file()
    return s


def write_default_settings(force: bool = False) -> Path:
    path = settings_path()
    if path.exists() and not force:
        raise FileExistsError(f"{path} already exists (use --force to overwrite)")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(DEFAULTS, indent=2) + "\n", encoding="utf-8")
    return path


def template_save_dir(settings: dict[str, Any]) -> Path:
    """Where extracted templates are written (and searched first)."""
    return Path(settings.get("template_save_dir") or config_dir() / "templates")


# ---- bridge token ----------------------------------------------------------------

def token_path() -> Path:
    return config_dir() / "bridge.token"


def read_token() -> str | None:
    env = os.environ.get("EDA_MCP_BRIDGE_TOKEN")
    if env:
        return env
    p = token_path()
    if p.is_file():
        return p.read_text(encoding="utf-8").strip() or None
    return None


def ensure_token() -> str:
    tok = read_token()
    if tok:
        return tok
    tok = secrets.token_hex(16)
    p = token_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(tok, encoding="utf-8")
    return tok
