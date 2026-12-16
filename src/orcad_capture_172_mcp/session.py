"""Bridge session and the operations behind the placement / editing tools.

Division of labour (see docs/TOOLS.md): the agent decides *what* to place and
which nets to connect; this module decides *where* (grid snapping, stub
directions, zone packing) and verifies the result by reading the database back.
"""

from __future__ import annotations

import glob
import math
import hashlib
import os
import re
import shutil
from importlib import resources
from pathlib import Path
from typing import Any

from eda_mcp_core import BridgeConnectionError, BridgeError, BridgeScriptError, TclBridgeClient, require_write, tcl_quote
from eda_mcp_core.config import configure_logging
from eda_mcp_core.schematic import templates as tpl
from eda_mcp_core.schematic.geometry import DIR_VECTORS, point_on_segment, snap
from eda_mcp_core.schematic.layout import ShelfPacker, ZoneFull, near_area, zone_rect
from eda_mcp_core.schematic.model import TextMetrics, part_rect_with_text, pin_direction
from eda_mcp_core.tclutil import tcl_list

from . import __version__
from ._edition import DEFAULT_PORT, SERVER_NAME
from .backup import BackupManager
from .settings import load_settings, read_token, template_save_dir

log = configure_logging(SERVER_NAME)

ROTATIONS = (0, 90, 180, 270)


def _api_script() -> tuple[str, str]:
    text = resources.files(__package__).joinpath("tcl/capture_api.tcl").read_text(encoding="utf-8")
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    version = f"{__version__}-{digest}"
    return text.replace("@API_VERSION@", version), version


def _num(v: float) -> str:
    s = f"{float(v):.4f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


