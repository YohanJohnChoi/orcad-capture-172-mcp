"""Command line: run the MCP server (default) or install the Tcl bridge into Capture."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from eda_mcp_core import bridge_server_script

from . import __version__
from ._edition import DEFAULT_CDSROOTS, DEFAULT_PORT, PRODUCT, SERVER_NAME
from .settings import ensure_token, settings_path, token_path, write_default_settings

AUTOLOAD_SUBDIR = Path("tools") / "capture" / "tclscripts" / "capAutoLoad"
BRIDGE_FILENAME = f"mcp_bridge_{SERVER_NAME.replace('-', '_')}.tcl"


def autoload_script(port: int = DEFAULT_PORT, token: str = "") -> str:
    """The file placed in capAutoLoad: bridge server + automatic start.

    ``token`` is a random secret shared with the MCP server (stored in the user's
    settings folder); requests without it are refused.
    """
    return f"""# Installed by {SERVER_NAME} {__version__} ({PRODUCT}).
# Starts a localhost-only Tcl bridge used by the MCP server. Remove this file to disable.
# Port override: ORCAD_CAPTURE_BRIDGE_PORT. Token override: EDA_MCP_BRIDGE_TOKEN.
# Not affiliated with or endorsed by Cadence Design Systems.

{bridge_server_script()}

namespace eval ::mcpbridge {{}}
proc ::mcpbridge::autostart {{}} {{
    set port {port}
    if {{[info exists ::env(ORCAD_CAPTURE_BRIDGE_PORT)]}} {{ set port $::env(ORCAD_CAPTURE_BRIDGE_PORT) }}
    set token "{token}"
    if {{[info exists ::env(EDA_MCP_BRIDGE_TOKEN)]}} {{ set token $::env(EDA_MCP_BRIDGE_TOKEN) }}
    if {{[catch {{::mcpbridge::start $port $token}} err]}} {{
        ::mcpbridge::log "could not start on port $port: $err"
    }}
}}
::mcpbridge::autostart
"""


def find_cdsroot(explicit: str | None) -> Path:
    candidates = [explicit] if explicit else [os.environ.get("CDSROOT"), *DEFAULT_CDSROOTS]
    for c in candidates:
        if c and (Path(c) / "tools" / "capture").is_dir():
            return Path(c)
    tried = ", ".join(c for c in candidates if c)
    raise SystemExit(f"{PRODUCT} installation not found (tried: {tried}). Pass --cdsroot.")


def cmd_install(args: argparse.Namespace) -> None:
    root = find_cdsroot(args.cdsroot)
    target_dir = root / AUTOLOAD_SUBDIR
    target = target_dir / BRIDGE_FILENAME
    if args.dry_run:
        print(f"would write {target}")
        return
    target_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(autoload_script(args.port, ensure_token()), encoding="utf-8")
    print(f"installed {target} (with a random access token)\nrestart Capture; its Command Window should show "
          f"'[mcp-bridge] listening on 127.0.0.1:{args.port}'")


def cmd_uninstall(args: argparse.Namespace) -> None:
    target = find_cdsroot(args.cdsroot) / AUTOLOAD_SUBDIR / BRIDGE_FILENAME
    if target.exists():
        target.unlink()
        print(f"removed {target}")
    else:
        print(f"not installed ({target} does not exist)")


def cmd_print(args: argparse.Namespace) -> None:
    if args.output:
        # Write UTF-8 directly: PowerShell 5 redirection (>) would produce UTF-16.
        Path(args.output).write_text(autoload_script(args.port, ensure_token()), encoding="utf-8")
        print(f"wrote {Path(args.output).resolve()}; in Capture's Command Window run: "
              f"source {{{Path(args.output).resolve().as_posix()}}}")
    else:
        sys.stdout.write(autoload_script(args.port, ensure_token()))


def cmd_check(args: argparse.Namespace) -> None:
    """Test the bridge from a terminal, without an MCP client."""
    import json

    from .server import capture_status, session

    if args.port:
        session.client.port = args.port
    status = capture_status()
    if not status.get("connected"):
        print(f"FAIL: {status.get('error')}")
        print("Checklist: 1) Capture is running  2) install-bridge was run and Capture restarted\n"
              "           3) the Command Window shows '[mcp-bridge] listening on ...' with this port")
        raise SystemExit(1)
    print("OK: connected to " + PRODUCT)
    print(json.dumps(status, indent=2, ensure_ascii=False))
    if not status.get("active_design"):
        print("Note: no active design. Open a project and click its .dsn in the Project Manager.")


def cmd_init_settings(args: argparse.Namespace) -> None:
    try:
        path = write_default_settings(force=args.force)
    except FileExistsError as exc:
        raise SystemExit(str(exc))
    print(f"wrote {path}\nedit it, then restart your AI app. Missing keys use the built-in defaults.")


def cmd_paths(_args: argparse.Namespace) -> None:
    print(f"settings : {settings_path()}")
    print(f"token    : {token_path()}")


def cmd_serve(_args: argparse.Namespace) -> None:
    from .server import mcp

    mcp.run()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog=SERVER_NAME + "-mcp", description=f"MCP server for {PRODUCT}")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="run the MCP server over stdio (default)")
    ini = sub.add_parser("init-settings", help="write a settings file with all defaults, to edit")
    ini.add_argument("--force", action="store_true", help="overwrite an existing file")
    sub.add_parser("paths", help="show where the settings and token files are")
    chk = sub.add_parser("check", help="test the connection to the bridge inside Capture")
    chk.add_argument("--port", type=int, default=0, help="default: ORCAD_CAPTURE_BRIDGE_PORT or %d" % DEFAULT_PORT)
    for name, help_text in (
        ("install-bridge", "copy the Tcl bridge into Capture's capAutoLoad folder"),
        ("uninstall-bridge", "remove the Tcl bridge from capAutoLoad"),
        ("print-bridge", "print the bridge script (to source it manually in Capture)"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--port", type=int, default=DEFAULT_PORT)
        if name != "print-bridge":
            p.add_argument("--cdsroot", help=f"Cadence install root, e.g. {DEFAULT_CDSROOTS[0]}")
        if name == "install-bridge":
            p.add_argument("--dry-run", action="store_true")
        if name == "print-bridge":
            p.add_argument("--output", help="write to this file (UTF-8) instead of stdout")
    args = parser.parse_args(argv)
    {
        None: cmd_serve,
        "serve": cmd_serve,
        "check": cmd_check,
        "init-settings": cmd_init_settings,
        "paths": cmd_paths,
        "install-bridge": cmd_install,
        "uninstall-bridge": cmd_uninstall,
        "print-bridge": cmd_print,
    }[args.command](args)
