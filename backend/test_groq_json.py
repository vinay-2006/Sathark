import asyncio

from groq import AsyncGroq
from config import get_settings


async def main():
    settings = get_settings()

    client = AsyncGroq(
        api_key=settings.groq_api_key
    )

    response = await client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Return only valid JSON with exactly these fields: "
                    "severity, entities, landmarks, keywords, summary. "
                    "The response must be a JSON object."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Category: Roads\n"
                    "Complaint: Massive road cave-in near CBIT Gate "
                    "causing severe accidents."
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=512,
    )

    print("SUCCESS")
    print(response.choices[0].message.content)


asyncio.run(main())