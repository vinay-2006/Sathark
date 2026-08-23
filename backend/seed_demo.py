import asyncio
import sys
import uuid
from datetime import datetime, timezone

sys.path.insert(0, ".")

from sqlalchemy import text
from utils.database import engine, async_session
from utils.security import hash_password
from models.user import User, UserRole
from models.complaint import Complaint
from models.incident import Incident
from models.incident_timeline import IncidentTimeline
from models.notification import Notification

DEMO_USERS = [
    {
        "name": "Ananya Sharma",
        "email": "user@sathark.in",
        "password": "User@123",
        "role": UserRole.CITIZEN.value,
        "phone": "+91 98765 43210",
    },
    {
        "name": "Inspector Rajesh Kumar",
        "email": "officer@sathark.in",
        "password": "Officer@123",
        "role": UserRole.OFFICER.value,
        "phone": "+91 98765 43211",
    },
    {
        "name": "System Administrator",
        "email": "admin@sathark.in",
        "password": "Admin@123",
        "role": UserRole.ADMIN.value,
        "phone": "+91 98765 43212",
    },
    {
        "name": "QA Tester",
        "email": "qa_manual_test@sathark.com",
        "password": "SecurePass123!",
        "role": UserRole.CITIZEN.value,
        "phone": "+91 98765 43213",
    },
]

DEMO_COMPLAINTS = [
    {
        "title": "Massive pothole on MG Road near CBIT Gate 1",
        "text": "Dangerous 2-foot wide pothole causing traffic slowdowns and bike skids during evening peak hours.",
        "category": "Roads",
        "status": "submitted",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "address": "MG Road, Near CBIT Main Gate, Hyderabad",
    },
    {
        "title": "Overflowing garbage dump outside Jubilee Hills Metro",
        "text": "Garbage has not been collected for 4 days. Foul smell spreading across metro station entrance.",
        "category": "Garbage",
        "status": "in_progress",
        "latitude": 17.4310,
        "longitude": 78.4070,
        "address": "Jubilee Hills Road No. 36, Hyderabad",
    },
    {
        "title": "Waterlogging under Gachibowli Flyover",
        "text": "Severe water accumulation after morning rain causing 3km gridlock.",
        "category": "Flood",
        "status": "assigned",
        "latitude": 17.4401,
        "longitude": 78.3489,
        "address": "Gachibowli Flyover Junction, Hyderabad",
    },
    {
        "title": "Broken transformer sparking near Hitec City Phase 2",
        "text": "Transformer creating loud sparks and intermittent power outages in Mindspace colony.",
        "category": "Electricity",
        "status": "submitted",
        "latitude": 17.4435,
        "longitude": 78.3772,
        "address": "Mindspace IT Park, Hitec City, Hyderabad",
    },
    {
        "title": "Contaminated water supply in Madhapur Ward 12",
        "text": "Tap water coming out muddy brown with chemical odor for past 24 hours.",
        "category": "Water Supply",
        "status": "in_progress",
        "latitude": 17.4483,
        "longitude": 78.3915,
        "address": "Street 4, Kavuri Hills, Madhapur, Hyderabad",
    },
    {
        "title": "Open manhole without warning barricade",
        "text": "Deep sewage manhole left uncovered right next to primary school entrance.",
        "category": "Drainage",
        "status": "submitted",
        "latitude": 17.4239,
        "longitude": 78.4510,
        "address": "Banjara Hills Road No. 12, Hyderabad",
    },
    {
        "title": "Fallen banyan tree blocking Kondapur main road",
        "text": "Storm felled a massive tree blocking both lanes toward Kothaguda x-roads.",
        "category": "Fallen Trees",
        "status": "resolved",
        "latitude": 17.4615,
        "longitude": 78.3672,
        "address": "Kondapur Main Road, Hyderabad",
    },
    {
        "title": "Streetlights not working along Outer Ring Road feeder",
        "text": "Complete stretch of 1.5km dark at night leading to safety concerns for commuters.",
        "category": "Streetlights",
        "status": "assigned",
        "latitude": 17.4120,
        "longitude": 78.4430,
        "address": "Financial District Feeder Road, Hyderabad",
    },
    {
        "title": "Stray cattle causing traffic hazard near Mehdipatnam",
        "text": "Herd of 10+ cattle roaming on busy bus route creating severe accident risks.",
        "category": "Public Safety",
        "status": "submitted",
        "latitude": 17.3950,
        "longitude": 78.4380,
        "address": "Mehdipatnam Bus Depot Circle, Hyderabad",
    },
    {
        "title": "Pipeline burst wasting drinking water in Kukatpally",
        "text": "High pressure pipe burst flooding colony road with gallons of treated water.",
        "category": "Water Leakage",
        "status": "in_progress",
        "latitude": 17.4849,
        "longitude": 78.4010,
        "address": "KPHB Phase 3, Kukatpally, Hyderabad",
    },
]

