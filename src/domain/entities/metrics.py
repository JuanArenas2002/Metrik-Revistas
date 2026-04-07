from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class Metrics:
    id: Optional[str] = None
    journal_id: Optional[str] = None
    year: Optional[int] = None
    quartile: Optional[str] = None  # Q1, Q2, Q3, Q4
    h_index: Optional[int] = None
    impact_factor: Optional[float] = None
    cite_score: Optional[float] = None
    snip: Optional[float] = None
    fwci: Optional[float] = None
    overton: Optional[float] = None
    rni: Optional[float] = None
    rii: Optional[float] = None
    source: Optional[str] = None  # scopus, wos, scielo, doaj
    category_id: Optional[str] = None
    recorded_at: Optional[datetime] = None
