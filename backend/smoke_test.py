import asyncio
import sys
import httpx
import uuid
from sqlalchemy import text

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_URL = "http://localhost:8000/api/v1"

async def run_smoke_test():
    print("=" * 60)
    print("      SATHARK SYSTEM SMOKE TEST & DB VERIFICATION")
    print("=" * 60)

    client = httpx.AsyncClient(timeout=60.0)
    passed_count = 0
    total_count = 0

    async def check(name, coro):
        nonlocal passed_count, total_count
        total_count += 1
        try:
            res = await coro
            if res:
                print(f"  ✔ PASS : {name}")
                passed_count += 1
            else:
                print(f"  ❌ FAIL : {name}")
        except Exception as e:
            print(f"  ❌ FAIL : {name} ({e})")

    # 1. Health
    async def test_health():
        r = await client.get(f"{BASE_URL}/health/health")
        return r.status_code == 200

    await check("Health Endpoint (/health/health)", test_health())

    # 2. Auth - Register & Login
    token = None
    async def test_auth():
        nonlocal token
        email = f"smoke_{uuid.uuid4().hex[:6]}@sathark.com"
        r1 = await client.post(f"{BASE_URL}/auth/register", json={
            "name": "Smoke User", "email": email, "password": "Password123!", "role": "citizen"
        })
        if r1.status_code != 201: return False

        r2 = await client.post(f"{BASE_URL}/auth/login", json={
            "email": email, "password": "Password123!"
        })
        if r2.status_code != 200: return False
        token = r2.json()["data"]["access_token"]
        return True

    await check("Authentication (Register & Login JWT)", test_auth())
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    # 3. Complaints Creation & Retrieval
    complaint_id = None
    async def test_complaints():
        nonlocal complaint_id
        r = await client.post(f"{BASE_URL}/complaints/", headers=headers, json={
            "title": "Smoke Test Pothole MG Road",
            "text": "Deep pothole created during automated smoke test run.",
            "category": "Roads",
            "latitude": 17.3850,
            "longitude": 78.4867,
            "address": "MG Road, Hyderabad",
        })
        if r.status_code != 201: return False
        complaint_id = r.json()["data"]["id"]

        r_list = await client.get(f"{BASE_URL}/complaints/", headers=headers)
        return r_list.status_code == 200 and r_list.json()["data"]["total"] >= 1

    await check("Complaints Service (Create & List)", test_complaints())

    # 4. Triage (Groq NLP)
    async def test_triage():
        r = await client.post(f"{BASE_URL}/triage", json={
            "description": "Massive road cave-in near CBIT Gate causing severe accidents.",
            "category": "Roads"
        })
        return r.status_code == 200 and "severity" in r.json()

    await check("Triage Service (Groq LLM Extraction)", test_triage())

    # 5. Embedding & Duplicate Detection
    async def test_duplicate():
        r = await client.post(f"{BASE_URL}/duplicate", json={
            "description": "Road damage near CBIT Gate",
            "category": "Roads",
            "latitude": 17.3850,
            "longitude": 78.4867
        })
        return r.status_code == 200

    await check("Embedding & Duplicate Search (Gemini 768d Vector)", test_duplicate())

    # 6. CV Service
    async def test_cv():
        from services.cv_service import CVService
        cv = CVService()
        return cv.available and cv.predict("test.jpg", "Electricity") is None

    await check("Computer Vision Service (YOLO Category Routing)", test_cv())

    # 7. Incidents Management
    incident_id = None
    async def test_incidents():
        nonlocal incident_id
        r = await client.post(f"{BASE_URL}/incidents", json={
            "title": "Smoke Cluster Incident",
            "description": "Automated smoke test cluster incident",
            "category": "Roads",
            "address": "MG Road Corridor",
            "initial_complaint_id": str(uuid.uuid4())
        })
        if r.status_code != 201: return False
        incident_id = r.json()["data"]["id"]

        r_get = await client.get(f"{BASE_URL}/incidents/{incident_id}")
        return r_get.status_code == 200

    await check("Incidents Engine (Create & Get Detail)", test_incidents())

    # 8. Dashboard
    async def test_dashboard():
        r = await client.get(f"{BASE_URL}/dashboard")
        return r.status_code == 200 and "total_complaints" in r.json()

    await check("Dashboard Service (Real Aggregates)", test_dashboard())

    # 9. Notifications
    async def test_notifications():
        r = await client.get(f"{BASE_URL}/notifications/", headers=headers)
        return r.status_code == 200

    await check("Notifications Service (List)", test_notifications())

    # 10. Timeline
    async def test_timeline():
        if not complaint_id: return False
        r = await client.get(f"{BASE_URL}/timeline/{complaint_id}", headers=headers)
        return r.status_code == 200

    await check("Timeline Events Feed", test_timeline())

    # 11. DB Persistence Verification
    async def test_db_persistence():
        from utils.database import async_session
        async with async_session() as session:
            c_res = await session.execute(text(f"SELECT count(*) FROM complaints"))
            i_res = await session.execute(text(f"SELECT count(*) FROM incidents"))
            u_res = await session.execute(text(f"SELECT count(*) FROM users"))
            return c_res.scalar() > 0 and i_res.scalar() > 0 and u_res.scalar() > 0

    await check("Database Persistence & Schema Integrity", test_db_persistence())

    print("=" * 60)
    print(f"      SMOKE TEST SUMMARY: {passed_count}/{total_count} PASSED")
    print("=" * 60)

    await client.aclose()

if __name__ == "__main__":
    asyncio.run(run_smoke_test())
