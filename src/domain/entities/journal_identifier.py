from dataclasses import dataclass
from typing import Optional

@dataclass
class JournalIdentifier:
    value: str
    issn_type: str  # "ISSN", "E-ISSN", "Print-ISSN"
    journal_id: Optional[str] = None
