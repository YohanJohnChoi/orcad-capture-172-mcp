"""Placement, checks, preview, templates, safety (v0.2) against the mock DBO."""

import json
import socket
import threading
import time
from pathlib import Path

import pytest

from eda_mcp_core import BridgeConnectionError, TclBridgeClient, bridge_server_script

PKG = __name__.split(".")[0]
MOCK = Path(__file__).with_name("mock_dbo.tcl")


@pytest.fixture(scope="module")
def srv(tmp_path_factory):
    tkinter = pytest.importorskip("tkinter")
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    ready = threading.Event()
    dsn = tmp_path_factory.mktemp("design") / "demo.dsn"
    dsn.write_bytes(b"fake dsn")

    def run():
        tcl = tkinter.Tcl()
        tcl.eval(bridge_server_script())
        tcl.eval(f"source {{{MOCK.as_posix()}}}")
        tcl.eval(f"set ::mock_dsn_path {{{dsn.as_posix()}}}")
        tcl.eval(f"::mcpbridge::start {port}")
        ready.set()
        tcl.eval("vwait ::stop")

    threading.Thread(target=run, daemon=True).start()
    assert ready.wait(10)
    import importlib

    server = importlib.import_module(_pkg() + ".server")
    server.session.client = TclBridgeClient(port)
    server.session.api_script, server.session.api_version = server.session.api_script, server.session.api_version
    server.dsn = dsn
    yield server
    try:
        server.session.client.execute("set ::stop 1")
    except Exception:
        pass


def _pkg():
    import glob
    import os

    src = Path(__file__).parents[1] / "src"
    return [Path(p).name for p in glob.glob(str(src / "orcad_capture_*_mcp"))][0]


def test_init_commands_and_pin_geometry(srv):
    g = srv.capture_get_pin_geometry("U1")
    assert "RotateInstPropInContext" in srv.session.client.execute("set ::mock_options")
    pins = {p["number"]: p for p in g["pins"]}
    assert (pins["7"]["x"], pins["7"]["y"], pins["7"]["direction"]) == (90, 160, "left")
    assert (pins["14"]["x"], pins["14"]["y"], pins["14"]["direction"]) == (170, 110, "right")
    bb = srv.capture_get_part_bbox("U1")
    assert bb["body"] == [100, 100, 160, 180] and bb["with_text"][1] < 100


def test_rotate_and_mirror(srv):
    r = srv.capture_rotate_part("R1", 90)
    pins = {p["number"]: p for p in r["part"]["pins"]}
    assert r["part"]["rotation"] == 90 and (pins["1"]["x"], pins["1"]["y"]) == (300, 90)
    assert srv.capture_get_pin_geometry("R1")["pins"][0]["direction"] == "up"
    assert srv.capture_rotate_part("R1", 0)["part"]["rotation"] == 0
    assert srv.capture_mirror_part("R1", True)["part"]["mirror"] is True
    assert srv.capture_mirror_part("R1", False)["part"]["mirror"] is False
    with pytest.raises(ValueError):
        srv.capture_rotate_part("R1", 45)


def test_place_part_returns_usable_ref_and_backs_up(srv):
    r = srv.capture_place_part("DISCRETE.OLB", "R", 603, 403, value="1k", schematic="SCHEMATIC1", page="PAGE1")
    assert r["ref"] == "R2" and (r["geometry"]["x"], r["geometry"]["y"]) == (600, 400)
    assert r["geometry"]["value"] == "1k" and r["page"] == "PAGE1"
    # one backup per saved version of the .dsn: earlier edits already copied this one
    assert r["backup"] is None and "already backed up" in r["note"]
    backups = srv.capture_list_backups()
    assert backups and Path(backups[0]["path"]).is_file()
    # a newly saved file is backed up again before the next change
    import os
    os.utime(srv.dsn, (time.time() + 5, time.time() + 5))
    r2 = srv.capture_set_part_property("R2", "Tolerance", "1%")
    assert r2["value"] == "1%" and Path(r2["backup"]).is_file()
    assert srv.capture_list_backups()[0]["path"] == r2["backup"]
    with pytest.raises(RuntimeError, match="could not place 'NOPE'"):
        srv.capture_place_part("DISCRETE.OLB", "NOPE", 0, 0)


def test_connect_pin_by_label_and_check(srv):
    c = srv.capture_connect_pin_by_label("R2", "1", "NET_A")
    assert c["verified"] and c["direction"] == "left" and c["wire"] == [590, 400, 540, 400]
    rep = srv.capture_check_page("SCHEMATIC1", "PAGE1")
    unconnected = {(i["refs"][0], i["pin"]) for i in rep["issues"] if i["type"] == "unconnected_pin"}
    assert ("R2", "2") in unconnected and ("R2", "1") not in unconnected
    assert rep["summary"]["dangling_wire"] == 0 and rep["page"] == "SCHEMATIC1/PAGE1"


