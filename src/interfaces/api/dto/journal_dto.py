from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class JournalIdentifierDTO(BaseModel):
    value: str
    issn_type: str

class PublisherDTO(BaseModel):
    id: Optional[str] = None
    name: str
    country: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None

class CategoryDTO(BaseModel):
    id: Optional[str] = None
    area: Optional[str] = None
    subarea: Optional[str] = None
    name: str

class OpenAccessDTO(BaseModel):
    id: Optional[str] = None
    access_type: str
    license: Optional[str] = None
    apc_cost: Optional[float] = None
    apc_currency: Optional[str] = None

class ODSDTO(BaseModel):
    id: Optional[int] = None
    number: int
    name: str
    description: Optional[str] = None

class CreateJournalRequest(BaseModel):
    title: str
    abbreviated_title: Optional[str] = None
    email: Optional[str] = None
    peer_review_type: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    issns: Optional[List[JournalIdentifierDTO]] = None
    publisher: Optional[PublisherDTO] = None
    categories: Optional[List[CategoryDTO]] = None
    open_access: Optional[OpenAccessDTO] = None
    ods_list: Optional[List[ODSDTO]] = None

class JournalResponse(BaseModel):
    id: Optional[str]
    title: str
    abbreviated_title: Optional[str]
    email: Optional[str]
    peer_review_type: Optional[str]
    country: Optional[str]
    language: Optional[str]
    issns: List[JournalIdentifierDTO] = []
    publisher: Optional[PublisherDTO] = None
    categories: List[CategoryDTO] = []
    open_access: Optional[OpenAccessDTO] = None
    ods_list: List[ODSDTO] = []
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