class CaptureSession:
    def __init__(self) -> None:
        port = int(os.environ.get("ORCAD_CAPTURE_BRIDGE_PORT", DEFAULT_PORT))
        self.client = TclBridgeClient(
            port=port,
            token=read_token(),
            timeout=float(os.environ.get("ORCAD_CAPTURE_TIMEOUT", "120")),
        )
        self.api_script, self.api_version = _api_script()
        self.backups = BackupManager()
        self.active_page: tuple[str, str] | None = None
        self._lib_cache: dict[str, list[Path]] = {}

    # ------------------------------------------------------------- basics --

    @property
    def settings(self) -> dict[str, Any]:
        return load_settings()

    def ensure_api(self) -> None:
        loaded = self.client.execute(
            'if {[info commands ::mcpcap::version] ne ""} {::mcpcap::version} else {return ""}'
        )
        if loaded != self.api_version:
            log.info("loading capture_api.tcl %s into Capture", self.api_version)
            self.client.execute(self.api_script)
            self.active_page = None
            for cmd in self.settings["ui"].get("init_commands") or []:
                try:
                    self.client.execute(cmd)
                except BridgeError as exc:
                    log.warning("init command %r failed: %s", cmd, exc)

    def _prefix(self) -> str:
        rel = 1 if self.settings["ui"].get("offsets_relative", True) else 0
        return f"set ::mcpcap::offsetsRelative {rel}; "

    def call(self, proc: str, *args: Any) -> Any:
        """Call ::mcpcap::proc with each argument quoted as one Tcl word."""
        return self.call_raw(proc, *[tcl_quote(a) for a in args])

    def call_raw(self, proc: str, *words: str) -> Any:
        """Call ::mcpcap::proc with pre-built Tcl words (e.g. tcl_list(...))."""
        self.ensure_api()
        return self.client.execute_json(self._prefix() + " ".join([f"::mcpcap::{proc}", *words]))

    def ensure_responsive(self) -> None:
        try:
            self.client.execute("set ::mcpbridge::version", timeout=float(self.settings.get("responsive_timeout", 5)))
        except BridgeConnectionError as exc:
            if "timed out" in str(exc):
                raise BridgeConnectionError(
                    "Capture is not responding: a modal dialog box is probably open. "
                    "Close it in Capture and try again."
                ) from exc
            raise

    def design_path(self) -> str:
        return str(self.call("status").get("active_design") or "")

    def write_guard(self, action: str) -> dict[str, Any]:
        """Read-only check, responsiveness check, then a .dsn backup."""
        require_write(action)
        self.ensure_responsive()
        dsn = self.design_path()
        if not dsn:
            return {"backup": None, "note": "no active design"}
        return self.backups.backup(dsn, self.settings)

    # ----------------------------------------------------------- UI cmds --

    def ui(self, key: str, **values: Any) -> str:
        s = self.settings
        template = (s["ui"].get(key) or "").strip()
        if not template:
            raise RuntimeError(f"settings.ui.{key} is empty; this action is disabled")
        scale = float(s["ui"].get("coordinate_scale", 0.01))
        words = {}
        for k, v in values.items():
            if k in ("x", "y", "x1", "y1", "x2", "y2"):
                words[k] = _num(float(v) * scale)
            elif isinstance(v, bool):
                words[k] = "TRUE" if v else "FALSE"
            else:
                words[k] = tcl_quote(v)
        cmd = template.format(**words)
        self.ensure_api()
        try:
            return self.client.execute(cmd)
        except BridgeScriptError as exc:
            # keep Capture's message, drop the Tcl stack trace
            raise BridgeScriptError(f"{cmd}: {str(exc).split(chr(10) + '---')[0].strip()}") from None

    def open_page(self, schematic: str, page: str) -> None:
        if self.active_page == (schematic.upper(), page.upper()):
            return
        if not (self.settings["ui"].get("open_page") or "").strip():
            self.active_page = (schematic.upper(), page.upper())
            return
        try:
            self.ui("open_page", schematic=schematic, page=page)
        except BridgeError as exc:
            raise RuntimeError(
                f"could not open page {schematic}/{page} in Capture's editor ({exc}). "
                "Open the page yourself, or fix settings.ui.open_page (check the syntax with journaling)."
            ) from exc
        self.active_page = (schematic.upper(), page.upper())

    # ------------------------------------------------------------ helpers --

    def grid(self) -> float:
        return float(self.settings.get("grid", 10))

    def snap(self, v: float) -> float:
        return snap(float(v), self.grid())

    def metrics(self) -> TextMetrics:
        m = self.settings.get("text_metrics") or {}
        return TextMetrics(float(m.get("char_width", 6)), float(m.get("height", 8)))

    def pages(self) -> list[tuple[str, str]]:
        return [(e["schematic"], p) for e in self.call("listPages") for p in e["pages"]]

    def resolve_page(self, schematic: str = "", page: str = "") -> tuple[str, str]:
        if schematic and page:
            return schematic, page
        flat = self.pages()
        if page:
            hits = [sp for sp in flat if sp[1].upper() == page.upper()]
            if len(hits) == 1:
                return hits[0]
        if len(flat) == 1:
            return flat[0]
        if self.active_page:
            for sp in flat:
                if (sp[0].upper(), sp[1].upper()) == self.active_page:
                    return sp
        raise ValueError(
            "several pages exist; pass schematic and page. Pages: " + ", ".join(f"{s}/{p}" for s, p in flat)
        )

    def page_geometry(self, schematic: str, page: str) -> dict[str, Any]:
        g = self.call("pageGeometry", schematic, page)
        size = self.settings.get("page_size") or {}
        if not g["page"].get("width"):
            g["page"]["width"] = size.get("width", 1100)
            g["page"]["height"] = size.get("height", 850)
            g.setdefault("warnings", []).append("page size not readable; using settings.page_size")
        return g

    def cdsroot(self) -> Path | None:
        s = self.settings
        for c in (s.get("cdsroot"), os.environ.get("CDSROOT")):
            if c and Path(c).is_dir():
                return Path(c)
        try:
            exe = Path(self.call("status").get("executable") or "")
        except BridgeError:
            return None
        if exe.stem.lower().startswith("capture") and len(exe.parents) > 2:
            return exe.parents[2]
        return None

    def resolve_lib(self, lib: str) -> str:
        p = Path(lib)
        if p.is_absolute() and p.is_file():
            return p.as_posix()
        dirs = [Path(d) for d in self.settings.get("library_dirs") or []]
        root = self.cdsroot()
        if root:
            dirs.append(root / "tools" / "capture" / "library")
        want = p.name.lower()
        for d in dirs:
            key = str(d)
            if key not in self._lib_cache:
                self._lib_cache[key] = [Path(f) for f in glob.glob(str(d / "**" / "*.[oO][lL][bB]"), recursive=True)]
            for f in self._lib_cache[key]:
                if f.name.lower() == want:
                    return f.as_posix()
        return lib  # let Capture resolve it (e.g. a library already in the project)

    def next_ref(self, prefix: str, taken: set[str] | None = None) -> str:
        refs = set(self.call("refs")) | (taken or set())
        nums = [int(m.group(1)) for r in refs if (m := re.fullmatch(re.escape(prefix) + r"(\d+)", r, re.I))]
        return f"{prefix}{max(nums, default=0) + 1}"

    # ---------------------------------------------------------- placement --

    def place_part(
        self, lib: str, part: str, x: float, y: float, rotation: int = 0, mirror: bool = False,
        reference: str = "", ref_prefix: str = "", value: str = "", properties: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        if int(rotation) % 360 not in ROTATIONS:
            raise ValueError("rotation must be 0, 90, 180 or 270")
        x, y = self.snap(x), self.snap(y)
        before = {e["id"] for e in self.call("index")}
        libpath = self.resolve_lib(lib)
        try:
            self.ui("place_part", x=x, y=y, lib=libpath, part=part, mirror=False)
        except BridgeScriptError as exc:
            raise RuntimeError(
                f"Capture could not place '{part}' from '{lib}' ({exc}). Check the library and part names, "
                "that a schematic page is open in Capture's editor, and settings.ui.place_part."
            ) from None
        new = [e for e in self.call("index") if e["id"] not in before]
        if not new:
            raise RuntimeError(
                f"PlacePart created no part ({lib} / {part}). Check the library and part names, that a "
                "schematic page is open in Capture's editor, and settings.ui.place_part (journaling)."
            )
        if len(new) > 1:
            raise RuntimeError(f"PlacePart created {len(new)} instances; expected one")
        entry = new[0]
        key = entry["id"]
        prefix = ref_prefix or re.sub(r"[?\d]+$", "", entry["ref"] or "") or re.sub(r"[^A-Za-z].*$", "", part) or "U"
        ref = reference or self.next_ref(prefix)
        pairs = ["Part Reference", ref]
        if value:
            pairs += ["Value", value]
        for k, v in (properties or {}).items():
            pairs += [k, str(v)]
        self.call_raw("setProps", tcl_quote(key), tcl_list(pairs))
        if int(rotation) % 360:
            self.call("setRotation", ref, int(rotation) % 360)
        if mirror:
            self.call("setMirror", ref, 1)
        geo = self.call("partGeometry", ref)
        self.active_page = (entry["schematic"].upper(), entry["page"].upper())
        return {"ref": ref, "id": key, "schematic": entry["schematic"], "page": entry["page"],
                "lib": libpath, "geometry": geo["part"], "warnings": geo.get("warnings", [])}

    def delete(self, refs: list[str]) -> list[dict[str, Any]]:
        return [self.call("deleteInst", r) for r in refs]

    def rollback(self, created: list[str]) -> dict[str, Any]:
        deleted, failed = [], []
        for ref in reversed(created):
            try:
                self.call("deleteInst", ref)
                deleted.append(ref)
            except BridgeError as exc:
                failed.append(f"{ref}: {exc}")
        return {"deleted_parts": deleted, "failed": failed,
                "note": "wires and aliases drawn before the failure are not removed; restore the backup if needed"}

    def connect_pin_by_label(self, ref: str, pin: str, net: str, stub_length: float | None = None) -> dict[str, Any]:
        g = self.call("partGeometry", ref)
        part = g["part"]
        pins = [p for p in part["pins"] if str(p["number"]).upper() == str(pin).upper()]
        if not pins:
            pins = [p for p in part["pins"] if str(p["name"]).upper() == str(pin).upper()]
        if not pins:
            raise ValueError(f"{ref} has no pin '{pin}'; pins: " + ", ".join(p["number"] for p in part["pins"]))
        p = pins[0]
        if p.get("hidden"):
            raise ValueError(f"pin {ref}.{pin} is hidden; it connects through its net name, not by a wire")
        grid = self.grid()
        stub = max(grid, self.snap(stub_length or self.settings.get("stub_length", 30)))
        side = pin_direction(p, part)
        if side == "left":
            # alias text runs to the right of its point: keep it on the wire, clear of the pin
            need = len(net) * self.metrics().char_width + grid * 1.5
            stub = max(stub, math.ceil(need / grid) * grid)
        dx, dy = DIR_VECTORS[side]
        x1, y1 = float(p["x"]), float(p["y"])
        x2, y2 = x1 + dx * stub, y1 + dy * stub
        ax, ay = x2 - dx * grid / 2, y2 - dy * grid / 2  # alias sits on the wire, near its free end
        self.open_page(g["schematic"], g["page"])
        self.ui("place_wire", x1=x1, y1=y1, x2=x2, y2=y2)
        self.ui("place_net_alias", x=ax, y=ay, name=net)
        page = self.call("pageGeometry", g["schematic"], g["page"])
        verified = any(
            point_on_segment((x1, y1), (w["x1"], w["y1"], w["x2"], w["y2"]))
            and any(a["name"] == net for a in w.get("aliases", []))
            for w in page["wires"]
        )
        return {"ref": ref, "pin": p["number"], "net": net, "direction": side,
                "wire": [x1, y1, x2, y2], "alias_at": [ax, ay], "verified": verified,
                "schematic": g["schematic"], "page": g["page"]}

    def label_reach(self, part: dict[str, Any], pins: dict[str, str]) -> tuple[float, float, float, float]:
        """Room (left, top, right, bottom) beyond the part's box that its label stubs will use.

        Follows each connected pin's direction, as connect_pin_by_label draws it.
        """
        grid, m = self.grid(), self.metrics()
        stub = float(self.settings.get("stub_length", 30))
        up = lambda v: math.ceil(v / grid) * grid  # noqa: E731
        box = part_rect_with_text(part, m)
        reach = {"left": 0.0, "up": 0.0, "right": 0.0, "down": 0.0}
        by_key = {str(p["number"]).upper(): p for p in part["pins"]}
        by_key.update({str(p["name"]).upper(): p for p in part["pins"] if str(p["name"]).upper() not in by_key})
        for key, net in pins.items():
            p = by_key.get(str(key).upper())
            if p is None or p.get("hidden"):
                continue
            text = len(str(net)) * m.char_width
            side = pin_direction(p, part)
            x, y = float(p["x"]), float(p["y"])
            if side == "left":
                reach["left"] = max(reach["left"], up(max(stub, text + grid * 1.5)) - (x - box[0]))
            elif side == "right":
                reach["right"] = max(reach["right"], up(stub + text) - (box[2] - x))
            else:
                end = stub + m.height + grid / 2
                if side == "up":
                    reach["up"] = max(reach["up"], end - (y - box[1]))
                else:
                    reach["down"] = max(reach["down"], end - (box[3] - y))
                reach["right"] = max(reach["right"], x + text - box[2])  # label text runs to the right
        return tuple(max(0.0, up(v)) for v in (reach["left"], reach["up"], reach["right"], reach["down"]))  # type: ignore[return-value]

    # ---------------------------------------------------------- templates --

    def template_dirs(self) -> list[str]:
        s = self.settings
        return [str(template_save_dir(s))] + list(s.get("template_dirs") or [])

    def place_template(self, name: str, x: float, y: float, params: dict[str, Any] | None,
                       dry_run: bool = False) -> dict[str, Any]:
        t = tpl.substitute(tpl.load_template(name, self.template_dirs()), params)
        ox, oy = self.snap(x), self.snap(y)
        plan = {
            "template": t["name"], "origin": [ox, oy], "params": t["params_used"],
            "parts": [{**p, "x": self.snap(ox + p["x"]), "y": self.snap(oy + p["y"])} for p in t["parts"]],
            "wires": [[ox + w[0], oy + w[1], ox + w[2], oy + w[3]] for w in t.get("wires", []) or []],
            "labels": [{**l, "x": ox + l["x"], "y": oy + l["y"]} for l in t.get("labels", []) or []],
            "pin_labels": t.get("pin_labels", []) or [],
        }
        if t.get("params_ignored"):
            plan["params_ignored"] = t["params_ignored"]
        if dry_run:
            return {"dry_run": True, **plan}
        created: list[str] = []
        ids: dict[str, str] = {}
        try:
            for p in plan["parts"]:
                r = self.place_part(p["lib"], p["part"], p["x"], p["y"], int(p.get("rotation", 0)),
                                    bool(p.get("mirror", False)), "", p.get("ref_prefix", ""),
                                    p.get("value", ""), p.get("properties"))
                created.append(r["ref"])
                ids[p["id"]] = r["ref"]
            for w in plan["wires"]:
                self.ui("place_wire", x1=w[0], y1=w[1], x2=w[2], y2=w[3])
            for l in plan["labels"]:
                self.ui("place_net_alias", x=l["x"], y=l["y"], name=l["net"])
            links = [self.connect_pin_by_label(ids[pl["part"]], pl["pin"], pl["net"]) for pl in plan["pin_labels"]]
        except Exception as exc:
            rb = self.rollback(created)
            raise RuntimeError(f"place_template '{name}' failed: {exc}. Rollback: {rb}") from exc
        return {"template": t["name"], "parts": ids, "connections": len(links),
                "unverified_connections": [l for l in links if not l["verified"]]}

    # -------------------------------------------------------- auto layout --

    def auto_place(self, spec: dict[str, Any], schematic: str, page: str, dry_run: bool) -> dict[str, Any]:
        s = self.settings
        lay = s.get("layout") or {}
        zones = lay.get("zones") or {}
        gap, grid = float(lay.get("gap", 80)), self.grid()
        sch, pg = self.resolve_page(schematic, page)
        geom = self.page_geometry(sch, pg)
        pw, ph = float(geom["page"]["width"]), float(geom["page"]["height"])
        groups = spec.get("groups") or []
        if not groups:
            raise ValueError("spec needs a non-empty 'groups' list")
        for gspec in groups:
            if not gspec.get("near") and gspec.get("zone") not in zones:
                raise ValueError(f"group '{gspec.get('name')}': unknown zone '{gspec.get('zone')}'; zones: {', '.join(zones)}")
        plan = {
            "page": f"{sch}/{pg}",
            "zones": {k: [round(v, 1) for v in zone_rect(zones, k, pw, ph)] for k in zones},
            "groups": [{"name": g.get("name"), "zone": g.get("zone"), "parts": len(g.get("parts", []))} for g in groups],
        }
        if dry_run:
            return {"dry_run": True, **plan}
        metrics = self.metrics()
        occupied = [part_rect_with_text(p, metrics) for p in geom["parts"]]
        packers: dict[Any, ShelfPacker] = {}
        rects: dict[str, tuple] = {p["ref"]: part_rect_with_text(p, metrics) for p in geom["parts"]}
        created: list[str] = []
        placed: list[dict[str, Any]] = []
        self.open_page(sch, pg)
        try:
            for gspec in groups:
                zname = gspec.get("zone")
                for pspec in gspec.get("parts", []):
                    near = pspec.get("near")
                    if near:
                        near_ref = near["ref"] if isinstance(near, dict) else str(near)
                        anchor = rects.get(near_ref)
                        if anchor is None:
                            raise ValueError(f"near: part {near_ref} not found on this page")
                        want = near.get("side", "above") if isinstance(near, dict) else "above"
                        stage = (anchor[0], anchor[1])
                    else:
                        if zname not in packers:
                            packers[zname] = ShelfPacker(zone_rect(zones, zname, pw, ph), gap, grid, occupied)
                        stage = (packers[zname].area[0], packers[zname].area[1])
                    r = self.place_part(pspec["lib"], pspec["part"], stage[0], stage[1],
                                        int(pspec.get("rotation", 0)), bool(pspec.get("mirror", False)),
                                        pspec.get("ref", ""), pspec.get("ref_prefix", ""),
                                        pspec.get("value", ""), pspec.get("properties"))
                    created.append(r["ref"])
                    box = part_rect_with_text(r["geometry"], metrics)
                    # reserve room for the label stubs that will be drawn from its pins
                    pad = self.label_reach(r["geometry"], (pspec.get("pins") or {}) if spec.get("connect", True) else {})
                    box = (box[0] - pad[0], box[1] - pad[1], box[2] + pad[2], box[3] + pad[3])
                    w, h = box[2] - box[0], box[3] - box[1]
                    where = zname
                    if near:
                        # requested side first, then the others; bands are clipped to the page
                        slot = None
                        for side in [want] + [x for x in ("above", "below", "right", "left") if x != want]:
                            area = _clip(near_area(anchor, side, float(lay.get("near_depth", 200)), gap / 2), (0, 0, pw, ph))
                            if area is None:
                                continue
                            key = (near_ref, side)
                            if key not in packers:
                                packers[key] = ShelfPacker(area, gap / 2, grid, occupied)
                            try:
                                slot = packers[key].place(w, h)
                            except ZoneFull:
                                continue
                            where = f"{side} {near_ref}"
                            break
                        if slot is None:
                            raise ZoneFull(f"no room next to {near_ref} on any side")
                    else:
                        slot = packers[zname].place(w, h)
                    nx = self.snap(slot[0] + (r["geometry"]["x"] - box[0]))
                    ny = self.snap(slot[1] + (r["geometry"]["y"] - box[1]))
                    moved = self.call("moveInst", r["ref"], nx, ny)
                    rects[r["ref"]] = part_rect_with_text(moved, metrics)
                    placed.append({"ref": r["ref"], "group": gspec.get("name"), "zone": where,
                                   "x": nx, "y": ny, "pins": pspec.get("pins") or {}})
                if zname in packers:  # next group starts on a new row
                    pk = packers[zname]
                    pk._x, pk._y, pk._row_h = pk.area[0], pk._y + pk._row_h + gap, 0.0
            links = []
            if spec.get("connect", True):
                for p in placed:
                    for pin, net in p["pins"].items():
                        links.append(self.connect_pin_by_label(p["ref"], str(pin), str(net)))
        except Exception as exc:
            rb = self.rollback(created)
            raise RuntimeError(f"auto_place failed: {exc}. Rollback: {rb}") from exc
        return {**plan, "placed": [{k: v for k, v in p.items() if k != "pins"} for p in placed],
                "connections": len(links), "unverified_connections": [l for l in links if not l["verified"]]}

    # ----------------------------------------------------------------- pdf --

    def find_ghostscript(self) -> str | None:
        cfg = (self.settings.get("pdf") or {}).get("ghostscript")
        if cfg and Path(cfg).is_file():
            return cfg
        for pattern in (r"C:\Program Files\gs\gs*\bin\gswin64c.exe", r"C:\Program Files (x86)\gs\gs*\bin\gswin32c.exe"):
            hits = sorted(glob.glob(pattern))
            if hits:
                return hits[-1]
        for name in ("gswin64c", "gswin32c", "gs"):
            found = shutil.which(name)
            if found:
                return found
        return None


def _clip(r: tuple, bounds: tuple) -> tuple | None:
    c = (max(r[0], bounds[0]), max(r[1], bounds[1]), min(r[2], bounds[2]), min(r[3], bounds[3]))
    return c if c[2] - c[0] > 0 and c[3] - c[1] > 0 else None


def postscript_printers() -> list[dict[str, str]]:
    try:
        import winreg
    except ImportError:  # pragma: no cover - not Windows
        return []
    out = []
    base = r"SYSTEM\CurrentControlSet\Control\Print\Printers"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
            i = 0
            while True:
                try:
                    name = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                driver = ""
                try:
                    with winreg.OpenKey(root, name) as k:
                        driver = winreg.QueryValueEx(k, "Printer Driver")[0]
                except OSError:
                    pass
                is_ps = any(t in (name + " " + driver).upper() for t in ("PS", "POSTSCRIPT"))
                out.append({"name": name, "driver": driver, "postscript": is_ps})
    except OSError:
        pass
    return out
