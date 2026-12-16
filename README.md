# orcad-capture-172-mcp

**English** | [한국어](README.ko.md)

An [MCP](https://modelcontextprotocol.io) server that lets an AI assistant (Claude Desktop, Claude Code, or any MCP client)
read and edit schematics in **OrCAD Capture 17.2**, using the Tcl/DBO API built into Capture.

```
AI assistant ──MCP (stdio)──> orcad-capture-172-mcp ──TCP 127.0.0.1:47172──> Tcl bridge inside Capture ──> DBO API
```

## What you can do

- Ask about the open design: pages, parts, values, footprints, properties, pins and nets
- Get pin-level connectivity (`net → U1.1, R3.2, ...`)
- Change part properties (Value, PCB Footprint, user properties) and save
- Export a PADS-PCB netlist, and compare the schematic with a PADS netlist or board ASCII file (ECO review)
- Run any Capture Tcl command or menu command for everything else

Full list with parameters and limitations: **[docs/TOOLS.md](docs/TOOLS.md)**

## Quick start

> New to this? Follow the step-by-step **[installation guide](docs/INSTALL.md)**.

```powershell
# 1. get both repositories side by side
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
cd orcad-capture-172-mcp
uv sync

# 2. install the Tcl bridge into Capture, then restart Capture
uv run orcad-capture-172-mcp install-bridge

# 3. with Capture running, test the connection
uv run orcad-capture-172-mcp check

# 4. register with your MCP client (Claude Code example)
claude mcp add orcad-capture-172 -- uv --directory "C:\path\to\orcad-capture-172-mcp" run orcad-capture-172-mcp
```

## Requirements

| | |
|---|---|
| OS | Windows (where Capture runs) |
| Capture | OrCAD Capture / Capture CIS **17.2** (Tcl command window available) |
| Python | 3.10+ (installed automatically by `uv`) |
| MCP client | Claude Desktop, Claude Code, or another MCP client |

## Safety

- The bridge listens on **127.0.0.1 only**; other computers cannot connect.
- Set `EDA_MCP_MODE=read` to block every tool that changes the design or runs code.
- Nothing is written to the `.dsn` until you (or the assistant) call `capture_save_design`. Keep a backup or use version control for important designs.

## Status

Version 0.1.0. The bridge and the helper logic are tested against a mock of the DBO API. They have **not yet been verified on a real Capture 17.2 installation**.
Please report what works and what does not; see [Limitations](docs/TOOLS.md#limitations).

## Related repositories

[`eda-mcp-core`](https://github.com/YohanJohnChoi/eda-mcp-core) (shared code) · [`orcad-capture-166-mcp`](https://github.com/YohanJohnChoi/orcad-capture-166-mcp) · [`pads-layout-vx-mcp`](https://github.com/YohanJohnChoi/pads-layout-vx-mcp)

## License

[MIT](LICENSE). OrCAD, Capture and Allegro are trademarks of Cadence Design Systems; PADS is a trademark of Siemens. This project is not affiliated with or endorsed by either company.
