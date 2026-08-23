import asyncio
import httpx

async def test():
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            "http://localhost:8000/api/v1/triage",
            json={
                "description": "Massive road cave-in near CBIT Gate causing severe accidents.",
                "category": "Roads"
            }
        )

        print("STATUS:", r.status_code)
        print("TEXT:", r.text)

        try:
            print("JSON:", r.json())
            print("HAS SEVERITY:", "severity" in r.json())
        except Exception as e:
            print("JSON ERROR:", e)

asyncio.run(test())
