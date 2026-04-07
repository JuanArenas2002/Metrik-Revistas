from dataclasses import dataclass
from typing import Optional

@dataclass
class ODS:
    id: Optional[int] = None
    number: int = 0
    name: str = ""
    description: Optional[str] = None