DEMO_INCIDENTS = [
    {
        "title": "Critical Infrastructure Failure: MG Road Potholes",
        "description": "Cluster of 3 severe road damage reports causing traffic bottlenecks.",
        "category": "Roads",
        "priority_level": "HIGH",
        "priority_score": 0.82,
        "status": "OPEN",
        "address": "MG Road Corridor, Hyderabad",
    },
    {
        "title": "Urban Flooding Hazard: Gachibowli Flyover",
        "description": "Stormwater drainage collapse resulting in major traffic standing water.",
        "category": "Flood",
        "priority_level": "CRITICAL",
        "priority_score": 0.94,
        "status": "OPEN",
        "address": "Gachibowli Junction, Hyderabad",
    },
    {
        "title": "Public Sanitation Risk: Jubilee Hills Overflow",
        "description": "Accumulated municipal solid waste blocking pedestrian walkways.",
        "category": "Garbage",
        "priority_level": "MEDIUM",
        "priority_score": 0.65,
        "status": "IN_PROGRESS",
        "address": "Jubilee Hills Ward 10, Hyderabad",
    },
    {
        "title": "Electrical Grid Instability: Mindspace Substation",
        "description": "High voltage transformer overheating incidents.",
        "category": "Electricity",
        "priority_level": "HIGH",
        "priority_score": 0.88,
        "status": "OPEN",
        "address": "Mindspace Sector 2, Hyderabad",
    },
    {
        "title": "Potable Water Contamination Event",
        "description": "Municipal pipeline seepage suspected in Madhapur sector.",
        "category": "Water Supply",
        "priority_level": "HIGH",
        "priority_score": 0.79,
        "status": "INVESTIGATING",
        "address": "Madhapur Ward 12, Hyderabad",
    },
]

async def seed():
    print("Starting SATHARK demo data seed...")
    async with async_session() as session:
        # Seed Users
        user_map = {}
        for u in DEMO_USERS:
            existing = (await session.execute(
                text(f"SELECT id FROM users WHERE email='{u['email']}'")
            )).scalar_one_or_none()
            if not existing:
                user_obj = User(
                    name=u["name"],
                    email=u["email"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"],
                    phone=u["phone"],
                    is_active=True
                )
                session.add(user_obj)
                await session.flush()
                user_map[u["role"]] = str(user_obj.id)
                print(f"Seeded User: {u['email']} ({u['role']})")
            else:
                user_map[u["role"]] = str(existing)

        citizen_id = user_map.get("citizen")

        # Seed Incidents
        incident_ids = []
        for inc in DEMO_INCIDENTS:
            inc_obj = Incident(
                title=inc["title"],
                description=inc["description"],
                category=inc["category"],
                priority_level=inc["priority_level"],
                priority_score=inc["priority_score"],
                status=inc["status"],
                address=inc["address"],
                complaint_count=2,
                evidence_data={"seeded": True}
            )
            session.add(inc_obj)
            await session.flush()
            incident_ids.append(str(inc_obj.id))

        # Seed Complaints
        for idx, c in enumerate(DEMO_COMPLAINTS):
            existing_c = (await session.execute(
                text("SELECT id FROM complaints WHERE title = :t"), {"t": c['title']}
            )).scalar_one_or_none()
            if not existing_c:
                assigned_inc_str = incident_ids[idx % len(incident_ids)]
                assigned_inc_uuid = uuid.UUID(assigned_inc_str)
                complaint_obj = Complaint(
                    user_id=uuid.UUID(citizen_id) if citizen_id else None,
                    title=c["title"],
                    text=c["text"],
                    category=c["category"],
                    status=c["status"],
                    latitude=c["latitude"],
                    longitude=c["longitude"],
                    address=c["address"],
                    incident_id=assigned_inc_uuid
                )
                session.add(complaint_obj)
                await session.flush()

                # Add Notification
                noti = Notification(
                    user_id=uuid.UUID(citizen_id) if citizen_id else None,
                    title=f"Complaint Status: {c['title'][:30]}...",
                    message=f"Your complaint has been updated to {c['status']}.",
                    type="status_update",
                    is_read=False
                )
                session.add(noti)

                # Add Timeline
                timeline = IncidentTimeline(
                    incident_id=assigned_inc_str,
                    event_type="COMPLAINT_LINKED",
                    title=f"Complaint Linked: {c['title'][:40]}",
                    detail={"status": c["status"], "category": c["category"]},
                    actor="AI Pipeline Engine"
                )
                session.add(timeline)

        await session.commit()
        print("Demo data successfully seeded!")

if __name__ == "__main__":
    asyncio.run(seed())
