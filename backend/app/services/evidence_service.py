"""Digital evidence vault management with SHA-256 hashing, verification,
and tamper-evident chain-of-custody logs."""

from __future__ import annotations

import hashlib
import mimetypes
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Evidence, User


def compute_sha256_bytes(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def compute_sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._\-]+", "_", Path(name).name)
    return clean[:120] or "evidence.bin"


def store_evidence(
    db: Session,
    title: str,
    file_name: str,
    data: bytes,
    evidence_type: str = "document",
    description: str = "",
    complaint_id: int | None = None,
    website_id: int | None = None,
    user: User | None = None,
    is_simulated: bool = False,
) -> Evidence:
    sha = compute_sha256_bytes(data)
    code = f"EV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    safe_name = _safe_filename(file_name)
    dest = settings.evidence_dir / f"{code}_{safe_name}"
    dest.write_bytes(data)

    mime, _ = mimetypes.guess_type(safe_name)
    now_iso = datetime.now(timezone.utc).isoformat()
    actor = user.username if user else "system"

    ev = Evidence(
        evidence_code=code,
        title=title[:250],
        evidence_type=evidence_type,
        file_name=safe_name,
        stored_path=str(dest),
        mime_type=mime or "application/octet-stream",
        file_size=len(data),
        sha256_hash=sha,
        integrity_status="verified",
        last_verified_at=datetime.now(timezone.utc),
        description=description,
        chain_of_custody=[
            {
                "timestamp": now_iso,
                "action": "INGESTED",
                "actor": actor,
                "sha256": sha,
                "notes": f"File vaulted securely ({len(data)} bytes). Initial SHA-256 generated.",
            }
        ],
        is_simulated=is_simulated,
        complaint_id=complaint_id,
        website_id=website_id,
        uploaded_by_id=user.id if user else None,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def verify_evidence_integrity(db: Session, ev: Evidence, user: User | None = None) -> dict:
    p = Path(ev.stored_path)
    now = datetime.now(timezone.utc)
    actor = user.username if user else "system"
    custody = list(ev.chain_of_custody or [])

    if not p.exists():
        ev.integrity_status = "missing"
        ev.last_verified_at = now
        custody.append({
            "timestamp": now.isoformat(),
            "action": "VERIFY_FAILED_MISSING",
            "actor": actor,
            "sha256": ev.sha256_hash,
            "notes": "Evidence file missing from vault storage.",
        })
        ev.chain_of_custody = custody
        db.commit()
        return {"verified": False, "status": "missing", "expected_hash": ev.sha256_hash, "actual_hash": None}

    actual = compute_sha256_file(p)
    matched = actual == ev.sha256_hash
    ev.integrity_status = "verified" if matched else "tampered"
    ev.last_verified_at = now
    custody.append({
        "timestamp": now.isoformat(),
        "action": "VERIFIED_MATCH" if matched else "VERIFY_FAILED_TAMPERED",
        "actor": actor,
        "sha256": actual,
        "notes": "SHA-256 hash matches vault baseline." if matched else "ALERT: SHA-256 mismatch detected!",
    })
    ev.chain_of_custody = custody
    db.commit()
    return {"verified": matched, "status": ev.integrity_status, "expected_hash": ev.sha256_hash, "actual_hash": actual}


def append_custody_event(db: Session, ev: Evidence, action: str, actor: str, notes: str) -> None:
    custody = list(ev.chain_of_custody or [])
    custody.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "actor": actor,
        "sha256": ev.sha256_hash,
        "notes": notes,
    })
    ev.chain_of_custody = custody
    db.commit()
