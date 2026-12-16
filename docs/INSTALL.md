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
git clone https://github.com/<OWNER>/eda-mcp-core
git clone https://github.com/<OWNER>/orcad-capture-172-mcp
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

> Replace `<OWNER>` with the GitHub account or organization that publishes these repositories.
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
installed C:\Cadence\SPB_17.2\tools\capture\tclscripts\capAutoLoad\mcp_bridge_orcad_capture_172.tcl
```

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

## Updating

```powershell
cd C:\mcp\eda-mcp-core;            git pull
cd C:\mcp\orcad-capture-172-mcp;  git pull; uv sync
```
Restart your AI app afterwards. You do **not** need to reinstall the bridge unless the release notes say so;
the Capture helpers are reloaded automatically.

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
| *disabled because EDA_MCP_MODE=read* | You are in read-only mode on purpose. Remove the `EDA_MCP_MODE` setting to allow changes. |
| Claude does not show the tools | Check the JSON syntax (double backslashes, commas), confirm the path, and fully quit and restart Claude Desktop. Logs: `%APPDATA%\Claude\logs\mcp*.log`. |
| Korean or other non-ASCII text looks broken | Capture may return text in the system code page. Please report it with an example. |
| *unauthorized: bad bridge token* | `EDA_MCP_BRIDGE_TOKEN` differs between Capture's environment and the MCP server's `env`. Set the same value in both, or in neither. |

## Advanced settings

| Environment variable | Default | Meaning |
|---|---|---|
| `ORCAD_CAPTURE_BRIDGE_PORT` | `47172` | TCP port of the bridge (set the same value for Capture and the server) |
| `ORCAD_CAPTURE_TIMEOUT` | `120` | seconds to wait for one request |
| `EDA_MCP_MODE` | `write` | `read` blocks tools that change the design or run code |
| `EDA_MCP_BRIDGE_TOKEN` | (empty) | optional shared secret between Capture and the server |
| `EDA_MCP_LOG_LEVEL` | `INFO` | server log level (logs go to stderr / the client's MCP log) |

**Manual bridge start** (no files copied into the Cadence folder):
```powershell
uv run orcad-capture-172-mcp print-bridge --output C:\mcp\bridge.tcl
```
Then type `source C:/mcp/bridge.tcl` in Capture's Command Window each time you start Capture.
