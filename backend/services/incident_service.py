# =============================================================================
# services.incident_service — Incident lifecycle service
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/modules/incidents/service.py
#       + Prioritization-Agent/Sathark/backend/modules/incidents/repository.py
#
# Merged into one service file. All imports adapted to Main's package paths:
#   modules.incidents.models  → models.incident
#   modules.incidents.*       → schemas.incident, models.priority_history
#   modules.timeline.*        → services.incident_timeline_service (inline)
#   core.database             → utils.database
#   core.constants            → core.constants
# =============================================================================

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Any, Sequence
from uuid import UUID

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.priority.agent import PriorityAgent
from agents.priority.constants import PriorityEngineConfig
from agents.priority.schemas import PriorityInput, PriorityOutput
from core.constants import TimelineEventType
from models.incident import Incident
from models.incident_timeline import IncidentTimeline
from models.complaint import Complaint
from models.notification import Notification
from models.priority_history import (
    PriorityHistoryCreate,
    PriorityHistoryResponse,
    save_history,
    get_history_by_incident,
)
from schemas.incident import (
    IncidentCreate,
    IncidentMergeRequest,
    IncidentResponse,
    IncidentDetail,
    IncidentTimelineEventResponse,
)
from utils.exceptions import NotFoundError


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------
class IncidentNotFoundError(NotFoundError):
    def __init__(self, incident_id: str = ""):
        message = f"Incident '{incident_id}' not found" if incident_id else "Incident not found"
        super().__init__(message=message, code="INCIDENT_NOT_FOUND")


# ---------------------------------------------------------------------------
# Repository helpers (inlined from Priority-Agent modules/incidents/repository.py)
# ---------------------------------------------------------------------------
async def _repo_create(db: AsyncSession, data: IncidentCreate) -> Incident:
    complaint_list = [data.initial_complaint_id] if data.initial_complaint_id else []
    evidence_dict = data.evidence_data or {}

    db_incident = Incident(
        title=data.title,
        description=data.description,
        category=data.category,
        latitude=data.location_lat,
        longitude=data.location_lng,
        address=data.address,
        ward=data.ward,
        complaint_count=len(complaint_list) if complaint_list else 1,
        complaint_ids=complaint_list,
        evidence_data=evidence_dict,
    )
    db.add(db_incident)
    await db.commit()
    await db.refresh(db_incident)
    return db_incident