def test_place_template(srv):
    plan = srv.capture_place_template("voltage_divider", 805, 300, {"TOP": "+5V"}, dry_run=True)
    assert plan["dry_run"] and plan["parts"][0]["x"] == 800 and plan["pin_labels"][0]["net"] == "+5V"
    r = srv.capture_place_template("voltage_divider", 800, 300, {"TOP": "+5V", "OUT": "VSENSE"},
                                   schematic="SCHEMATIC1", page="PAGE1")
    assert set(r["parts"]) == {"RT", "RB"} and r["connections"] == 4 and not r["unverified_connections"]
    nets = {a["name"] for w in srv.capture_get_page_geometry("SCHEMATIC1", "PAGE1")["wires"] for a in w["aliases"]}
    assert {"+5V", "VSENSE", "GND"} <= nets


def test_template_failure_rolls_back(srv):
    before = {p["ref"] for p in srv.capture_list_parts()}
    with pytest.raises(RuntimeError, match="Rollback"):
        srv.capture_place_template("crystal_load_caps", 200, 600, {"Y_PART": "MISSING"},
                                   schematic="SCHEMATIC1", page="PAGE1")
    assert {p["ref"] for p in srv.capture_list_parts()} == before


def test_auto_place(srv):
    spec = {"groups": [
        {"name": "filter", "zone": "output", "parts": [
            {"lib": "DISCRETE.OLB", "part": "R", "value": "100", "pins": {"1": "SIG_IN", "2": "SIG_OUT"}},
            {"lib": "DISCRETE.OLB", "part": "C", "value": "1n", "pins": {"1": "SIG_OUT", "2": "GND"}},
        ]},
        {"name": "bypass", "zone": "power", "parts": [
            {"lib": "DISCRETE.OLB", "part": "C", "value": "100n", "near": {"ref": "U1", "side": "above"},
             "pins": {"1": "VCC", "2": "GND"}},
        ]},
    ]}
    dry = srv.capture_auto_place(spec, "SCHEMATIC1", "PAGE1", dry_run=True)
    assert dry["dry_run"] and "output" in dry["zones"]
    r = srv.capture_auto_place(spec, "SCHEMATIC1", "PAGE1")
    refs = [p["ref"] for p in r["placed"]]
    assert len(refs) == 3 and r["connections"] == 6 and not r["unverified_connections"]
    rep = srv.capture_check_page("SCHEMATIC1", "PAGE1")
    bad = [i for i in rep["issues"] if i["type"] in ("overlap_part_part", "off_grid", "out_of_page")
           and set(i.get("refs", [])) & set(refs)]
    assert not bad, bad
    zone = dry["zones"]["output"]
    first = r["placed"][0]
    assert zone[0] <= first["x"] <= zone[2] and zone[1] <= first["y"] <= zone[3]
    with pytest.raises(ValueError, match="unknown zone"):
        srv.capture_auto_place({"groups": [{"name": "x", "zone": "nowhere", "parts": []}]}, "SCHEMATIC1", "PAGE1")


def test_bulk_properties_dry_run_and_rollback(srv):
    changes = [{"ref": "R1", "name": "Value", "value": "22k"}, {"ref": "U1", "name": "Value", "value": "74HC02"}]
    d = srv.capture_set_properties(changes)
    assert d["dry_run"] and d["changes"][0] == {"ref": "R1", "property": "Value", "old": "10k", "new": "22k"}
    assert srv.capture_get_part("R1")["properties"]["Value"] == "10k"
    bad = changes + [{"ref": "R1", "name": "Locked", "value": "x"}]
    with pytest.raises(Exception, match="rolled back"):
        srv.capture_set_properties(bad, dry_run=False)
    assert srv.capture_get_part("R1")["properties"]["Value"] == "10k"
    assert srv.capture_get_part("U1")["properties"]["Value"] == "74HC00"
    assert srv.capture_set_properties(changes, dry_run=False)["applied"] == 2
    srv.capture_set_properties([{"ref": "R1", "name": "Value", "value": "10k"},
                                {"ref": "U1", "name": "Value", "value": "74HC00"}], dry_run=False)


