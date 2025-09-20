"""Data models for the fee normalization pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class Document:
    """Represents a raw input document and its structured content."""

    path: Path
    content_type: str
    text: Optional[str] = None
    rows: Optional[List[Dict[str, Any]]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def has_text(self) -> bool:
        return self.text is not None and self.text.strip() != ""

    def has_rows(self) -> bool:
        return bool(self.rows)


@dataclass
class ExtractedFee:
    """Represents the result of parsing a fee entry from a document."""

    code: str
    description: Optional[str]
    amount: Optional[Decimal]
    fee_type: Optional[str]
    raw_row: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    notes: List[str] = field(default_factory=list)
    source_reference: Optional[str] = None


@dataclass
class NormalizedFeeRecord:
    """Normalized canonical representation of a fee entry."""

    code: str
    code_type: str
    description: Optional[str]
    fee_type: str
    amount: Decimal
    currency: str
    modifier: Optional[str]
    unit: Optional[str]
    effective_date: Optional[date]
    payer: Optional[str]
    region: Optional[str]
    source_location: Optional[str]
    confidence: float
    notes: List[str] = field(default_factory=list)


@dataclass
class TemplateField:
    """Field definition inside a template mapping."""

    header: str
    source: str
    format: Optional[str] = None
    default: Optional[str] = None


@dataclass
class TemplateDefinition:
    """Definition for rendering normalized records into an output format."""

    name: str
    fields: List[TemplateField]
    output_type: str = "csv"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def field_sources(self) -> Iterable[str]:
        return [field.source for field in self.fields]
