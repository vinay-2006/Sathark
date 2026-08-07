from core.exceptions import NotFoundError


class IncidentNotFoundError(NotFoundError):
    def __init__(self, incident_id: str = ""):
        message = f"Incident '{incident_id}' not found" if incident_id else "Incident not found"
        super().__init__(message=message, code="INCIDENT_NOT_FOUND")
