import asyncio

from agents.nlp.agent import NLPAgent
from agents.nlp.groq_provider import GroqProvider


async def test_groq():
    print("=" * 60)
    print("GROQ TRIAGE TEST")
    print("=" * 60)

    try:
        provider = GroqProvider()
        agent = NLPAgent(provider=provider)

        print("Calling Groq triage...")

        result = await agent.triage(
            description="Huge pothole near CBIT Main Gate. Two bikes have already slipped.",
            category="Roads",
        )

        print("\nSUCCESS")
        print(result.model_dump_json(indent=2))

    except Exception as e:
        print("\nFAILED")
        print("Exception:", type(e).__name__)
        print("Details:", str(e))

    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_groq())