"""End-to-end fee normalization pipeline orchestration."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Iterable, List, Optional

from .extraction import FeeExtractor
from .ingestion import DocumentIngestor, IngestionResult
from .models import NormalizedFeeRecord
from .normalization import FeeNormalizer
from .template_renderer import TemplateLoader, TemplateRenderer
from .validation import ValidationIssue, validate


class FeeNormalizationPipeline:
    """Coordinates ingestion, extraction, normalization, validation, and rendering."""

    def __init__(self) -> None:
        self.ingestor = DocumentIngestor()
        self.extractor = FeeExtractor()
        self.normalizer = FeeNormalizer()
        self.template_loader = TemplateLoader()
        self.template_renderer = TemplateRenderer()

    def run(
        self,
        input_paths: Iterable[Path],
        template_path: Path,
        output_path: Path,
        payer: Optional[str] = None,
        region: Optional[str] = None,
        effective_date: Optional[date] = None,
    ) -> "PipelineResult":
        ingestion_result = self.ingestor.ingest(input_paths)
        extracted = self.extractor.extract(ingestion_result.documents)
        normalized = self.normalizer.normalize(
            extracted,
            payer=payer,
            region=region,
            effective_date=effective_date,
        )
        validation_issues = validate(normalized)
        template = self.template_loader.load(template_path)
        rendered_path = self.template_renderer.render(normalized, template, output_path)
        return PipelineResult(
            normalized_records=normalized,
            validation_issues=validation_issues,
            rendered_path=rendered_path,
            skipped_documents=ingestion_result.skipped,
        )


class PipelineResult:
    """Results of running the fee normalization pipeline."""

    def __init__(
        self,
        normalized_records: List[NormalizedFeeRecord],
        validation_issues: List[ValidationIssue],
        rendered_path: Path,
        skipped_documents: List[Path],
    ) -> None:
        self.normalized_records = normalized_records
        self.validation_issues = validation_issues
        self.rendered_path = rendered_path
        self.skipped_documents = skipped_documents

    def summary(self) -> str:
        lines = [
            f"Records produced: {len(self.normalized_records)}",
            f"Validation issues: {len(self.validation_issues)}",
            f"Skipped documents: {len(self.skipped_documents)}",
            f"Output file: {self.rendered_path}",
        ]
        return "\n".join(lines)
