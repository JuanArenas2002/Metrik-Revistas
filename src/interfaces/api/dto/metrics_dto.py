from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RegisterMetricsRequest(BaseModel):
    journal_id: str
    year: int
    quartile: Optional[str] = None
    h_index: Optional[int] = None
    impact_factor: Optional[float] = None
    cite_score: Optional[float] = None
    snip: Optional[float] = None
    fwci: Optional[float] = None
    overton: Optional[float] = None
    rni: Optional[float] = None
    rii: Optional[float] = None
    source: Optional[str] = None
    category_id: Optional[str] = None

class MetricsResponse(BaseModel):
    id: Optional[str]
    journal_id: str
    year: Optional[int]
    quartile: Optional[str]
    h_index: Optional[int]
    impact_factor: Optional[float]
    cite_score: Optional[float]
    snip: Optional[float]
    fwci: Optional[float]
    overton: Optional[float]
    rni: Optional[float]
    rii: Optional[float]
    source: Optional[str]
    category_id: Optional[str]
    recorded_at: Optional[datetime]

    model_config = {"from_attributes": True}
