import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from modules.complaints.schemas import ComplaintCreate, ComplaintUpdateStatus
from modules.complaints.service import (
    create_complaint,
    get_complaint,
    list_complaints,
    update_complaint_status,
    link_complaint_to_incident,
)
from modules.complaints.exceptions import ComplaintNotFoundError
from modules.complaints.constants import ComplaintStatus


@pytest.mark.asyncio
async def test_complaint_crud_lifecycle(db_session: AsyncSession):
    # 1. Create Complaint
    c_data = ComplaintCreate(
        title="Open Pothole on Main St",
        description="Hazardous hole near crosswalk",
        category="Roads",
        location_lat=17.4450,
        location_lng=78.3800,
        address="123 Main St",
        ward="Ward 12",
        images=["http://img.com/pothole1.jpg"],
        raw_evidence={"severity": "HIGH", "confidence": 0.90},
    )

    created = await create_complaint(db_session, c_data)

    assert created.id is not None
    assert created.reference_number.startswith("CMP-")
    assert created.title == "Open Pothole on Main St"
    assert created.status == "NEW"
    assert created.incident_id is None
    assert created.raw_evidence["severity"] == "HIGH"

    # 2. Get Complaint
    fetched = await get_complaint(db_session, created.id)
    assert fetched.id == created.id
    assert fetched.reference_number == created.reference_number

    # 3. List Complaints
    all_c = await list_complaints(db_session)
    assert len(all_c) >= 1
    assert any(c.id == created.id for c in all_c)

    # 4. Update Status
    status_update = ComplaintUpdateStatus(status=ComplaintStatus.IN_PROGRESS)
    updated = await update_complaint_status(db_session, created.id, status_update)
    assert updated.status == "IN_PROGRESS"

    # 5. Link to Incident
    fake_inc_id = uuid.uuid4()
    linked = await link_complaint_to_incident(db_session, created.id, fake_inc_id)
    assert linked.incident_id == fake_inc_id


@pytest.mark.asyncio
async def test_get_nonexistent_complaint_raises_error(db_session: AsyncSession):
    fake_id = uuid.uuid4()
    with pytest.raises(ComplaintNotFoundError):
        await get_complaint(db_session, fake_id)
