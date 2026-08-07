import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from modules.complaints import service as complaint_service
from modules.complaints.schemas import ComplaintCreate
from modules.incidents import service as incident_service
from modules.incidents.schemas import IncidentCreate, IncidentMergeRequest
from agents.triage.agent import TriageAgent
from agents.triage.schemas import TriageInput, TriageOutput
from agents.priority.constants import PriorityEngineConfig
from pipeline.schemas import PipelineInput, PipelineOutput


class PipelineOrchestrator:
    """
    Pre-Incident Pipeline Orchestrator.
    Chains Complaint Ingestion -> Triage Agent -> Incident Engine (Create/Merge) -> Complaint Linking.
    Contains no scoring logic or business rules of its own.
    """

    async def run(
        self,
        db: AsyncSession,
        input_data: PipelineInput,
        priority_config: Optional[PriorityEngineConfig] = None,
    ) -> PipelineOutput:
        cfg = priority_config or input_data.priority_config

        # 1. Ingest Complaint via Complaint Service
        c_create = ComplaintCreate(
            title=input_data.title,
            description=input_data.description,
            category=input_data.category,
            location_lat=input_data.location_lat,
            location_lng=input_data.location_lng,
            address=input_data.address,
            ward=input_data.ward,
            images=input_data.images or [],
            raw_evidence=input_data.raw_evidence or {},
        )
        complaint = await complaint_service.create_complaint(db, c_create)

        # 2. Execute Triage Agent
        t_input = TriageInput(
            complaint_id=complaint.id,
            title=complaint.title,
            description=complaint.description,
            category=complaint.category,
            location_lat=complaint.location_lat,
            location_lng=complaint.location_lng,
            address=complaint.address,
            ward=complaint.ward,
            target_incident_id=input_data.target_incident_id,
            raw_evidence=input_data.raw_evidence or {},
        )
        triage_agent = TriageAgent()
        triage_out: TriageOutput = await triage_agent.process(t_input)

        # 3. Create or Merge Incident via Incident Service
        if triage_out.action == "MERGE" and triage_out.target_incident_id:
            inc_merge = IncidentMergeRequest(
                incident_id=triage_out.target_incident_id,
                complaint_id=str(complaint.id),
                evidence_data=triage_out.mapped_evidence_data,
            )
            incident = await incident_service.merge_complaint(db, inc_merge, priority_config=cfg)
        else:
            inc_create = IncidentCreate(
                title=complaint.title,
                description=complaint.description,
                category=complaint.category,
                location_lat=complaint.location_lat,
                location_lng=complaint.location_lng,
                address=complaint.address,
                ward=complaint.ward,
                initial_complaint_id=str(complaint.id),
                evidence_data=triage_out.mapped_evidence_data,
            )
            incident = await incident_service.create_incident(db, inc_create, priority_config=cfg)

        # 4. Link Complaint to Incident via Complaint Service
        updated_complaint = await complaint_service.link_complaint_to_incident(
            db, complaint.id, uuid.UUID(str(incident.id))
        )

        return PipelineOutput(
            complaint=updated_complaint,
            triage=triage_out,
            incident=incident,
        )
