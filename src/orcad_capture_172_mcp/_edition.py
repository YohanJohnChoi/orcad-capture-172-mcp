"""Edition-specific constants (the only file that differs between Capture releases)."""

PRODUCT = "OrCAD Capture 17.2"
PACKAGE = "orcad_capture_172_mcp"
SERVER_NAME = "orcad-capture-172"
DEFAULT_PORT = 47172
# Searched in order when --cdsroot / CDSROOT are not given.
DEFAULT_CDSROOTS = [
    r"C:\Cadence\SPB_17.2",
    r"C:\Cadence\SPB_17.2-2016",
    r"C:\Cadence\OrCAD_17.2_Lite",
]
