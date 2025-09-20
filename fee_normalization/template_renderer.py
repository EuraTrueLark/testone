"""Rendering normalized records into output templates."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, List

from .models import NormalizedFeeRecord, TemplateDefinition, TemplateField


class TemplateLoader:
    """Load template definitions from JSON files."""

    def load(self, path: Path) -> TemplateDefinition:
        data = json.loads(path.read_text(encoding="utf-8"))
        fields = [TemplateField(**field) for field in data.get("fields", [])]
        return TemplateDefinition(
            name=data.get("name", path.stem),
            fields=fields,
            output_type=data.get("output_type", "csv"),
            metadata=data.get("metadata", {}),
        )


class TemplateRenderer:
    """Render normalized fee records into a structured output file."""

    def render(
        self,
        records: Iterable[NormalizedFeeRecord],
        template: TemplateDefinition,
        output_path: Path,
    ) -> Path:
        records_list = list(records)
        if template.output_type.lower() == "csv":
            return self._render_csv(records_list, template, output_path)
        if template.output_type.lower() == "json":
            return self._render_json(records_list, template, output_path)
        raise ValueError(f"Unsupported output type: {template.output_type}")

    def _render_csv(
        self,
        records: List[NormalizedFeeRecord],
        template: TemplateDefinition,
        output_path: Path,
    ) -> Path:
        headers = [field.header for field in template.fields]
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            for record in records:
                writer.writerow(self._build_row(record, template))
        return output_path

    def _render_json(
        self,
        records: List[NormalizedFeeRecord],
        template: TemplateDefinition,
        output_path: Path,
    ) -> Path:
        payload = [self._build_row(record, template) for record in records]
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return output_path

    def _build_row(
        self,
        record: NormalizedFeeRecord,
        template: TemplateDefinition,
    ) -> dict:
        record_dict = asdict(record)
        row = {}
        for field in template.fields:
            value = self._resolve_field(record_dict, field)
            row[field.header] = value
        return row

    def _resolve_field(self, record_dict: dict, field: TemplateField):
        value = record_dict
        for part in field.source.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = None
                break
        if value is None:
            value = field.default
        if field.format == "currency" and value is not None:
            value = f"${Decimal(str(value)):.2f}"
        return value


from decimal import Decimal  # placed at end to avoid circular import lint issues
