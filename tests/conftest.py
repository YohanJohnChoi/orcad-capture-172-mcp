import os
import tempfile

# Isolate settings, token and template folders from the real user profile.
_APPDATA = tempfile.mkdtemp(prefix="mcp-test-appdata-")
os.environ["APPDATA"] = _APPDATA
os.environ.pop("ORCAD_CAPTURE_CONFIG", None)
os.environ.pop("EDA_MCP_BRIDGE_TOKEN", None)
os.environ.pop("EDA_MCP_ALLOW_EXEC", None)
os.environ.pop("EDA_MCP_MODE", None)
