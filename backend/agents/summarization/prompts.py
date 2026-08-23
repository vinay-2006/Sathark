"""Prompt templates and builder functions for the Sathark Summarization Agent."""

from datetime import datetime, timezone
from typing import Tuple
from .schemas import SummarizationInput

SYSTEM_PROMPT = """You are a government incident summarization officer. Your task is to generate concise, factual summaries of civic incidents for government officers.

RULES — YOU MUST FOLLOW ALL:
1. Maximum 120 words. Be concise.
2. Mention the exact complaint count from the data provided.
3. Identify and state the single major issue.
4. Describe the public impact (affected population, safety risk, disruption).
5. If visual evidence (CV results) exists, mention key findings with confidence.
6. State the incident age (how long it has been open).
7. State the current status and priority.
8. Use professional, officer-friendly language. No jargon.
9. NEVER fabricate, infer, or hallucinate information not present in the input.
10. If a data field is missing or empty, do NOT mention it. Skip silently.
11. Use only the facts provided. If unsure, omit rather than guess.
12. Do NOT include complaint IDs, internal system IDs, or timestamps in prose.
13. Write in third person. No "I" or "we"."""


def compute_incident_age(created_at_str: str) -> str:
    """Calculates human-readable incident age from ISO 8601 string."""
    try:
        # Handle ISO strings with Z or timezone offset
        clean_str = created_at_str.replace("Z", "+00:00")
        created_at = datetime.fromisoformat(clean_str)
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        diff = now - created_at

        total_seconds = max(0, int(diff.total_seconds()))
        days = total_seconds // 86400
        hours = (total_seconds % 86400) // 3600
        minutes = (total_seconds % 3600) // 60

        if days > 0:
            return f"{days} day{'s' if days > 1 else ''}"
        elif hours > 0:
            return f"{hours} hour{'s' if hours > 1 else ''}"
        elif minutes > 0:
            return f"{minutes} minute{'s' if minutes > 1 else ''}"
        else:
            return "just reported"
    except Exception:
        return "recently created"


def build_summarization_prompt(input_data: SummarizationInput) -> Tuple[str, str]:
    """Builds system and user prompts for Groq Llama-3.1-8B-Instant.

    Truncates complaints to 20 most recent and triage summaries to top 10.
    Omits empty sections automatically.
    """
    age_str = compute_incident_age(input_data.created_at)

    lines = [
        "Summarize the following incident for a government officer.",
        "",
        "INCIDENT DATA:",
        f"- Incident ID: {input_data.incident_id}",
        f"- Category: {input_data.category}",
        f"- Status: {input_data.current_status}",
    ]

    if input_data.priority_explanation and input_data.priority_explanation.strip():
        lines.append(f"- Priority: {input_data.priority} — Reason: {input_data.priority_explanation.strip()}")
    else:
        lines.append(f"- Priority: {input_data.priority}")

    lines.append(f"- Total Complaints: {input_data.complaint_count}")
    lines.append(f"- Incident Age: {age_str}")
    lines.append("")

    # Process complaints (truncate if > 20)
    complaints = input_data.complaints
    lines.append("COMPLAINT DESCRIPTIONS:")
    if len(complaints) > 20:
        recent_complaints = complaints[-20:]
        omitted_count = len(complaints) - 20
        lines.append(f"[{omitted_count} earlier complaints omitted for brevity]")
        for c in recent_complaints:
            loc_part = f" (Location: {c.location})" if c.location else ""
            lines.append(f"- [{c.submitted_at}]{loc_part} {c.description.strip()}")
    else:
        for c in complaints:
            loc_part = f" (Location: {c.location})" if c.location else ""
            lines.append(f"- [{c.submitted_at}]{loc_part} {c.description.strip()}")
    lines.append("")

    # Process triage summaries (omit if empty, truncate to 10 if long)
    if input_data.triage_summaries:
        lines.append("TRIAGE ANALYSIS:")
        triage_items = input_data.triage_summaries[:10]
        for t in triage_items:
            issues_str = ", ".join(t.key_issues) if t.key_issues else "N/A"
            affected_str = f" | Affected: {t.affected_population}" if t.affected_population else ""
            lines.append(f"- Severity: {t.severity} | Issues: {issues_str}{affected_str}")
        lines.append("")

    # Process CV results (omit if empty)
    if input_data.cv_results:
        lines.append("VISUAL EVIDENCE (Computer Vision):")
        for cv in input_data.cv_results:
            conf_pct = int(round(cv.confidence * 100))
            lines.append(f"- Detected: {cv.detection_type} ({conf_pct}% confidence) — {cv.description.strip()}")
        lines.append("")

    # Process timeline
    lines.append("TIMELINE (most recent first):")
    for tl in input_data.timeline:
        lines.append(f"- [{tl.timestamp}] {tl.event_type}: {tl.description.strip()}")
    lines.append("")

    lines.append("Generate a summary following all system rules. Output ONLY the summary text.")

    user_prompt = "\n".join(lines)
    return SYSTEM_PROMPT, user_prompt
