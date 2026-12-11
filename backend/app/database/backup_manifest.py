"""SHA-256 backup manifest generator and integrity verifier."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any


def compute_file_sha256(path: Path) -> str:
    """Compute hex SHA-256 digest of *path* in 64 KiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def create_backup_manifest(artifact_paths: list[Path], manifest_path: Path) -> dict[str, Any]:
    """Build and write a SHA-256 manifest JSON for *artifact_paths*."""
    entries: list[dict[str, Any]] = []
    for path in artifact_paths:
        if not path.is_file():
            raise FileNotFoundError(f"Backup artifact not found: {path}")
        entries.append(
            {
                "filename": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": compute_file_sha256(path),
            }
        )
    payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "artifact_count": len(entries),
        "artifacts": entries,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def verify_backup_manifest(manifest_path: Path, artifacts_dir: Path) -> dict[str, Any]:
    """Verify every artifact listed in *manifest_path* against *artifacts_dir*."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified: list[str] = []
    mismatched: list[str] = []
    missing: list[str] = []

    for item in manifest.get("artifacts", []):
        target = artifacts_dir / item["filename"]
        if not target.is_file():
            missing.append(item["filename"])
            continue
        if compute_file_sha256(target) == item["sha256"]:
            verified.append(item["filename"])
        else:
            mismatched.append(item["filename"])

    return {
        "valid": not mismatched and not missing,
        "verified": verified,
        "mismatched": mismatched,
        "missing": missing,
    }
