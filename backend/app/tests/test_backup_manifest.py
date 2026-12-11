"""Tests for SHA-256 backup manifest generation and verification."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.backup_manifest import (  # noqa: E402
    create_backup_manifest,
    verify_backup_manifest,
)


def test_backup_manifest_roundtrip_and_tamper_detection(tmp_path: Path) -> None:
    art_dir = tmp_path / "artifacts"
    art_dir.mkdir()
    snap = art_dir / "finsight_dump.sql"
    snap.write_text("-- SQL dump\nSELECT 1;\n", encoding="utf-8")

    manifest_path = art_dir / "manifest.json"
    manifest = create_backup_manifest([snap], manifest_path)
    assert manifest["artifact_count"] == 1

    ok = verify_backup_manifest(manifest_path, art_dir)
    assert ok["valid"] is True
    assert ok["verified"] == ["finsight_dump.sql"]

    snap.write_text("-- tampered\n", encoding="utf-8")
    tampered = verify_backup_manifest(manifest_path, art_dir)
    assert tampered["valid"] is False
    assert tampered["mismatched"] == ["finsight_dump.sql"]
