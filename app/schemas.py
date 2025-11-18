from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TaxonomyItem(BaseModel):
    name: str
    description: Optional[str] = None
    highlight: bool = False


class Taxonomy(BaseModel):
    subject: Optional[str] = None
    categories: List[TaxonomyItem]


class ImportResponse(BaseModel):
    note_id: str


class OrganizeRequest(BaseModel):
    note_id: Optional[str] = None
    text: Optional[str] = None
    taxonomy: Optional[Taxonomy] = None
    subject: Optional[str] = None
    confidence_threshold: float = Field(default=0.0, ge=0.0, le=1.0)


class Category(BaseModel):
    name: str
    highlight: bool = False
    items: List[Dict[str, Any]]


class Summary(BaseModel):
    重点: List[str] = Field(default_factory=list)
    glossary: List[Dict[str, str]] = Field(default_factory=list)


class OrganizeResult(BaseModel):
    categories: List[Category]
    summary: Summary


class ExportRequest(BaseModel):
    note_id: Optional[str] = None
    result: Optional[OrganizeResult] = None
    title: Optional[str] = None
    columns: int = Field(default=1, ge=1, le=2)
