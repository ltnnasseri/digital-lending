import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CreditDecisionResponse(BaseModel):
    application_id: uuid.UUID
    ai_score: Optional[int]
    recommendation: Optional[str]
    risk_level: Optional[str]
    decision_explanation: Optional[str]
    key_risk_factors: list[str]
    key_strengths: list[str]
    model_used: Optional[str]
    processing_time_ms: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True, "protected_namespaces": ()}
