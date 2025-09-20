"""Extraction logic for healthcare fee schedules."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Dict, Iterable, List, Optional

from .models import Document, ExtractedFee

CODE_PATTERN = re.compile(
    r"\b(?P<code>(?:D\d{4}|CPT\s?\d{4,5}|HCPCS\s?[A-Z]\d{4}|[A-Z]{1,3}\d{3,4}))\b",
    re.IGNORECASE,
)
FEE_PATTERN = re.compile(
    r"(?P<amount>(?<![A-Z0-9])(?:\$|USD\s*)?\d{1,3}(?:,\d{3})*(?:\.\d{2})?(?![A-Z0-9]))"
)
FEE_TYPE_PATTERN = re.compile(r"(?P<type>standard|ppo|allowed|negotiated|fee)", re.IGNORECASE)


class FeeExtractor:
    """Extracts fee rows from ingested documents."""

    def extract(self, documents: Iterable[Document]) -> List[ExtractedFee]:
        results: List[ExtractedFee] = []
        for document in documents:
            if document.has_rows():
                results.extend(self._extract_from_rows(document))
            elif document.has_text():
                results.extend(self._extract_from_text(document))
        return results

    def _extract_from_rows(self, document: Document) -> List[ExtractedFee]:
        records: List[ExtractedFee] = []
        assert document.rows is not None
        for index, row in enumerate(document.rows):
            code = self._find_code_in_row(row)
            amount = self._find_amount_in_row(row)
            description = self._find_description_in_row(row)
            fee_type = self._find_fee_type_in_row(row) or document.metadata.get("fee_type")

            confidence = 0.5
            notes: List[str] = []
            if code:
                confidence += 0.25
            else:
                notes.append("Missing procedure code")
            if amount is not None:
                confidence += 0.25
            else:
                notes.append("Missing amount")

            records.append(
                ExtractedFee(
                    code=code or "",
                    description=description,
                    amount=amount,
                    fee_type=fee_type,
                    raw_row=row,
                    confidence=min(confidence, 0.99),
                    notes=notes,
                    source_reference=f"{document.path.name}:row{index + 1}",
                )
            )
        return records

    def _extract_from_text(self, document: Document) -> List[ExtractedFee]:
        assert document.text is not None
        records: List[ExtractedFee] = []
        for line_number, line in enumerate(document.text.splitlines(), start=1):
            code_match = CODE_PATTERN.search(line)
            fee_match = FEE_PATTERN.search(line)
            if not code_match and not fee_match:
                continue
            code = code_match.group("code") if code_match else ""
            code = code.replace(" ", "").upper()
            amount = self._parse_amount(fee_match.group("amount")) if fee_match else None
            fee_type_match = FEE_TYPE_PATTERN.search(line)
            fee_type = fee_type_match.group("type").lower() if fee_type_match else document.metadata.get("fee_type")
            description = self._extract_description_from_line(line, code)

            confidence = 0.4
            notes: List[str] = []
            if code:
                confidence += 0.3
            else:
                notes.append("Missing procedure code")
            if amount is not None:
                confidence += 0.3
            else:
                notes.append("Missing amount")

            records.append(
                ExtractedFee(
                    code=code,
                    description=description,
                    amount=amount,
                    fee_type=fee_type,
                    raw_row={"line": line.strip()},
                    confidence=min(confidence, 0.95),
                    notes=notes,
                    source_reference=f"{document.path.name}:line{line_number}",
                )
            )
        return records

    def _find_code_in_row(self, row: Dict[str, str]) -> Optional[str]:
        for value in row.values():
            if not value:
                continue
            match = CODE_PATTERN.search(str(value))
            if match:
                return match.group("code").replace(" ", "").upper()
        return None

    def _find_amount_in_row(self, row: Dict[str, str]) -> Optional[Decimal]:
        for key, value in row.items():
            if not value:
                continue
            if key.lower() in {"amount", "fee", "price", "rate"}:
                amount = self._parse_amount(str(value))
                if amount is not None:
                    return amount
        for value in row.values():
            if not value:
                continue
            text_value = str(value)
            if any(char.isalpha() for char in text_value):
                continue
            match = FEE_PATTERN.search(text_value)
            if match:
                amount = self._parse_amount(match.group("amount"))
                if amount is not None:
                    return amount
        return None

    def _find_description_in_row(self, row: Dict[str, str]) -> Optional[str]:
        for key in ("description", "desc", "procedure", "details"):
            if key in row and row[key]:
                return str(row[key]).strip()
        for value in row.values():
            if isinstance(value, str) and len(value.split()) > 3:
                return value.strip()
        return None

    def _find_fee_type_in_row(self, row: Dict[str, str]) -> Optional[str]:
        for key in ("type", "fee_type", "tier"):
            if key in row and row[key]:
                return str(row[key]).strip().lower()
        return None

    def _extract_description_from_line(self, line: str, code: str) -> Optional[str]:
        cleaned = line.replace(code, "").strip()
        cleaned = FEE_PATTERN.sub("", cleaned)
        cleaned = cleaned.replace("-", " ")
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned or None

    def _parse_amount(self, raw_amount: str) -> Optional[Decimal]:
        cleaned = raw_amount.replace("$", "").replace(",", "")
        try:
            return Decimal(cleaned)
        except (InvalidOperation, AttributeError):
            return None
