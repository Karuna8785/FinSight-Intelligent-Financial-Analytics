"""Investigation, alert, report, and real-time fraud operations service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.governance import Alert, FinancialReport
from app.models.investigation import Investigation, InvestigationNote
from app.models.transaction import Transaction
from app.models.user import User
from app.services.audit_service import record_audit_event


def list_investigations(
    db: Session,
    *,
    status_filter: str | None = None,
    priority: str | None = None,
    assigned_to_id: int | None = None,
) -> list[Investigation]:
    stmt = select(Investigation).options(joinedload(Investigation.notes))
    if status_filter:
        stmt = stmt.where(Investigation.status == status_filter)
    if priority:
        stmt = stmt.where(Investigation.priority == priority)
    if assigned_to_id:
        stmt = stmt.where(Investigation.assigned_to_id == assigned_to_id)
    return list(db.scalars(stmt.order_by(desc(Investigation.updated_at))).unique().all())


def get_investigation(db: Session, investigation_id: int) -> Investigation:
    row = db.scalar(
        select(Investigation)
        .options(joinedload(Investigation.notes))
        .where(Investigation.id == investigation_id)
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    return row


def create_investigation(
    db: Session,
    *,
    payload: Any,
    actor: User,
    ip_address: str,
) -> Investigation:
    tx = db.get(Transaction, payload.transaction_id)
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    if payload.assigned_to_id is not None:
        assignee = db.get(User, payload.assigned_to_id)
        if assignee is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignee not found.")

    count = int(db.scalar(select(func.count(Investigation.id))) or 0)
    case_number = f"CASE-{datetime.now(timezone.utc):%Y}-{count + 1:06d}"
    row = Investigation(
        case_number=case_number,
        transaction_id=payload.transaction_id,
        customer_id=payload.customer_id,
        assigned_to_id=payload.assigned_to_id,
        created_by_id=actor.id,
        title=payload.title,
        priority=payload.priority,
        status="open",
        evidence_refs_json=payload.evidence_refs,
        resolution_summary="",
    )
    db.add(row)
    db.flush()
    record_audit_event(
        db,
        action="INVESTIGATION_CREATED",
        resource_type="investigation",
        resource_id=row.id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"case_number": row.case_number, "transaction_id": row.transaction_id},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return get_investigation(db, row.id)


def update_investigation(
    db: Session,
    *,
    investigation_id: int,
    payload: Any,
    actor: User,
    ip_address: str,
) -> Investigation:
    row = get_investigation(db, investigation_id)
    changes: dict[str, Any] = {}
    for field_name in ("status", "priority", "assigned_to_id", "resolution_summary"):
        value = getattr(payload, field_name)
        if value is not None:
            setattr(row, field_name, value)
            changes[field_name] = value
    if payload.status in {"resolved", "closed"}:
        row.resolved_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="INVESTIGATION_UPDATED",
        resource_type="investigation",
        resource_id=row.id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details=changes,
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return get_investigation(db, row.id)


def add_investigation_note(
    db: Session,
    *,
    investigation_id: int,
    payload: Any,
    actor: User,
    ip_address: str,
) -> InvestigationNote:
    row = get_investigation(db, investigation_id)
    note = InvestigationNote(
        investigation_id=row.id,
        author_id=actor.id,
        note_text=payload.note_text,
        evidence_ref=payload.evidence_ref,
    )
    db.add(note)
    record_audit_event(
        db,
        action="INVESTIGATION_NOTE_ADDED",
        resource_type="investigation",
        resource_id=row.id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"evidence_ref": payload.evidence_ref},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(note)
    return note


def list_alerts(db: Session, *, status_filter: str | None = None, severity: str | None = None) -> list[Alert]:
    stmt = select(Alert)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    return list(db.scalars(stmt.order_by(desc(Alert.created_at))).all())


def create_alert(db: Session, *, payload: Any, actor: User, ip_address: str) -> Alert:
    tx = db.get(Transaction, payload.transaction_id)
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    alert = Alert(
        transaction_id=payload.transaction_id,
        severity=payload.severity,
        title=payload.title,
        message=payload.message,
        status="unread",
    )
    db.add(alert)
    record_audit_event(
        db,
        action="ALERT_CREATED",
        resource_type="alert",
        resource_id=alert.transaction_id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"severity": alert.severity, "title": alert.title},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(alert)
    return alert


def acknowledge_alert(
    db: Session,
    *,
    alert_id: int,
    status_value: str,
    actor: User,
    ip_address: str,
) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.status = status_value
    alert.acknowledged_by_id = actor.id
    record_audit_event(
        db,
        action="ALERT_STATUS_CHANGED",
        resource_type="alert",
        resource_id=alert.id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"status": status_value},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(alert)
    return alert


def list_reports(db: Session) -> list[FinancialReport]:
    return list(db.scalars(select(FinancialReport).order_by(desc(FinancialReport.created_at))).all())


def create_report(
    db: Session,
    *,
    report_type: str,
    title: str,
    parameters: dict[str, Any],
    summary: dict[str, Any],
    export_format: str,
    actor: User,
    ip_address: str,
) -> FinancialReport:
    count = int(db.scalar(select(func.count(FinancialReport.id))) or 0)
    report = FinancialReport(
        report_code=f"RPT-{datetime.now(timezone.utc):%Y%m%d}-{count + 1:06d}",
        report_type=report_type,
        title=title,
        generated_by_id=actor.id,
        parameters_json=parameters,
        summary_json=summary,
        export_format=export_format,
    )
    db.add(report)
    record_audit_event(
        db,
        action="REPORT_GENERATED",
        resource_type="report",
        resource_id=report.report_code,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"report_type": report_type, "export_format": export_format},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(report)
    return report
