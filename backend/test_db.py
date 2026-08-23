import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from config.settings import get_settings


async def test_database():
    settings = get_settings()

    engine = create_async_engine(settings.database_url)

    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            print("DATABASE CONNECTION SUCCESSFUL")
            print("Result:", result.scalar())

    except Exception as e:
        print("DATABASE CONNECTION FAILED")
        print(type(e).__name__)
        print(e)

    finally:
        await engine.dispose()


asyncio.run(test_database())