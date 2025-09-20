"""Validation utilities for normalized fee records."""
from __future__ import annotations

from collections import Counter
from typing import Iterable, List

from .models import NormalizedFeeRecord


class ValidationIssue:
    """Represents a validation warning or error."""

    def __init__(self, message: str, severity: str = "warning") -> None:
        self.message = message
        self.severity = severity

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"ValidationIssue(severity={self.severity!r}, message={self.message!r})"


def validate(records: Iterable[NormalizedFeeRecord]) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    records_list = list(records)

    duplicates = Counter((record.code, record.fee_type) for record in records_list)
    for (code, fee_type), count in duplicates.items():
        if count > 1:
            issues.append(
                ValidationIssue(
                    message=f"Duplicate entries detected for code {code} and fee type {fee_type}",
                    severity="warning",
                )
            )

    missing_descriptions = [record.code for record in records_list if not record.description]
    for code in missing_descriptions:
        issues.append(
            ValidationIssue(
                message=f"Missing description for code {code}",
                severity="info",
            )
        )

    low_confidence = [record for record in records_list if record.confidence < 0.6]
    for record in low_confidence:
        issues.append(
            ValidationIssue(
                message=(
                    f"Low confidence ({record.confidence:.2f}) for code {record.code} from "
                    f"{record.source_location or 'unknown source'}"
                ),
                severity="warning",
            )
        )

    return issues
