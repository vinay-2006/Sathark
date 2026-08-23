from utils.exceptions import SatharkError


class PriorityCalculationError(SatharkError):
    def __init__(self, message: str = "Priority calculation failed"):
        super().__init__(message=message, code="PRIORITY_CALCULATION_ERROR", status_code=500)
