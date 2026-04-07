from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from .journal_identifier import JournalIdentifier
from .category import Category
from .publisher import Publisher
from .open_access import OpenAccess
from .ods import ODS

@dataclass
class Journal:
    id: Optional[str] = None
    title: str = ""
    abbreviated_title: Optional[str] = None
    email: Optional[str] = None
    publisher: Optional[Publisher] = None
    issns: List[JournalIdentifier] = field(default_factory=list)
    categories: List[Category] = field(default_factory=list)
    open_access: Optional[OpenAccess] = None
    ods_list: List[ODS] = field(default_factory=list)
    peer_review_type: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    is_active: bool = True

    def get_issn(self) -> Optional[str]:
        for identifier in self.issns:
            if identifier.issn_type == "ISSN":
                return identifier.value
        return None

    def get_eissn(self) -> Optional[str]:
        for identifier in self.issns:
            if identifier.issn_type == "E-ISSN":
                return identifier.value
        return None

    def get_print_issn(self) -> Optional[str]:
        for identifier in self.issns:
            if identifier.issn_type == "Print-ISSN":
                return identifier.value
        return None
