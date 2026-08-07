from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from agents.priority.agent import PriorityAgent
from agents.priority.constants import PriorityEngineConfig
from agents.priority.schemas import PriorityInput, PriorityOutput
from modules.incidents import repository, priority_history
from modules.incidents.exceptions import IncidentNotFoundError
from modules.incidents.models import Incident
from modules.incidents.priority_history import PriorityHistoryCreate, PriorityHistoryResponse
from modules.incidents.schemas import (
    IncidentCreate,
    IncidentMergeRequest,
    IncidentResponse,
    IncidentDetail,
)
from modules.timeline.constants import TimelineEventType
from modules.timeline.schemas import TimelineEventCreate, TimelineEventResponse
from modules.timeline.service import record_event, get_incident_timeline


def _compute_age_hours(created_at: datetime, now: Optional[datetime] = None) -> float:
    current_time = now or datetime.now(timezone.utc)
    # Ensure created_at timezone awareness matching current_time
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


async def create_incident(
    db: AsyncSession,
    data: IncidentCreate,
    priority_config: Optional[PriorityEngineConfig] = None,
) -> IncidentResponse:
    # 1. Create Incident
    incident = await repository.create(db, data)

    # 2. Record INCIDENT_CREATED timeline event
    await record_event(
        db,
        TimelineEventCreate(
            incident_id=UUID(incident.id),
            event_type=TimelineEventType.INCIDENT_CREATED,
            title="Incident Created",
            detail={"initial_complaint_id": data.initial_complaint_id, "title": data.title},
            actor="SYSTEM",
        ),
    )

    # 3. Calculate Priority on Incident creation
    agent = PriorityAgent(config=priority_config)
    p_input = _build_priority_input(incident)
    p_output: PriorityOutput = await agent.process(p_input)

    old_score = incident.priority_score
    old_level = incident.priority_level

    incident = await repository.update_priority(
        db, incident, p_output.final_score, p_output.priority_level
    )

    await record_event(
        db,
        TimelineEventCreate(
            incident_id=UUID(incident.id),
            event_type=TimelineEventType.PRIORITY_CALCULATED,
            title=f"Priority Calculated: {p_output.priority_level} ({p_output.final_score})",
            detail={
                "final_score": p_output.final_score,
                "priority_level": p_output.priority_level,
                "confidence_summary": p_output.confidence_metadata.summary,
            },
            actor="PRIORITY_ENGINE",
        ),
    )

    await priority_history.save_history(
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
    db: AsyncSession,
    request: IncidentMergeRequest,
    priority_config: Optional[PriorityEngineConfig] = None,
) -> IncidentResponse:
    # 1. Fetch Incident
    incident = await repository.get_by_id(db, request.incident_id)
    if not incident:
        raise IncidentNotFoundError(str(request.incident_id))

    old_score = incident.priority_score
    old_level = incident.priority_level

    # 2. Attach complaint & merge evidence
    incident = await repository.attach_complaint(
        db, incident, request.complaint_id, request.evidence_data
    )

    # 3. Record COMPLAINT_MERGED timeline event
    await record_event(
        db,
        TimelineEventCreate(
            incident_id=request.incident_id,
            event_type=TimelineEventType.COMPLAINT_MERGED,
            title=f"Complaint '{request.complaint_id}' Merged",
            detail={
                "complaint_id": request.complaint_id,
                "new_complaint_count": incident.complaint_count,
            },
            actor="SYSTEM",
        ),
    )

    # 4. Recalculate Priority using updated evidence
    agent = PriorityAgent(config=priority_config)
    p_input = _build_priority_input(incident)
    p_output: PriorityOutput = await agent.process(p_input)

    incident = await repository.update_priority(
        db, incident, p_output.final_score, p_output.priority_level
    )

    event_type = (
        TimelineEventType.PRIORITY_CHANGED
        if (old_score is not None or old_level is not None)
        else TimelineEventType.PRIORITY_CALCULATED
    )

    await record_event(
        db,
        TimelineEventCreate(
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
        ),
    )

    await priority_history.save_history(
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


async def get_incident(db: AsyncSession, incident_id: UUID) -> IncidentDetail:
    incident = await repository.get_by_id(db, incident_id)
    if not incident:
        raise IncidentNotFoundError(str(incident_id))

    timeline_events = await get_incident_timeline(db, incident_id)
    history_records = await priority_history.get_history_by_incident(db, str(incident_id))

    age_hours = _compute_age_hours(incident.created_at)
    base_res = IncidentResponse.model_validate(incident)
    base_res.age_hours = age_hours

    return IncidentDetail(
        **base_res.model_dump(),
        timeline=timeline_events,
        priority_history=[PriorityHistoryResponse.model_validate(h) for h in history_records],
    )


async def list_incidents(db: AsyncSession) -> list[IncidentResponse]:
    incidents = await repository.list_all(db)
    now = datetime.now(timezone.utc)
    res_list = []
    for inc in incidents:
        res = IncidentResponse.model_validate(inc)
        res.age_hours = _compute_age_hours(inc.created_at, now)
        res_list.append(res)
    return res_list


async def recalculate_incident_priority(
    db: AsyncSession,
    incident_id: UUID,
    trigger: str = "manual_recalculation",
    priority_config: Optional[PriorityEngineConfig] = None,
) -> PriorityOutput:
    incident = await repository.get_by_id(db, incident_id)
    if not incident:
        raise IncidentNotFoundError(str(incident_id))

    old_score = incident.priority_score
    old_level = incident.priority_level

    agent = PriorityAgent(config=priority_config)
    p_input = _build_priority_input(incident)
    p_output: PriorityOutput = await agent.process(p_input)

    incident = await repository.update_priority(
        db, incident, p_output.final_score, p_output.priority_level
    )

    event_type = (
        TimelineEventType.PRIORITY_CHANGED
        if (old_score is not None or old_level is not None)
        else TimelineEventType.PRIORITY_CALCULATED
    )

    await record_event(
        db,
        TimelineEventCreate(
            incident_id=incident_id,
            event_type=event_type,
            title=f"Priority Recalculated: {p_output.priority_level} ({p_output.final_score})",
            detail={"trigger": trigger, "old_score": old_score, "new_score": p_output.final_score},
            actor="PRIORITY_ENGINE",
        ),
    )

    await priority_history.save_history(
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
