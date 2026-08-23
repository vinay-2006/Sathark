# =============================================================================
# core.constants — Domain enumerations
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/core/constants.py
# Moved as-is — these are the canonical domain enums from the PRD.
# =============================================================================

from enum import Enum


class UserRole(str, Enum):
    CITIZEN = "citizen"
    OFFICER = "officer"
    ADMIN = "admin"


class ComplaintStatus(str, Enum):
    NEW = "NEW"
    UNDER_REVIEW = "UNDER_REVIEW"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    UNDER_REVIEW = "UNDER_REVIEW"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Category(str, Enum):
    ROADS = "Roads"
    GARBAGE = "Garbage"
    DRAINAGE = "Drainage"
    WATER_SUPPLY = "Water Supply"
    ELECTRICITY = "Electricity"
    WATER_LEAKAGE = "Water Leakage"
    STREETLIGHTS = "Streetlights"
    PUBLIC_SAFETY = "Public Safety"
    FLOOD = "Flood"
    FIRE = "Fire"
    FALLEN_TREES = "Fallen Trees"
    DISASTER = "Disaster"
    OTHERS = "Others"


class PriorityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TimelineEventType(str, Enum):
    """Incident-level timeline event types."""
    INCIDENT_CREATED = "INCIDENT_CREATED"
    COMPLAINT_MERGED = "COMPLAINT_MERGED"
    PRIORITY_CALCULATED = "PRIORITY_CALCULATED"
    PRIORITY_CHANGED = "PRIORITY_CHANGED"
    STATUS_CHANGED = "STATUS_CHANGED"
