"""Mock / Stub LLM provider implementation for testing and offline development."""

from typing import Optional
from .providers import LLMProvider
from .exceptions import ProviderError


class StubLLMProvider(LLMProvider):
    """Stub LLM Provider returning deterministic, schema-compliant summaries for testing."""

    def __init__(
        self,
        canned_summary: Optional[str] = None,
        should_fail: bool = False,
        failure_message: str = "Simulated provider failure",
    ) -> None:
        """Initialize the Stub Provider.

        Args:
            canned_summary: Optional custom response to return.
            should_fail: If True, raises ProviderError to test retries and fallback.
            failure_message: Error message when failure is simulated.
        """
        self.canned_summary = canned_summary
        self.should_fail = should_fail
        self.failure_message = failure_message
        self.call_count = 0

    async def generate_summary(self, system_prompt: str, user_prompt: str) -> str:
        """Returns canned summary or generates a mock officer summary based on prompt data."""
        self.call_count += 1

        if self.should_fail:
            raise ProviderError(self.failure_message, details={"call_count": self.call_count})

        if self.canned_summary:
            return self.canned_summary

        # Extract basic info from prompt if available for a realistic mock response
        complaint_count_str = "multiple"
        if "Total Complaints: " in user_prompt:
            complaint_count_str = user_prompt.split("Total Complaints: ")[1].split("\n")[0].strip()

        incident_id = "INCIDENT"
        if "- Incident ID: " in user_prompt:
            incident_id = user_prompt.split("- Incident ID: ")[1].split("\n")[0].strip()

        category = "civic issue"
        if "- Category: " in user_prompt:
            category = user_prompt.split("- Category: ")[1].split("\n")[0].strip()

        status = "open"
        if "- Status: " in user_prompt:
            status = user_prompt.split("- Status: ")[1].split("\n")[0].strip()

        priority = "high"
        if "- Priority: " in user_prompt:
            priority = user_prompt.split("- Priority: ")[1].split("\n")[0].strip().split(" ")[0]

        has_cv = "VISUAL EVIDENCE" in user_prompt

        cv_clause = (
            " Computer vision detections confirm physical damage with high confidence."
            if has_cv
            else ""
        )

        return (
            f"Incident {incident_id} involves {complaint_count_str} complaints reporting severe {category.lower()}. "
            f"The major issue involves infrastructure disruption causing public safety risk and traffic delays to local residents.{cv_clause} "
            f"The incident has been open recently and is classified as {priority} priority. Current status: {status}."
        )
