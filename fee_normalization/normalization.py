"""Normalization of extracted fees into canonical schema."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Iterable, List, Optional

from .models import ExtractedFee, NormalizedFeeRecord


class FeeNormalizer:
    """Normalize extracted fees into canonical records."""

    def __init__(self, currency: str = "USD", default_fee_type: str = "standard") -> None:
        self.currency = currency
        self.default_fee_type = default_fee_type

    def normalize(
        self,
        extracted_fees: Iterable[ExtractedFee],
        payer: Optional[str] = None,
        region: Optional[str] = None,
        effective_date: Optional[date] = None,
    ) -> List[NormalizedFeeRecord]:
        records: List[NormalizedFeeRecord] = []
        for fee in extracted_fees:
            if not fee.code or fee.amount is None:
                continue

            code = fee.code.replace(" ", "").upper()
            code_type = self._infer_code_type(code)
            amount = self._ensure_decimal(fee.amount)
            fee_type = (fee.fee_type or self.default_fee_type).lower()

            records.append(
                NormalizedFeeRecord(
                    code=code,
                    code_type=code_type,
                    description=fee.description,
                    fee_type=fee_type,
                    amount=amount,
                    currency=self.currency,
                    modifier=self._extract_modifier(code),
                    unit="procedure",
                    effective_date=effective_date,
                    payer=payer,
                    region=region,
                    source_location=fee.source_reference,
                    confidence=min(max(fee.confidence, 0.0), 1.0),
                    notes=list(fee.notes),
                )
            )
        return records

    def _infer_code_type(self, code: str) -> str:
        if code.startswith("D"):
            return "cdt"
        if code.upper().startswith("CPT"):
            return "cpt"
        if code.upper().startswith("HCPCS") or (code and code[0].isalpha() and code[1:].isdigit()):
            return "hcpcs"
        return "unknown"

    def _ensure_decimal(self, amount: Decimal) -> Decimal:
        return amount.quantize(Decimal("0.01")) if amount.as_tuple().exponent < -2 else amount

    def _extract_modifier(self, code: str) -> Optional[str]:
        if "-" in code:
            return code.split("-", 1)[1]
        return None
