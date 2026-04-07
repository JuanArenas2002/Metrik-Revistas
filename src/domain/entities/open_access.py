from dataclasses import dataclass
from typing import Optional

@dataclass
class OpenAccess:
    id: Optional[str] = None
    access_type: str = ""  # "gold", "diamond", "green", "bronze", "hybrid", "closed"
    license: Optional[str] = None
    apc_cost: Optional[float] = None
    apc_currency: Optional[str] = None
    journal_id: Optional[str] = None
