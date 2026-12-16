# Installation guide: OrCAD Capture 17.2 MCP server

**English** | [한국어](INSTALL.ko.md)

This guide assumes no prior experience with Python or MCP. It takes about 15 minutes.
Every command is typed in **PowerShell**: press `Win` and type `PowerShell` to open it.

## What you are installing

There are three pieces:

1. **The MCP server** (this repository) is a small program that your AI assistant starts in the background.
2. **The Tcl bridge** is one script file copied into Capture's auto-load folder. When Capture starts, the script runs and waits for commands on `127.0.0.1:47172`.
3. **Your MCP client** is the AI app, such as Claude Desktop or Claude Code. You tell it how to start the MCP server.

```
Claude ──> MCP server ──> Tcl bridge (inside Capture) ──> your schematic
```

## Before you start

- [ ] Windows PC with **OrCAD Capture 17.2** installed and working
- [ ] An MCP client: [Claude Desktop](https://claude.ai/download) or Claude Code
- [ ] Internet access for the first install

## Step 1: Install uv (Python package manager)

`uv` downloads Python and all dependencies for you.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Close PowerShell and open a new window** so the new command is found, then check:

```powershell
uv --version
```
You should see something like `uv 0.x.y`. If you get *"uv is not recognized"*, sign out of Windows and sign in again.

## Step 2: Download the code

The server needs **two folders next to each other**: `eda-mcp-core` (shared code) and `orcad-capture-172-mcp`.

**Option A: with git** (if `git --version` works)

```powershell
mkdir C:\mcp
cd C:\mcp
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
```

**Option B: ZIP download**

1. On each GitHub page, click **Code ▸ Download ZIP**.
2. Extract both ZIPs into `C:\mcp`.
3. **Rename the folders** to remove the `-main` suffix GitHub adds:
   `eda-mcp-core-main` → `eda-mcp-core`, `orcad-capture-172-mcp-main` → `orcad-capture-172-mcp`.

The result must look like this:
```
C:\mcp\
├─ eda-mcp-core\
└─ orcad-capture-172-mcp\
```

> Replace `YohanJohnChoi` with the GitHub account or organization that publishes these repositories.
> `C:\mcp` is only an example; any folder works if you use the same path in later steps.
> Avoid folders that need administrator rights, such as `C:\Program Files`.

## Step 3: Install the server

```powershell
cd C:\mcp\orcad-capture-172-mcp
uv sync
```
The first run downloads Python and the libraries (about a minute). It should end without red error text.

## Step 4: Install the Tcl bridge into Capture

```powershell
uv run orcad-capture-172-mcp install-bridge
```
Expected output:
```
installed C:\Cadence\SPB_17.2\tools\capture\tclscripts\capAutoLoad\mcp_bridge_orcad_capture_172.tcl (with a random access token)
```
The installed bridge contains a random **access token**. The MCP server reads the same token from
`%APPDATA%\eda-mcp\orcad-capture-172\bridge_token.txt`, so other programs on this PC cannot send
commands to Capture. Running `install-bridge` again keeps the same token.

- *"installation not found"*: Capture is installed somewhere else. Pass the folder that contains `tools\capture`:
  `uv run orcad-capture-172-mcp install-bridge --cdsroot "D:\Cadence\SPB_17.2"`
- *"Permission denied"*: open PowerShell with **Run as administrator** and run the command again.

## Step 5: Start Capture and check the bridge

1. Start (or restart) **OrCAD Capture 17.2**.
2. Open the **Command Window**: menu **View ▸ Command Window** (in some builds **Window ▸ Command Window**).
   You should see:
   ```
   [mcp-bridge] listening on 127.0.0.1:47172
   ```
3. Open your project and **click the design (.dsn) in the Project Manager** so it becomes the active design.
4. Back in PowerShell:
   ```powershell
   uv run orcad-capture-172-mcp check
   ```
   `OK: connected to OrCAD Capture 17.2` plus the active design name means everything works.

If Windows Firewall asks whether to allow Capture on the network, you may choose **Cancel**/**Deny**.
The bridge only accepts connections from this PC (`127.0.0.1`), and the firewall does not block those.

## Step 6: Register the server with your AI app

### Claude Desktop

1. In Claude Desktop open **Settings ▸ Developer ▸ Edit Config**. This opens
   `%APPDATA%\Claude\claude_desktop_config.json`.
2. Put this in the file. If the file already has `"mcpServers"`, add only the inner entry.
   In JSON every `\` in a path must be written as `\\`.
   ```json
   {
     "mcpServers": {
       "orcad-capture-172": {
         "command": "uv",
         "args": ["--directory", "C:\\mcp\\orcad-capture-172-mcp", "run", "orcad-capture-172-mcp"]
       }
     }
   }
   ```
3. **Quit Claude Desktop completely** (right-click the tray icon ▸ Quit) and start it again.
4. The tools icon in the chat box should list the `capture_...` tools.

### Claude Code

```powershell
claude mcp add orcad-capture-172 -- uv --directory "C:\mcp\orcad-capture-172-mcp" run orcad-capture-172-mcp
claude mcp list
```

### Read-only mode (recommended for a first try)

To make sure nothing can be changed, add an `env` block (Claude Desktop):
```json
"orcad-capture-172": {
  "command": "uv",
  "args": ["--directory", "C:\\mcp\\orcad-capture-172-mcp", "run", "orcad-capture-172-mcp"],
  "env": { "EDA_MCP_MODE": "read" }
}
```
For Claude Code, use `claude mcp add -e EDA_MCP_MODE=read orcad-capture-172 -- uv ...`.

## Step 7: Try it

With Capture open and a design active, ask your assistant, for example:

- "Check the Capture connection and tell me which design is active."
- "List all parts whose reference starts with U, with value and footprint."
- "Which pins are on net GND?"
- "Find parts with an empty PCB Footprint."
- "Set the value of R12 to 4.7k and save the design." (needs write mode)
- "Export a PADS netlist to C:\work\board.net and compare it with C:\work\board.asc."

New in 0.2 (drawing and checking; needs write mode):

- "Open SCHEMATIC1/PAGE2, place a voltage_divider template at (600, 300) with TOP=+5V and OUT=ADC_IN, then check the page."
- "Place a 100n capacitor from DISCRETE.OLB next to U3 and connect pin 1 to +3V3 and pin 2 to GND with net labels."
- "Show me a preview of PAGE1 and fix every overlap the check reports."
- "Change the value of every 10k resistor to 4.7k. Show me the dry run first."

## Step 8 (optional): Adjust the settings file

The defaults (grid 10 = 0.1 inch, 100 units per inch, 30-unit label stubs, page zones) suit most designs.
To change them, create the settings file and edit it in Notepad:

```powershell
uv run orcad-capture-172-mcp init-settings
uv run orcad-capture-172-mcp paths        # shows where the file is
notepad "$env:APPDATA\eda-mcp\orcad-capture-172\settings.json"
```
Keys you are most likely to change: `grid`, `library_dirs` (folders searched for `.olb` files),
`template_dirs` (your company's templates; keep them out of public repositories), `layout.zones`,
`backup.keep`. All keys are explained in [TOOLS.md](TOOLS.md#settings-file).

## Step 9 (optional): Ghostscript for PDF checks

Not needed for normal use: `capture_render_preview` draws previews without it. Only `capture_export_pdf`
uses Capture's own PDF export, which needs a PostScript printer driver and
[Ghostscript](https://ghostscript.com) (AGPL, installed separately; this project never bundles it).
After installing, ask the assistant to run `capture_pdf_environment` to see what is still missing.

## Updating

```powershell
cd C:\mcp\eda-mcp-core;            git pull
cd C:\mcp\orcad-capture-172-mcp;  git pull; uv sync
```
Restart your AI app afterwards. The Capture helpers are reloaded automatically.
**Upgrading from 0.1:** run `uv run orcad-capture-172-mcp install-bridge` once more and restart Capture,
so that the bridge gets its access token.

## Uninstalling

```powershell
cd C:\mcp\orcad-capture-172-mcp
uv run orcad-capture-172-mcp uninstall-bridge
```
Then remove the entry from your MCP client configuration and delete the `C:\mcp` folders.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `check` says *cannot reach the Tcl bridge* | Capture is not running, was not restarted after `install-bridge`, or the bridge failed to start. Look for the `[mcp-bridge]` line in the Command Window. |
| Command Window shows *could not start on port 47172* | Another program (or a second Capture window) uses the port. Close the other Capture, or set the environment variable `ORCAD_CAPTURE_BRIDGE_PORT` to another port for **both** Capture and the MCP server. |
| *No active design* | Open the project and click the `.dsn` file in the Project Manager. |
| *timed out waiting for the EDA tool* | A dialog box is open in Capture. Close it and retry. Long operations can be given more time with `ORCAD_CAPTURE_TIMEOUT` (seconds). |
| *Capture is not responding: a modal dialog box is probably open* | Same cause, detected before a change was attempted, so nothing was changed. Close the dialog in Capture. |
| *could not place '…' from '…'* | The library file was not found or the part name is wrong. Give the full `.olb` path, add its folder to `library_dirs` in the settings file, or check the name in Capture's Place Part dialog. |
| *several pages exist; pass schematic and page* | Say which page to work on, e.g. "SCHEMATIC1 / PAGE2". |
| *needs EDA_MCP_ALLOW_EXEC=1* | Raw Tcl execution is off by default for safety. See [TOOLS.md](TOOLS.md#security). |
| *disabled because EDA_MCP_MODE=read* | You are in read-only mode on purpose. Remove the `EDA_MCP_MODE` setting to allow changes. |
| Claude does not show the tools | Check the JSON syntax (double backslashes, commas), confirm the path, and fully quit and restart Claude Desktop. Logs: `%APPDATA%\Claude\logs\mcp*.log`. |
| Korean or other non-ASCII text looks broken | Capture may return text in the system code page. Please report it with an example. |
| *unauthorized: bad bridge token* | The token in the bridge file differs from the server's. Run `install-bridge` again and restart Capture. If you set `EDA_MCP_BRIDGE_TOKEN`, set the same value for Capture and the server. |

## Advanced settings

| Environment variable | Default | Meaning |
|---|---|---|
| `ORCAD_CAPTURE_BRIDGE_PORT` | `47172` | TCP port of the bridge (set the same value for Capture and the server) |
| `ORCAD_CAPTURE_TIMEOUT` | `120` | seconds to wait for one request |
| `EDA_MCP_MODE` | `write` | `read` blocks tools that change the design or run code |
| `EDA_MCP_BRIDGE_TOKEN` | (token file) | overrides the token from `bridge_token.txt` (set it for Capture and the server) |
| `EDA_MCP_ALLOW_EXEC` | (off) | `1` enables `capture_exec_tcl` and `capture_describe_object` (raw Tcl) |
| `ORCAD_CAPTURE_CONFIG` | (APPDATA path) | use another settings file |
| `EDA_MCP_LOG_LEVEL` | `INFO` | server log level (logs go to stderr / the client's MCP log) |

**Manual bridge start** (no files copied into the Cadence folder):
```powershell
uv run orcad-capture-172-mcp print-bridge --output C:\mcp\bridge.tcl
```
Then type `source C:/mcp/bridge.tcl` in Capture's Command Window each time you start Capture.