def test_delete_parts(srv):
    srv.capture_place_part("DISCRETE.OLB", "C", 900, 700, reference="C99", schematic="SCHEMATIC1", page="PAGE1")
    d = srv.capture_delete_parts(["C99"])
    assert d["dry_run"] and d["would_delete"][0]["ref"] == "C99"
    with pytest.raises(ValueError, match="nothing deleted"):
        srv.capture_delete_parts(["C99", "ZZ1"], dry_run=False)
    assert srv.capture_delete_parts(["C99"], dry_run=False)["deleted"][0]["deleted"] == "C99"
    assert "C99" not in {p["ref"] for p in srv.capture_list_parts()}


def test_render_preview(srv):
    out = srv.capture_render_preview("SCHEMATIC1", "PAGE1", max_px=900)
    img, text = out
    assert img.data[:4] == b"\x89PNG"
    info = json.loads(text)
    assert info["width_px"] <= 900 and info["summary"]["parts"] >= 3
    zoom = srv.capture_render_preview("SCHEMATIC1", "PAGE1", region=[50, 50, 400, 250], highlight=False)
    assert json.loads(zoom[1])["issues_marked"] == 0


def test_template_from_region(srv):
    r = srv.capture_template_from_region("my_divider", 700, 200, 1000, 600, "SCHEMATIC1", "PAGE1")
    assert Path(r["saved_to"]).is_file() and len(r["template"]["parts"]) >= 2
    assert any(t["name"] == "my_divider" and not t["builtin"] for t in srv.capture_list_templates())


def test_exec_gate(srv, monkeypatch):
    with pytest.raises(PermissionError, match="EDA_MCP_ALLOW_EXEC"):
        srv.capture_exec_tcl("expr 1+1")
    monkeypatch.setenv("EDA_MCP_ALLOW_EXEC", "1")
    assert srv.capture_exec_tcl("expr 1+1") == "2"
    assert "NewViewsIter" in srv.capture_describe_object("GetActivePMDesign")["methods"]


def test_read_mode_blocks_new_write_tools(srv, monkeypatch):
    monkeypatch.setenv("EDA_MCP_MODE", "read")
    for call in (lambda: srv.capture_place_part("DISCRETE.OLB", "R", 0, 0),
                 lambda: srv.capture_rotate_part("R1", 90),
                 lambda: srv.capture_connect_pin_by_label("R1", "2", "X"),
                 lambda: srv.capture_set_properties([{"ref": "R1", "name": "Value", "value": "1"}], dry_run=False)):
        with pytest.raises(PermissionError):
            call()
    assert srv.capture_check_page("SCHEMATIC1", "PAGE1")["summary"]["parts"] >= 3


def test_modal_dialog_detected(srv, monkeypatch, tmp_path):
    cfg = tmp_path / "s.json"
    cfg.write_text(json.dumps({"responsive_timeout": 0.5}))
    monkeypatch.setenv("ORCAD_CAPTURE_CONFIG", str(cfg))
    srv.session.ensure_api()
    blocker = threading.Thread(target=lambda: TclBridgeClient(srv.session.client.port).execute("after 2000"))
    blocker.start()
    time.sleep(0.3)
    with pytest.raises(BridgeConnectionError, match="modal dialog"):
        srv.capture_rotate_part("R1", 0)
    blocker.join()


def test_page_resolution_and_pdf(srv, tmp_path):
    with pytest.raises(ValueError, match="pages"):
        srv.session.active_page = None
        srv.capture_check_page()
    env = srv.capture_pdf_environment()
    assert "advice" in env and env["ready"] is False
    with pytest.raises(RuntimeError, match="export_tcl"):
        srv.capture_export_pdf(str(tmp_path / "x.pdf"))
    from PIL import Image as PILImage

    pdf = tmp_path / "p.pdf"
    PILImage.new("RGB", (300, 200), "white").save(pdf, "PDF")
    imgs = srv.capture_pdf_to_images(str(pdf), dpi=72, tiles=2)
    assert len(imgs) == 6 and json.loads(imgs[-1])["pages"] == 1


def test_cli_token_and_settings(tmp_path, capsys):
    import importlib

    cli = importlib.import_module(_pkg() + ".cli")
    settings = importlib.import_module(_pkg() + ".settings")
    root = tmp_path / "SPB"
    (root / "tools" / "capture").mkdir(parents=True)
    cli.main(["install-bridge", "--cdsroot", str(root)])
    script = (root / cli.AUTOLOAD_SUBDIR / cli.BRIDGE_FILENAME).read_text()
    tok = settings.read_token()
    assert tok and len(tok) == 32 and f'set token "{tok}"' in script
    cli.main(["init-settings"])
    assert settings.settings_path().is_file()
    with pytest.raises(SystemExit):
        cli.main(["init-settings"])
    cli.main(["paths"])
    assert "settings" in capsys.readouterr().out
