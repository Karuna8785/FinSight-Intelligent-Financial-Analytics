"""Batch CSV ingestion job queue service with progress tracking."""

from __future__ import annotations

import csv
import io
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, sessionmaker

from app.database.base import utcnow
from app.models.operations import IngestionJob
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.transaction_service import import_transactions_csv


def create_ingestion_job(
    db: Session,
    *,
    filename: str,
    csv_text: str,
    actor: User,
) -> IngestionJob:
    """Create a queued IngestionJob record counting non-header CSV rows."""
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    total_rows = max(0, len(rows) - 1) if rows else 0

    job = IngestionJob(
        job_code=f"JOB-{uuid.uuid4().hex[:10].upper()}",
        filename=filename or "upload.csv",
        status="queued",
        total_rows=total_rows,
        created_by_id=actor.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def execute_ingestion_job(
    session_factory: sessionmaker[Session],
    *,
    job_id: int,
    csv_text: str,
    actor_id: int,
    ip_address: str = "127.0.0.1",
) -> None:
    """Run CSV ingestion in a dedicated database session and update job metrics."""
    with session_factory() as db:
        job = db.get(IngestionJob, job_id)
        if job is None:
            return
        actor = db.get(User, actor_id)
        job.status = "processing"
        db.commit()

        try:
            result: dict[str, Any] = import_transactions_csv(
                db,
                csv_text=csv_text,
                actor=actor,
                ip_address=ip_address,
            )
            job.total_rows = int(result["total_rows"])
            job.processed_rows = int(result["total_rows"])
            job.imported_count = int(result["imported_count"])
            job.failed_count = int(result["failed_count"])
            job.flagged_count = int(result["flagged_count"])
            job.errors_json = list(result["errors"][:50])
            job.status = "completed"
            job.completed_at = utcnow()
            record_audit_event(
                db,
                action="BATCH_INGESTION_JOB_COMPLETED",
                resource_type="ingestion_job",
                resource_id=job.job_code,
                actor_user_id=actor_id,
                actor_email=actor.email if actor else "",
                details={
                    "imported": job.imported_count,
                    "failed": job.failed_count,
                    "flagged": job.flagged_count,
                },
                ip_address=ip_address,
            )
            db.commit()
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.errors_json = [{"row": 0, "error": str(exc)}]
            job.completed_at = utcnow()
            db.commit()


def list_ingestion_jobs(db: Session, *, limit: int = 50) -> list[IngestionJob]:
    """List recent batch CSV ingestion jobs."""
    return list(db.scalars(select(IngestionJob).order_by(desc(IngestionJob.id)).limit(limit)).all())


def get_ingestion_job(db: Session, job_code: str) -> IngestionJob:
    """Fetch an individual ingestion job by job_code."""
    job = db.scalar(select(IngestionJob).where(IngestionJob.job_code == job_code))
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingestion job not found.")
    return job
