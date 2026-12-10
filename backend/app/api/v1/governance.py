"""Investigations, real-time alerts, and financial report API router."""

from __future__ import annotations

import csv
import io
import json

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.governance import Alert
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.governance import (
    AlertAcknowledge,
    AlertCreate,
    AlertOut,
    FinancialReportOut,
    InvestigationCreate,
    InvestigationNoteCreate,
    InvestigationNoteOut,
    InvestigationOut,
    InvestigationUpdate,
)
from app.services.governance_service import (
    acknowledge_alert,
    add_investigation_note,
    create_alert,
    create_investigation,
    create_report,
    get_investigation,
    list_alerts,
    list_investigations,
    list_reports,
    update_investigation,
)

router = APIRouter(tags=["Investigations, Alerts & Reports"])


class AlertConnectionManager:
    def __init__(self) -> None:
        self.active: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active.discard(websocket)

    async def broadcast(self, payload: dict) -> None:
        stale: list[WebSocket] = []
        for websocket in list(self.active):
            try:
                await websocket.send_json(payload)
            except RuntimeError:
                stale.append(websocket)
        for websocket in stale:
            self.disconnect(websocket)


alert_manager = AlertConnectionManager()


@router.websocket("/ws/alerts")
async def alerts_websocket(websocket: WebSocket) -> None:
    await alert_manager.connect(websocket)
    await websocket.send_json({"type": "connected", "message": "FinSight alert stream connected"})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        alert_manager.disconnect(websocket)


@router.get("/investigations", response_model=list[InvestigationOut])
def investigations(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = None,
    assigned_to_id: int | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InvestigationOut]:
    rows = list_investigations(
        db,
        status_filter=status_filter,
        priority=priority,
        assigned_to_id=assigned_to_id,
    )
    return [InvestigationOut.model_validate(r) for r in rows]


@router.post("/investigations", response_model=InvestigationOut)
def create_investigation_case(
    payload: InvestigationCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> InvestigationOut:
    row = create_investigation(
        db,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return InvestigationOut.model_validate(row)


@router.get("/investigations/{investigation_id}", response_model=InvestigationOut)
def investigation_detail(
    investigation_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InvestigationOut:
    return InvestigationOut.model_validate(get_investigation(db, investigation_id))


@router.patch("/investigations/{investigation_id}", response_model=InvestigationOut)
def patch_investigation(
    investigation_id: int,
    payload: InvestigationUpdate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> InvestigationOut:
    row = update_investigation(
        db,
        investigation_id=investigation_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return InvestigationOut.model_validate(row)


@router.post("/investigations/{investigation_id}/notes", response_model=InvestigationNoteOut)
def investigation_note(
    investigation_id: int,
    payload: InvestigationNoteCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> InvestigationNoteOut:
    note = add_investigation_note(
        db,
        investigation_id=investigation_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return InvestigationNoteOut.model_validate(note)


@router.get("/alerts", response_model=list[AlertOut])
def alerts(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    return [AlertOut.model_validate(r) for r in list_alerts(db, status_filter=status_filter, severity=severity)]


@router.post("/alerts", response_model=AlertOut)
async def add_alert(
    payload: AlertCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> AlertOut:
    alert = create_alert(db, payload=payload, actor=actor, ip_address=get_client_ip(request))
    await alert_manager.broadcast(
        {
            "type": "alert.created",
            "alert_id": alert.id,
            "severity": alert.severity,
            "title": alert.title,
            "message": alert.message,
        }
    )
    return AlertOut.model_validate(alert)


@router.patch("/alerts/{alert_id}", response_model=AlertOut)
async def patch_alert(
    alert_id: int,
    payload: AlertAcknowledge,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> AlertOut:
    alert = acknowledge_alert(
        db,
        alert_id=alert_id,
        status_value=payload.status,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    await alert_manager.broadcast(
        {"type": "alert.updated", "alert_id": alert.id, "status": alert.status}
    )
    return AlertOut.model_validate(alert)


@router.get("/reports", response_model=list[FinancialReportOut])
def reports(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FinancialReportOut]:
    return [FinancialReportOut.model_validate(r) for r in list_reports(db)]


@router.post("/reports/suspicious-transactions/csv")
def suspicious_transaction_report(
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    rows = list(db.scalars(select(Transaction).where(Transaction.is_suspicious.is_(True))).all())
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["transaction_ref", "customer_id", "merchant_name", "channel", "amount_usd", "status"])
    for tx in rows:
        writer.writerow([tx.transaction_ref, tx.customer_id, tx.merchant_name, tx.channel, tx.amount_usd, tx.status])

    report = create_report(
        db,
        report_type="suspicious_transactions",
        title="Suspicious Transactions CSV Report",
        parameters={"is_suspicious": True},
        summary={"record_count": len(rows)},
        export_format="csv",
        actor=actor,
        ip_address=get_client_ip(request),
    )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{report.report_code}.csv"'},
    )
