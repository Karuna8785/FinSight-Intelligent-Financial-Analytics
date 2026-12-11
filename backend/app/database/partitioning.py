"""PostgreSQL monthly declarative range-partitioning DDL and retention planner."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

_IDENTIFIER_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
_PARTITION_NAME_RE = re.compile(r"^([a-z_][a-z0-9_]*)_p(\d{4})_(\d{2})$")

SUPPORTED_PARTITION_TABLES: dict[str, str] = {
    "transactions": "transaction_time",
    "audit_logs": "created_at",
}


@dataclass(frozen=True)
class PartitionSpec:
    """Represents a single monthly PostgreSQL range partition."""

    parent_table: str
    partition_name: str
    range_start: str
    range_end: str
    ddl: str


def _validate_identifier(name: str) -> str:
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


def _add_months(year: int, month: int, offset: int) -> tuple[int, int]:
    total_months = (year * 12 + (month - 1)) + offset
    next_year, next_month_zero = divmod(total_months, 12)
    return next_year, next_month_zero + 1


def generate_partitioned_parent_ddl(table_name: str, partition_column: str | None = None) -> str:
    """Generate PostgreSQL declarative range-partitioned parent table DDL."""
    safe_table = _validate_identifier(table_name)
    col = partition_column or SUPPORTED_PARTITION_TABLES.get(safe_table)
    if not col:
        raise ValueError(f"No default partition column configured for table {safe_table!r}")
    safe_col = _validate_identifier(col)
    return (
        f"CREATE TABLE IF NOT EXISTS {safe_table}_partitioned (\n"
        f"    LIKE {safe_table} INCLUDING DEFAULTS INCLUDING CONSTRAINTS\n"
        f") PARTITION BY RANGE ({safe_col});"
    )


def build_monthly_partition_specs(
    table_name: str,
    start_year: int,
    start_month: int,
    months: int,
) -> list[PartitionSpec]:
    """Generate monthly PostgreSQL range partition specs starting at *start_year*-*start_month*."""
    safe_table = _validate_identifier(table_name)
    if not (1 <= start_month <= 12):
        raise ValueError(f"start_month must be in 1..12, got {start_month}")
    if months < 1:
        raise ValueError(f"months must be >= 1, got {months}")

    specs: list[PartitionSpec] = []
    for offset in range(months):
        yr, mo = _add_months(start_year, start_month, offset)
        end_yr, end_mo = _add_months(yr, mo, 1)
        range_start = f"{yr:04d}-{mo:02d}-01"
        range_end = f"{end_yr:04d}-{end_mo:02d}-01"
        partition_name = f"{safe_table}_p{yr:04d}_{mo:02d}"
        ddl = (
            f"CREATE TABLE IF NOT EXISTS {partition_name} "
            f"PARTITION OF {safe_table}_partitioned "
            f"FOR VALUES FROM ('{range_start}') TO ('{range_end}');"
        )
        specs.append(
            PartitionSpec(
                parent_table=f"{safe_table}_partitioned",
                partition_name=partition_name,
                range_start=range_start,
                range_end=range_end,
                ddl=ddl,
            )
        )
    return specs


def build_partition_retention_plan(
    table_name: str,
    existing_partitions: list[str],
    keep_months: int,
    reference_date: date | None = None,
) -> dict[str, list[str]]:
    """Classify existing monthly partitions into retained and drop_candidates."""
    safe_table = _validate_identifier(table_name)
    if keep_months < 1:
        raise ValueError(f"keep_months must be >= 1, got {keep_months}")

    ref = reference_date or date.today()
    cutoff_year, cutoff_month = _add_months(ref.year, ref.month, -(keep_months - 1))
    cutoff_ym = (cutoff_year, cutoff_month)

    retained: list[str] = []
    drop_candidates: list[str] = []
    drop_ddl: list[str] = []

    for part_name in sorted(existing_partitions):
        match = _PARTITION_NAME_RE.match(part_name)
        if not match or match.group(1) != safe_table:
            continue
        part_ym = (int(match.group(2)), int(match.group(3)))
        if part_ym < cutoff_ym:
            drop_candidates.append(part_name)
            drop_ddl.append(f"DROP TABLE IF EXISTS {part_name};")
        else:
            retained.append(part_name)

    return {
        "retained": retained,
        "drop_candidates": drop_candidates,
        "drop_ddl": drop_ddl,
    }
