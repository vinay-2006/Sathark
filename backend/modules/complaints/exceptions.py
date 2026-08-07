from core.exceptions import SatharkError


class ComplaintNotFoundError(SatharkError):
    def __init__(self, complaint_id: str):
        super().__init__(
            message=f"Complaint with ID '{complaint_id}' was not found",
            status_code=404,
        )
