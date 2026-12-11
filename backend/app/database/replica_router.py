"""Read-replica database session routing with automatic primary fallback."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import build_engine


class ReplicaRouter:
    """Routes write sessions to primary and read sessions to replica when healthy."""

    def __init__(self, primary_url: str, replica_url: str | None = None) -> None:
        self.primary_url = primary_url
        self.replica_url = replica_url.strip() if replica_url else None
        self.primary_engine: Engine = build_engine(primary_url)
        self.replica_engine: Engine | None = (
            build_engine(self.replica_url) if self.replica_url else None
        )
        self._primary_session_factory = sessionmaker(
            autocommit=False, autoflush=False, bind=self.primary_engine, class_=Session
        )
        self._replica_session_factory = (
            sessionmaker(
                autocommit=False, autoflush=False, bind=self.replica_engine, class_=Session
            )
            if self.replica_engine is not None
            else None
        )

    def _is_engine_healthy(self, engine: Engine | None) -> bool:
        if engine is None:
            return False
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False

    def select_read_target(self) -> tuple[str, sessionmaker[Session]]:
        """Select replica session factory if configured and healthy, else primary."""
        if self._replica_session_factory is not None and self._is_engine_healthy(
            self.replica_engine
        ):
            return "replica", self._replica_session_factory
        return "primary", self._primary_session_factory

    @contextmanager
    def write_session(self) -> Generator[Session, None, None]:
        """Yield a primary database session for write operations."""
        session = self._primary_session_factory()
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def read_session(self) -> Generator[Session, None, None]:
        """Yield a read session routed to replica when healthy, otherwise primary."""
        _target, factory = self.select_read_target()
        session = factory()
        try:
            yield session
        finally:
            session.close()

    def routing_status(self) -> dict[str, object]:
        """Return health and active read-routing target diagnostics."""
        primary_ok = self._is_engine_healthy(self.primary_engine)
        replica_configured = self.replica_engine is not None
        replica_ok = self._is_engine_healthy(self.replica_engine) if replica_configured else False
        active_read_target = "replica" if (replica_configured and replica_ok) else "primary"
        return {
            "primary_healthy": primary_ok,
            "replica_configured": replica_configured,
            "replica_healthy": replica_ok,
            "active_read_target": active_read_target,
        }

    def dispose(self) -> None:
        """Dispose primary and replica connection pools."""
        self.primary_engine.dispose()
        if self.replica_engine is not None:
            self.replica_engine.dispose()
