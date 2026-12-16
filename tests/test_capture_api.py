import socket
import threading
from pathlib import Path

import pytest

from eda_mcp_core import TclBridgeClient, bridge_server_script

MOCK = Path(__file__).with_name("mock_dbo.tcl")


@pytest.fixture(scope="module")
def server():
    tkinter = pytest.importorskip("tkinter")
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    ready = threading.Event()

    def run():
        tcl = tkinter.Tcl()
        tcl.eval(bridge_server_script())
        tcl.eval(f"source {{{MOCK.as_posix()}}}")
        tcl.eval(f"::mcpbridge::start {port}")
        ready.set()
        tcl.eval("vwait ::stop")

    threading.Thread(target=run, daemon=True).start()
    assert ready.wait(10)
    from orcad_capture_172_mcp import server as srv

    srv.session.client = TclBridgeClient(port)
    yield srv
    try:
        srv.session.client.execute("set ::stop 1")
    except Exception:
        pass


def test_status(server):
    st = server.capture_status()
    assert st["connected"] and st["active_design"] == "C:/work/demo.dsn"
    assert st["api_version"] == server.session.api_version


def test_listing(server):
    assert server.capture_list_designs() == ["C:/work/demo.dsn"]
    assert server.capture_list_pages() == [{"schematic": "SCHEMATIC1", "pages": ["PAGE1", "PAGE2"]}]
    parts = server.capture_list_parts()
    assert [p["ref"] for p in parts] == ["U1", "R1", "C1"]
    assert parts[0]["footprint"] == "SO14" and parts[2]["page"] == "PAGE2"
    assert [p["ref"] for p in server.capture_list_parts(page="page2")] == ["C1"]
    assert [p["ref"] for p in server.capture_list_parts(ref_pattern="r*")] == ["R1"]
    assert server.capture_list_nets() == ["GND", "VCC"]


def test_get_part_and_netlist(server):
    u1 = server.capture_get_part("u1")
    assert u1["properties"]["Value"] == "74HC00"
    assert u1["pins"] == [
        {"number": "7", "name": "GND", "net": "GND"},
        {"number": "14", "name": "VCC", "net": "VCC"},
    ]
    assert server.capture_get_netlist() == {"GND": ["U1.7", "C1.1"], "VCC": ["U1.14", "R1.1"]}
    with pytest.raises(Exception, match="not found"):
        server.capture_get_part("U99")


def test_write_ops(server):
    r = server.capture_set_part_property("R1", "Value", '4k7 "1%"')
    assert r["value"] == '4k7 "1%"'
    saved = server.capture_save_design()
    assert saved["saved"] is True and saved["method"] == "dbo" and "backup" in saved
    assert server.capture_run_menu("Edit::Select All") == "menu:Edit::Select All"
    assert "U1" in server.capture_find_commands("GetActive*") or server.capture_find_commands("GetActive*") == ["GetActivePMDesign"]


def test_describe(server, monkeypatch):
    monkeypatch.setenv("EDA_MCP_ALLOW_EXEC", "1")
    d = server.capture_describe_object("GetActivePMDesign")
    assert "NewViewsIter" in d["methods"]


def test_pads_export_and_compare(server, tmp_path):
    out = tmp_path / "demo.net"
    res = server.capture_export_pads_netlist(str(out))
    assert res["part_count"] == 3
    text = out.read_text()
    assert "U1 74HC00@SO14" in text
    diff = server.capture_compare_with_pads(str(out))
    assert all(not v for v in diff.values())


def test_read_mode(server, monkeypatch):
    monkeypatch.setenv("EDA_MCP_MODE", "read")
    with pytest.raises(PermissionError):
        server.capture_exec_tcl("set a 1")
    assert server.capture_list_nets("V*") == ["VCC"]


def test_cli_autoload_script(tmp_path):
    from orcad_capture_172_mcp import cli

    root = tmp_path / "SPB"
    (root / "tools" / "capture").mkdir(parents=True)
    cli.main(["install-bridge", "--cdsroot", str(root), "--port", "50001"])
    f = root / cli.AUTOLOAD_SUBDIR / cli.BRIDGE_FILENAME
    script = f.read_text()
    assert "set port 50001" in script and "::mcpbridge::autostart" in script
    tkinter = pytest.importorskip("tkinter")
    tcl = tkinter.Tcl()
    tcl.eval(script)  # must parse and start
    assert tcl.eval("set ::mcpbridge::port") == "50001"
    tcl.eval("::mcpbridge::stop")
    cli.main(["uninstall-bridge", "--cdsroot", str(root)])
    assert not f.exists()


def test_cli_check(server, capsys):
    from orcad_capture_172_mcp import cli

    cli.main(["check"])
    assert "OK: connected" in capsys.readouterr().out


def test_cli_check_fails_without_bridge(capsys):
    from orcad_capture_172_mcp import cli

    with pytest.raises(SystemExit):
        cli.main(["check", "--port", "1"])
    assert "FAIL" in capsys.readouterr().out
