"""Audit log API endpoints."""

from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from ..database import get_db
from ..models.audit import AuditLog

router = APIRouter()


class AuditLogResponse(BaseModel):
    """Schema for audit log response."""

    id: str
    session_id: str
    event_type: str
    data: dict
    timestamp: datetime

    class Config:
        from_attributes = True


class AuditLogList(BaseModel):
    """Schema for list of audit logs."""

    items: list[AuditLogResponse]
    total: int


@router.get("/audit", response_model=AuditLogList)
async def list_audit_logs(
    session_id: str | None = None,
    event_type: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List audit logs with optional filtering."""
    query = select(AuditLog)

    if session_id:
        query = query.where(AuditLog.session_id == session_id)
    if event_type:
        query = query.where(AuditLog.event_type == event_type)

    query = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    # Count query
    count_query = select(func.count()).select_from(AuditLog)
    if session_id:
        count_query = count_query.where(AuditLog.session_id == session_id)
    if event_type:
        count_query = count_query.where(AuditLog.event_type == event_type)

    count_result = await db.execute(count_query)
    total = count_result.scalar()

    return AuditLogList(
        items=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
    )


@router.get("/audit/{log_id}", response_model=AuditLogResponse)
async def get_audit_log(
    log_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific audit log entry."""
    result = await db.execute(select(AuditLog).where(AuditLog.id == log_id))
    log = result.scalar_one_or_none()

    if not log:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audit log with id '{log_id}' not found",
        )

    return AuditLogResponse.model_validate(log)


async def log_audit_event(
    session_id: str,
    event_type: str,
    data: dict,
    db: AsyncSession | None = None,
) -> AuditLog:
    """Log an audit event.

    Args:
        session_id: Session identifier.
        event_type: Type of event (query, plan, execution, result, cost_alert).
        data: Event data.
        db: Optional database session.

    Returns:
        Created audit log entry.
    """
    from ..database import async_session_maker

    if db is None:
        async with async_session_maker() as db:
            log = AuditLog(
                session_id=session_id,
                event_type=event_type,
                data=data,
            )
            db.add(log)
            await db.commit()
            await db.refresh(log)
            return log
    else:
        log = AuditLog(
            session_id=session_id,
            event_type=event_type,
            data=data,
        )
        db.add(log)
        await db.flush()
        return log