async def _repo_get_by_id(db: AsyncSession, incident_id: UUID) -> Optional[Incident]:
    stmt = select(Incident).where(Incident.id == str(incident_id))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _repo_list_all(db: AsyncSession) -> Sequence[Incident]:
    stmt = select(Incident).order_by(Incident.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


async def _repo_attach_complaint(
    db: AsyncSession,
    incident: Incident,
    complaint_id: str,
    new_evidence: Optional[dict[str, Any]] = None,
) -> Incident:
    current_ids = list(incident.complaint_ids or [])
    if complaint_id not in current_ids:
        current_ids.append(complaint_id)

    incident.complaint_ids = current_ids
    incident.complaint_count = len(current_ids)

    if new_evidence:
        merged_evidence = dict(incident.evidence_data or {})
        for k, v in new_evidence.items():
            if v is not None:
                merged_evidence[k] = v
        incident.evidence_data = merged_evidence

    incident.updated_at = datetime.now(timezone.utc)
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


async def _repo_update_priority(
    db: AsyncSession, incident: Incident, score: float, level: str
) -> Incident:
    incident.priority_score = score
    incident.priority_level = level
    incident.updated_at = datetime.now(timezone.utc)
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


# ---------------------------------------------------------------------------
# Incident timeline helpers (inlined from Priority-Agent modules/timeline/)
# ---------------------------------------------------------------------------
async def _record_timeline_event(
    db: AsyncSession,
    incident_id: UUID,
    event_type: TimelineEventType,
    title: str,
    detail: Optional[dict[str, Any]] = None,
    actor: str = "SYSTEM",
) -> IncidentTimeline:
    db_event = IncidentTimeline(
        incident_id=str(incident_id),
        event_type=event_type.value if hasattr(event_type, "value") else str(event_type),
        title=title,
        detail=detail,
        actor=actor,
    )
    db.add(db_event)
    await db.commit()
    await db.refresh(db_event)
    return db_event


async def _get_incident_timeline(
    db: AsyncSession, incident_id: UUID
) -> Sequence[IncidentTimeline]:
    stmt = (
        select(IncidentTimeline)
        .where(IncidentTimeline.incident_id == str(incident_id))
        .order_by(IncidentTimeline.created_at.asc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()

# ---------------------------------------------------------------------------
# Priority helpers
# ---------------------------------------------------------------------------
def _compute_age_hours(created_at: datetime, now: Optional[datetime] = None) -> float:
    current_time = now or datetime.now(timezone.utc)
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    diff = (current_time - created_at).total_seconds() / 3600.0
    return round(max(0.0, diff), 2)


def _build_priority_input(incident: Incident) -> PriorityInput:
    ev = incident.evidence_data or {}

    sev_ev = ev.get("severity_evidence")
    if sev_ev is not None:
        sev_ev = str(sev_ev)

    infra_ev = ev.get("infrastructure_evidence")
    if infra_ev is not None and not isinstance(infra_ev, list):
        infra_ev = None

    signals_ev = ev.get("citizen_signals_evidence")
    if signals_ev is not None and not isinstance(signals_ev, list):
        signals_ev = None

    pub_impact_ev = ev.get("public_impact_evidence")
    if pub_impact_ev is not None and not isinstance(pub_impact_ev, dict):
        pub_impact_ev = None

    dup_growth_ev = ev.get("duplicate_growth_evidence")
    if dup_growth_ev is not None and not isinstance(dup_growth_ev, dict):
        dup_growth_ev = None

    nlp_conf = ev.get("nlp_confidence")
    if nlp_conf is not None:
        try:
            nlp_conf = float(nlp_conf)
        except (ValueError, TypeError):
            nlp_conf = None

    cv_conf = ev.get("cv_confidence")
    if cv_conf is not None:
        try:
            cv_conf = float(cv_conf)
        except (ValueError, TypeError):
            cv_conf = None

    return PriorityInput(
        incident_id=UUID(incident.id),
        category=incident.category,
        created_at=incident.created_at,
        severity_evidence=sev_ev,
        public_impact_evidence=pub_impact_ev,
        duplicate_growth_evidence=dup_growth_ev,
        infrastructure_evidence=infra_ev,
        citizen_signals_evidence=signals_ev,
        visual_severity_evidence=ev.get("visual_severity_evidence"),
        nlp_confidence=nlp_conf,
        cv_confidence=cv_conf,
    )


# ---------------------------------------------------------------------------
# Public Service API
# ---------------------------------------------------------------------------
class IncidentService:
    """Incident lifecycle service — create, merge, get, list, recalculate."""

    async def create_incident(
        self,
        db: AsyncSession,
        data: IncidentCreate,
        priority_config: Optional[PriorityEngineConfig] = None,
    ) -> IncidentResponse:
        # 1. Create Incident
        incident = await _repo_create(db, data)

        # 2. Record INCIDENT_CREATED timeline event
        await _record_timeline_event(
            db,
            incident_id=UUID(incident.id),
            event_type=TimelineEventType.INCIDENT_CREATED,
            title="Incident Created",
            detail={"initial_complaint_id": data.initial_complaint_id, "title": data.title},
        )

        # 3. Calculate Priority
        agent = PriorityAgent(config=priority_config)
        p_input = _build_priority_input(incident)
        p_output: PriorityOutput = await agent.process(p_input)

        old_score = incident.priority_score
        old_level = incident.priority_level

        incident = await _repo_update_priority(
            db, incident, p_output.final_score, p_output.priority_level
        )

        await _record_timeline_event(
            db,
            incident_id=UUID(incident.id),
            event_type=TimelineEventType.PRIORITY_CALCULATED,
            title=f"Priority Calculated: {p_output.priority_level} ({p_output.final_score})",
            detail={
                "final_score": p_output.final_score,
                "priority_level": p_output.priority_level,
                "confidence_summary": p_output.confidence_metadata.summary,
            },
            actor="PRIORITY_ENGINE",
        )

        await save_history(
            db,
            PriorityHistoryCreate(
                incident_id=incident.id,
                old_score=old_score,
                new_score=p_output.final_score,
                old_priority=old_level,
                new_priority=p_output.priority_level,
                factor_breakdown=[fb.model_dump() for fb in p_output.factor_breakdown],
                evidence_snapshot=p_output.evidence_snapshot,
                trigger="incident_created",
            ),
        )

        age_hours = _compute_age_hours(incident.created_at)
        res = IncidentResponse.model_validate(incident)
        res.age_hours = age_hours
        return res

    async def merge_complaint(
        self,
        db: AsyncSession,
        request: IncidentMergeRequest,
        priority_config: Optional[PriorityEngineConfig] = None,
    ) -> IncidentResponse:
        # 1. Fetch Incident
        incident = await _repo_get_by_id(db, request.incident_id)
        if not incident:
            raise IncidentNotFoundError(str(request.incident_id))

        old_score = incident.priority_score
        old_level = incident.priority_level

        # 2. Attach complaint & merge evidence
        incident = await _repo_attach_complaint(
            db, incident, request.complaint_id, request.evidence_data
        )

        # 3. Record COMPLAINT_MERGED timeline event
        await _record_timeline_event(
            db,
            incident_id=request.incident_id,
            event_type=TimelineEventType.COMPLAINT_MERGED,
            title=f"Complaint '{request.complaint_id}' Merged",
            detail={
                "complaint_id": request.complaint_id,
                "new_complaint_count": incident.complaint_count,
            },
        )

        # 4. Recalculate Priority using updated evidence
        agent = PriorityAgent(config=priority_config)
        p_input = _build_priority_input(incident)
        p_output: PriorityOutput = await agent.process(p_input)

        incident = await _repo_update_priority(
            db, incident, p_output.final_score, p_output.priority_level
        )

        event_type = (
            TimelineEventType.PRIORITY_CHANGED
            if (old_score is not None or old_level is not None)
            else TimelineEventType.PRIORITY_CALCULATED
        )

        await _record_timeline_event(
            db,
            incident_id=request.incident_id,
            event_type=event_type,
            title=f"Priority Recalculated: {p_output.priority_level} ({p_output.final_score})",
            detail={
                "old_score": old_score,
                "new_score": p_output.final_score,
                "old_priority": old_level,
                "new_priority": p_output.priority_level,
            },
            actor="PRIORITY_ENGINE",
        )

        await save_history(
            db,
            PriorityHistoryCreate(
                incident_id=incident.id,
                old_score=old_score,
                new_score=p_output.final_score,
                old_priority=old_level,
                new_priority=p_output.priority_level,
                factor_breakdown=[fb.model_dump() for fb in p_output.factor_breakdown],
                evidence_snapshot=p_output.evidence_snapshot,
                trigger="complaint_merged",
            ),
        )

        age_hours = _compute_age_hours(incident.created_at)
        res = IncidentResponse.model_validate(incident)
        res.age_hours = age_hours
        return res

    async def get_incident(self, db: AsyncSession, incident_id: UUID) -> IncidentDetail:
        incident = await _repo_get_by_id(db, incident_id)
        if not incident:
            raise IncidentNotFoundError(str(incident_id))

        timeline_events = await _get_incident_timeline(db, incident_id)
        history_records = await get_history_by_incident(db, str(incident_id))

        age_hours = _compute_age_hours(incident.created_at)
        base_res = IncidentResponse.model_validate(incident)
        base_res.age_hours = age_hours

        return IncidentDetail(
            **base_res.model_dump(),
            timeline=[IncidentTimelineEventResponse.model_validate(e) for e in timeline_events],
            priority_history=[PriorityHistoryResponse.model_validate(h) for h in history_records],
        )

    async def get_timeline(
        self,
        db: AsyncSession,
        incident_id: UUID,
        ) -> Sequence[IncidentTimeline]:
        return await _get_incident_timeline(db, incident_id)

    async def list_incidents(self, db: AsyncSession) -> list[IncidentResponse]:
        incidents = await _repo_list_all(db)
        now = datetime.now(timezone.utc)
        res_list = []
        for inc in incidents:
            res = IncidentResponse.model_validate(inc)
            res.age_hours = _compute_age_hours(inc.created_at, now)
            res_list.append(res)
        return res_list

    async def recalculate_incident_priority(
        self,
        db: AsyncSession,
        incident_id: UUID,
        trigger: str = "manual_recalculation",
        priority_config: Optional[PriorityEngineConfig] = None,
    ) -> PriorityOutput:
        incident = await _repo_get_by_id(db, incident_id)
        if not incident:
            raise IncidentNotFoundError(str(incident_id))

        old_score = incident.priority_score
        old_level = incident.priority_level

        agent = PriorityAgent(config=priority_config)
        p_input = _build_priority_input(incident)
        p_output: PriorityOutput = await agent.process(p_input)

        incident = await _repo_update_priority(
            db, incident, p_output.final_score, p_output.priority_level
        )

        event_type = (
            TimelineEventType.PRIORITY_CHANGED
            if (old_score is not None or old_level is not None)
            else TimelineEventType.PRIORITY_CALCULATED
        )

        await _record_timeline_event(
            db,
            incident_id=incident_id,
            event_type=event_type,
            title=f"Priority Recalculated: {p_output.priority_level} ({p_output.final_score})",
            detail={"trigger": trigger, "old_score": old_score, "new_score": p_output.final_score},
            actor="PRIORITY_ENGINE",
        )

        await save_history(
            db,
            PriorityHistoryCreate(
                incident_id=incident.id,
                old_score=old_score,
                new_score=p_output.final_score,
                old_priority=old_level,
                new_priority=p_output.priority_level,
                factor_breakdown=[fb.model_dump() for fb in p_output.factor_breakdown],
                evidence_snapshot=p_output.evidence_snapshot,
                trigger=trigger,
            ),
        )

        return p_output

    async def update_incident_status(
        self,
        db: AsyncSession,
        incident_id: UUID,
        status: str,
        note: Optional[str] = None,
        actor: str = "OFFICER",
    ) -> IncidentResponse:
        incident = await _repo_get_by_id(db, incident_id)
        if not incident:
            raise IncidentNotFoundError(str(incident_id))

        old_status = incident.status
        incident.status = status.upper()
        incident.updated_at = datetime.now(timezone.utc)
        db.add(incident)

        # 1. Record incident timeline event
        await _record_timeline_event(
            db,
            incident_id=incident_id,
            event_type=TimelineEventType.STATUS_CHANGED,
            title=f"Incident Status: {status.upper()}",
            detail={"old_status": old_status, "new_status": status.upper(), "note": note},
            actor=actor,
        )

        # 2. Update status of linked complaints & issue notifications
        complaint_ids = incident.complaint_ids or []
        if isinstance(complaint_ids, list):
            for cid in complaint_ids:
                try:
                    stmt = select(Complaint).where(Complaint.id == str(cid))
                    res = await db.execute(stmt)
                    c_obj = res.scalar_one_or_none()
                    if c_obj:
                        c_obj.status = status.lower()
                        c_obj.updated_at = datetime.now(timezone.utc)
                        db.add(c_obj)

                        noti = Notification(
                            user_id=c_obj.user_id,
                            title=f"Incident Status: {status.upper()}",
                            message=f"Incident '{incident.title}' affecting your complaint has been updated to '{status.upper()}'. {note or ''}".strip(),
                            type="status_update",
                            is_read=False
                        )
                        db.add(noti)
                except Exception as err:
                    logger.warning("Error updating linked complaint {}: {}", cid, err)

        await db.commit()
        await db.refresh(incident)

        age_hours = _compute_age_hours(incident.created_at)
        res = IncidentResponse.model_validate(incident)
        res.age_hours = age_hours
        return res

