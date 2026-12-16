"""Timestamped .dsn backups taken before any tool changes the design."""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any


class BackupManager:
    def __init__(self) -> None:
        # design path -> mtime of the file when it was last backed up
        self._last: dict[str, float] = {}

    @staticmethod
    def folder(dsn: Path, settings: dict[str, Any]) -> Path:
        custom = (settings.get("backup") or {}).get("dir")
        return Path(custom) if custom else dsn.parent / "mcp_backups"

    def backup(self, dsn_path: str, settings: dict[str, Any], force: bool = False) -> dict[str, Any]:
        """Copy the saved .dsn once per on-disk version (unless force)."""
        cfg = settings.get("backup") or {}
        if not cfg.get("enabled", True) and not force:
            return {"backup": None, "note": "backups disabled in settings"}
        dsn = Path(dsn_path)
        if not dsn.is_file():
            return {"backup": None, "note": f"design file not found on disk: {dsn}"}
        mtime = dsn.stat().st_mtime
        if not force and self._last.get(str(dsn)) == mtime:
            return {"backup": None, "note": "already backed up since the last save"}
        folder = self.folder(dsn, settings)
        folder.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        target = folder / f"{dsn.stem}.{stamp}{dsn.suffix}"
        n = 1
        while target.exists():
            target = folder / f"{dsn.stem}.{stamp}-{n}{dsn.suffix}"
            n += 1
        shutil.copy2(dsn, target)
        self._last[str(dsn)] = mtime
        self._prune(folder, dsn, int(cfg.get("keep", 30)))
        return {"backup": str(target)}

    @staticmethod
    def _prune(folder: Path, dsn: Path, keep: int) -> None:
        if keep <= 0:
            return
        files = sorted(folder.glob(f"{dsn.stem}.*{dsn.suffix}"), key=lambda p: p.stat().st_mtime)
        for old in files[:-keep]:
            try:
                old.unlink()
            except OSError:
                pass

    def list(self, dsn_path: str, settings: dict[str, Any]) -> list[dict[str, Any]]:
        dsn = Path(dsn_path)
        folder = self.folder(dsn, settings)
        if not folder.is_dir():
            return []
        files = sorted(folder.glob(f"{dsn.stem}.*{dsn.suffix}"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [
            {"path": str(f), "size": f.stat().st_size,
             "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f.stat().st_mtime))}
            for f in files
        ]
