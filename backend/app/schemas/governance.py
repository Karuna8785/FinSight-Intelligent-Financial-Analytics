"""Pydantic schemas for investigations, alerts, reports, and WebSocket events."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class InvestigationNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: int | None
    note_text: str
    evidence_ref: str
    created_at: datetime


class InvestigationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_number: str
    transaction_id: int
    customer_id: int
    assigned_to_id: int | None
    created_by_id: int | None
    title: str
    priority: str
    status: str
    evidence_refs_json: list[str]
    resolution_summary: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    notes: list[InvestigationNoteOut] = []


class InvestigationCreate(BaseModel):
    transaction_id: int = Field(gt=0)
    customer_id: int = Field(gt=0)
    title: str = Field(min_length=5, max_length=200)
    priority: str = Field(default="high", pattern=r"^(low|medium|high|critical)$")
    assigned_to_id: int | None = Field(default=None, gt=0)
    evidence_refs: list[str] = Field(default_factory=list)


class InvestigationUpdate(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(open|in_review|pending_evidence|resolved|closed|escalated)$")
    priority: str | None = Field(default=None, pattern=r"^(low|medium|high|critical)$")
    assigned_to_id: int | None = Field(default=None, gt=0)
    resolution_summary: str | None = Field(default=None, max_length=5000)


class InvestigationNoteCreate(BaseModel):
    note_text: str = Field(min_length=1, max_length=5000)
    evidence_ref: str = Field(default="", max_length=255)


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: int
    severity: str
    title: str
    message: str
    status: str
    acknowledged_by_id: int | None
    created_at: datetime
    updated_at: datetime


class AlertAcknowledge(BaseModel):
    status: str = Field(pattern=r"^(acknowledged|resolved|dismissed)$")


class AlertCreate(BaseModel):
    transaction_id: int = Field(gt=0)
    severity: str = Field(default="high", pattern=r"^(low|medium|high|critical)$")
    title: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=3, max_length=500)


class FinancialReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_code: str
    report_type: str
    title: str
    generated_by_id: int | None
    parameters_json: dict[str, Any]
    summary_json: dict[str, Any]
    export_format: str
    created_at: datetime
