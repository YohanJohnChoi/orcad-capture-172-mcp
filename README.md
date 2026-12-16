# orcad-capture-172-mcp

**English** | [한국어](README.ko.md)

An [MCP](https://modelcontextprotocol.io) server that lets an AI assistant (Claude Desktop, Claude Code, or any MCP client)
read, edit, **draw and check** schematics in **OrCAD Capture 17.2**, using the Tcl/DBO API built into Capture.

```
AI assistant ──MCP (stdio)──> orcad-capture-172-mcp ──TCP 127.0.0.1:47172 + token──> Tcl bridge inside Capture ──> DBO API
```

## What you can do

**Read and review**
- Ask about the open design: pages, parts, values, footprints, properties, pins and nets.
- Get pin-level connectivity (`net → U1.1, R3.2, ...`).
- Export a PADS-PCB netlist, and compare the schematic with a PADS netlist or board file (ECO review).

**Edit safely** (new in 0.2)
- Change one property, or many at once with a **dry-run preview** and **automatic rollback**.
- Every change is preceded by an **automatic backup** of the `.dsn`.
- Bulk edits and deletions **default to dry run**.
- If a dialog box is blocking Capture, this is **detected before anything changes**.

**Draw** (new in 0.2)
- Place a library part and get its reference back immediately.
- Rotate, mirror and move parts; the property text rotates with the part.
- Connect pins with **short stubs and net labels**, in each pin's own direction.
- Place **circuit-block templates** (divider, pull-up, RC filter, decoupling, crystal caps, or your own).
- **Auto-place** groups of parts into page zones without collisions: power at the top, connectors on the left, signal flow left → right.

**Check and see** (new in 0.2)
- `capture_check_page` reports overlaps, off-grid objects, wire crossings, unconnected pins, dangling wires, conflicting net names, and objects outside the page.
- `capture_render_preview` returns a **picture of the page** with problems circled. No extra software is needed.
- Optional: PDF through Capture plus Ghostscript, converted into zoomed images.

41 tools in total. Full list with parameters, status and limitations: **[docs/TOOLS.md](docs/TOOLS.md)**

**What it cannot do** (wire routing, power symbols, ERC, working without Capture running, ...): **[docs/LIMITATIONS.md](docs/LIMITATIONS.md)**. Please read it before you start.

## Quick start

> New to this? Follow the step-by-step **[installation guide](docs/INSTALL.md)**.

```powershell
# 1. get both repositories side by side
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
cd orcad-capture-172-mcp
uv sync

# 2. install the Tcl bridge (with a random access token) into Capture, then restart Capture
uv run orcad-capture-172-mcp install-bridge

# 3. with Capture running, test the connection
uv run orcad-capture-172-mcp check

# 4. register with your MCP client (Claude Code example)
claude mcp add orcad-capture-172 -- uv --directory "C:\path\to\orcad-capture-172-mcp" run orcad-capture-172-mcp
```

Optional: `uv run orcad-capture-172-mcp init-settings` writes a settings file (grid, libraries, template folders, page zones, backups).

## Requirements

| | |
|---|---|
| Supported versions | OrCAD Capture / Capture CIS **17.2** (for 16.6 use [orcad-capture-166-mcp](https://github.com/YohanJohnChoi/orcad-capture-166-mcp)) |
| OS | **Windows only** (Capture is Windows-only) |
| 32-bit / 64-bit | Either. The server talks to Capture over a local socket, so it does **not** need a 32-bit Python matching Capture. |
| Python | 3.10+ (installed automatically by `uv`) |
| MCP client | Claude Desktop, Claude Code, or another MCP client |
| Optional | [Ghostscript](https://ghostscript.com) (AGPL, installed separately) and a PostScript printer driver, only for `capture_export_pdf`. The page preview works without them. |

## Safety, backups and no warranty

- **Backups:** every tool that changes the design first copies the saved `.dsn` to `mcp_backups\` next to it. Still keep your own backups or version control for important designs.
- **Dry runs:** bulk edits and deletions only show a plan unless you confirm.
- **Read-only mode:** `EDA_MCP_MODE=read` blocks every tool that changes the design.
- **Unsaved changes:** nothing reaches the `.dsn` until `capture_save_design` is called.
- **No warranty:** this software is provided **"as is", without warranty of any kind** (see [LICENSE](LICENSE)). You are responsible for checking every change it makes to your designs.

## Security notes

- **Local only.** The bridge listens on **127.0.0.1** only, and requests must carry a random **access token** created by `install-bridge`.
- **Tcl execution.** Running arbitrary Tcl inside Capture (`capture_exec_tcl`) is **disabled by default**. Enable it with `EDA_MCP_ALLOW_EXEC=1` only when needed: it can do anything Capture can do with your user rights.
- **Data sent to the AI service.** Design data that the tools return (part lists, netlists, preview images, templates) is sent to the AI service your client uses. Check that this is allowed for your designs.
- **Company templates.** Keep company templates and libraries in private folders (`template_dirs`). Do not commit them to a public repository.

## Status

Version 0.2.0. All features are tested against a mock of the Capture DBO API, **not yet on a real Capture 17.2 installation**.
- Placement relies on Capture's UI-level commands, whose syntax can differ between builds; you can adjust it in the settings.
- Help verify it with the **[manual test checklist](docs/manual-test.md)**.

What changed: [CHANGELOG.md](CHANGELOG.md).

## Related repositories

[`eda-mcp-core`](https://github.com/YohanJohnChoi/eda-mcp-core) (shared code) · [`orcad-capture-166-mcp`](https://github.com/YohanJohnChoi/orcad-capture-166-mcp) · [`pads-layout-vx-mcp`](https://github.com/YohanJohnChoi/pads-layout-vx-mcp)

## License and trademarks

[MIT](LICENSE).

This project is not affiliated with or endorsed by Cadence Design Systems. OrCAD is a trademark of Cadence Design Systems, Inc.
PADS is a trademark of Siemens. No Cadence software, documentation or libraries are included in this repository.
