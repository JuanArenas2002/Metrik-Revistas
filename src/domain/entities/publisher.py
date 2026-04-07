from dataclasses import dataclass
from typing import Optional

@dataclass
class Publisher:
    id: Optional[str] = None
    name: str = ""
    country: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
