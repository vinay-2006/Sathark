import asyncio

from groq import AsyncGroq
from config import get_settings


async def main():
    settings = get_settings()

    client = AsyncGroq(
        api_key=settings.groq_api_key
    )

    try:
        models = await client.models.list()

        print("AVAILABLE GROQ MODELS:")
        for model in models.data:
            print(model.id)

    except Exception as e:
        print("FAILED TO LIST MODELS")
        print(type(e).__name__)
        print(e)

    finally:
        await client.close()


asyncio.run(main())