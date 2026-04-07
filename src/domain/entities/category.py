from dataclasses import dataclass
from typing import Optional

@dataclass
class Category:
    id: Optional[str] = None
    area: Optional[str] = None
    subarea: Optional[str] = None
    name: str = ""
    journal_id: Optional[str] = None
