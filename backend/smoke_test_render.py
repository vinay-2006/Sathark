import asyncio
import httpx
import uuid
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ============================================================
# RENDER DEPLOYMENT URL
# ============================================================
BASE_URL = "https://sathark.onrender.com/api/v1"

# Render can take some time to wake up, so use a generous timeout.
TIMEOUT = 90.0


async def run_smoke_test():
    print("=" * 70)
    print("        SATHARK RENDER DEPLOYMENT SMOKE TEST")
    print("=" * 70)
    print(f"Base URL: {BASE_URL}")
    print("=" * 70)

    passed_count = 0
    total_count = 0

    token = None
    complaint_id = None
    incident_id = None

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:

        async def check(name, test_function):
            nonlocal passed_count, total_count

            total_count += 1

            try:
                result = await test_function()

                if result is True:
                    print(f"  ✔ PASS : {name}")
                    passed_count += 1

                else:
                    print(f"  ❌ FAIL : {name}")

            except Exception as e:
                print(f"  ❌ FAIL : {name}")
                print(f"           Exception: {type(e).__name__}: {e}")

        # ========================================================
        # 1. HEALTH
        # ========================================================

        async def test_health():
            url = f"{BASE_URL}/health/health"

            r = await client.get(url)

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:500]}")
                return False

            return True

        await check(
            "Health Endpoint (/health/health)",
            test_health
        )

        # ========================================================
        # 2. AUTHENTICATION - REGISTER + LOGIN
        # ========================================================

        headers = {}

        async def test_auth():
            nonlocal token, headers

            email = f"render_smoke_{uuid.uuid4().hex[:8]}@sathark.com"

            # -------------------------
            # REGISTER
            # -------------------------

            register_url = f"{BASE_URL}/auth/register"

            register_payload = {
                "name": "Render Smoke User",
                "email": email,
                "password": "Password123!",
                "role": "citizen"
            }

            r1 = await client.post(
                register_url,
                json=register_payload
            )

            if r1.status_code != 201:
                print(f"           Register status: {r1.status_code}")
                print(f"           Register response: {r1.text[:500]}")
                return False

            # -------------------------
            # LOGIN
            # -------------------------

            login_url = f"{BASE_URL}/auth/login"

            login_payload = {
                "email": email,
                "password": "Password123!"
            }

            r2 = await client.post(
                login_url,
                json=login_payload
            )

            if r2.status_code != 200:
                print(f"           Login status: {r2.status_code}")
                print(f"           Login response: {r2.text[:500]}")
                return False

            try:
                data = r2.json()

                token = data["data"]["access_token"]

            except Exception as e:
                print(f"           Could not extract JWT token: {e}")
                print(f"           Login response: {r2.text[:500]}")
                return False

            headers = {
                "Authorization": f"Bearer {token}"
            }

            return True

        await check(
            "Authentication (Register & Login JWT)",
            test_auth
        )

        # ========================================================
        # 3. COMPLAINTS - CREATE + LIST
        # ========================================================

        async def test_complaints():
            nonlocal complaint_id

            if not token:
                print("           Skipped because authentication failed.")
                return False

            create_url = f"{BASE_URL}/complaints/"

            complaint_payload = {
                "title": "Render Smoke Test Pothole MG Road",
                "text": "Deep pothole created during automated Render smoke test.",
                "category": "Roads",
                "latitude": 17.3850,
                "longitude": 78.4867,
                "address": "MG Road, Hyderabad"
            }

            r = await client.post(
                create_url,
                headers=headers,
                json=complaint_payload
            )

            if r.status_code != 201:
                print(f"           Create status: {r.status_code}")
                print(f"           Create response: {r.text[:500]}")
                return False

            try:
                complaint_id = r.json()["data"]["id"]
            except Exception as e:
                print(f"           Could not extract complaint ID: {e}")
                print(f"           Response: {r.text[:500]}")
                return False

            # -------------------------
            # LIST COMPLAINTS
            # -------------------------

            list_url = f"{BASE_URL}/complaints/"

            r_list = await client.get(
                list_url,
                headers=headers
            )

            if r_list.status_code != 200:
                print(f"           List status: {r_list.status_code}")
                print(f"           List response: {r_list.text[:500]}")
                return False

            try:
                data = r_list.json()["data"]

                if data["total"] < 1:
                    print("           Complaint list is empty.")
                    return False

            except Exception as e:
                print(f"           Invalid complaints response: {e}")
                print(f"           Response: {r_list.text[:500]}")
                return False

            return True

        await check(
            "Complaints Service (Create & List)",
            test_complaints
        )

        # ========================================================
        # 4. TRIAGE - GROQ NLP
        # ========================================================

        async def test_triage():
            url = f"{BASE_URL}/triage"

            payload = {
                "description": (
                    "Massive road cave-in near CBIT Gate "
                    "causing severe accidents."
                ),
                "category": "Roads"
            }

            r = await client.post(
                url,
                json=payload
            )

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:1000]}")
                return False

            try:
                data = r.json()

                if "severity" not in data:
                    print("           'severity' missing from response.")
                    print(f"           Response: {r.text[:1000]}")
                    return False

            except Exception as e:
                print(f"           Invalid JSON response: {e}")
                print(f"           Response: {r.text[:1000]}")
                return False

            return True

        await check(
            "Triage Service (Groq LLM Extraction)",
            test_triage
        )

        # ========================================================
        # 5. EMBEDDING + DUPLICATE DETECTION
        # ========================================================

        async def test_duplicate():
            url = f"{BASE_URL}/duplicate"

            payload = {
                "description": "Road damage near CBIT Gate",
                "category": "Roads",
                "latitude": 17.3850,
                "longitude": 78.4867
            }

            r = await client.post(
                url,
                json=payload
            )

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:1000]}")
                return False

            return True

        await check(
            "Embedding & Duplicate Search (Gemini 768d Vector)",
            test_duplicate
        )

        # ========================================================
        # 6. INCIDENTS - CREATE + GET
        # ========================================================

        async def test_incidents():
            nonlocal incident_id

            url = f"{BASE_URL}/incidents"

            payload = {
                "title": "Render Smoke Cluster Incident",
                "description": "Automated Render smoke test cluster incident",
                "category": "Roads",
                "address": "MG Road Corridor",
                "initial_complaint_id": str(uuid.uuid4())
            }

            r = await client.post(
                url,
                json=payload
            )

            if r.status_code != 201:
                print(f"           Create status: {r.status_code}")
                print(f"           Create response: {r.text[:1000]}")
                return False

            try:
                incident_id = r.json()["data"]["id"]
            except Exception as e:
                print(f"           Could not extract incident ID: {e}")
                print(f"           Response: {r.text[:1000]}")
                return False

            # -------------------------
            # GET INCIDENT
            # -------------------------

            get_url = f"{BASE_URL}/incidents/{incident_id}"

            r_get = await client.get(get_url)

            if r_get.status_code != 200:
                print(f"           Get status: {r_get.status_code}")
                print(f"           Get response: {r_get.text[:1000]}")
                return False

            return True

        await check(
            "Incidents Engine (Create & Get Detail)",
            test_incidents
        )

        # ========================================================
        # 7. DASHBOARD
        # ========================================================

        async def test_dashboard():
            url = f"{BASE_URL}/dashboard"

            r = await client.get(url)

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:1000]}")
                return False

            try:
                data = r.json()

                if "total_complaints" not in data:
                    print("           'total_complaints' missing.")
                    print(f"           Response: {r.text[:1000]}")
                    return False

            except Exception as e:
                print(f"           Invalid dashboard response: {e}")
                print(f"           Response: {r.text[:1000]}")
                return False

            return True

        await check(
            "Dashboard Service (Real Aggregates)",
            test_dashboard
        )

        # ========================================================
        # 8. NOTIFICATIONS
        # ========================================================

        async def test_notifications():
            if not token:
                print("           Skipped because authentication failed.")
                return False

            url = f"{BASE_URL}/notifications/"

            r = await client.get(
                url,
                headers=headers
            )

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:1000]}")
                return False

            return True

        await check(
            "Notifications Service (List)",
            test_notifications
        )

        # ========================================================
        # 9. TIMELINE
        # ========================================================

        async def test_timeline():
            if not complaint_id:
                print("           No complaint ID available.")
                return False

            url = f"{BASE_URL}/timeline/{complaint_id}"

            r = await client.get(
                url,
                headers=headers
            )

            if r.status_code != 200:
                print(f"           Status: {r.status_code}")
                print(f"           Response: {r.text[:1000]}")
                return False

            return True

        await check(
            "Timeline Events Feed",
            test_timeline
        )

    # ============================================================
    # FINAL SUMMARY
    # ============================================================

    print()
    print("=" * 70)
    print("                 SMOKE TEST SUMMARY")
    print("=" * 70)

    print(f"  Passed : {passed_count}/{total_count}")
    print(f"  Failed : {total_count - passed_count}/{total_count}")

    if passed_count == total_count:
        print()
        print("  🎉 ALL RENDER API SMOKE TESTS PASSED!")
        print("  Sathark backend is responding correctly.")
    else:
        print()
        print("  ⚠️ SOME TESTS FAILED.")
        print("  Check the failure details above.")

    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_smoke_test())