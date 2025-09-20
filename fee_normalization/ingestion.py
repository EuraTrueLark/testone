"""Document ingestion utilities."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .models import Document


SUPPORTED_EXTENSIONS = {".txt", ".csv", ".json", ".pdf"}


@dataclass
class IngestionResult:
    """Container for ingested documents and metadata."""

    documents: List[Document]
    skipped: List[Path]


class DocumentIngestor:
    """Ingests a collection of documents and extracts base structure."""

    def __init__(self, base_metadata: Optional[Dict[str, str]] = None) -> None:
        self.base_metadata = base_metadata or {}

    def ingest(self, paths: Iterable[Path]) -> IngestionResult:
        documents: List[Document] = []
        skipped: List[Path] = []
        seen_checksums: Dict[str, Path] = {}

        for path in paths:
            resolved = path.expanduser().resolve()
            if not resolved.exists() or resolved.is_dir():
                skipped.append(resolved)
                continue

            if resolved.suffix.lower() not in SUPPORTED_EXTENSIONS:
                skipped.append(resolved)
                continue

            checksum = f"{resolved.stat().st_size}:{resolved.stat().st_mtime_ns}"
            if checksum in seen_checksums:
                skipped.append(resolved)
                continue
            seen_checksums[checksum] = resolved

            metadata = dict(self.base_metadata)
            metadata.setdefault("filename", resolved.name)
            metadata.setdefault("payer", self._infer_payer(resolved))

            document = self._load_document(resolved, metadata)
            documents.append(document)

        return IngestionResult(documents=documents, skipped=skipped)

    def _load_document(self, path: Path, metadata: Dict[str, str]) -> Document:
        suffix = path.suffix.lower()
        if suffix == ".txt":
            text = path.read_text(encoding="utf-8")
            return Document(path=path, content_type="text", text=text, metadata=metadata)
        if suffix == ".csv":
            rows: List[Dict[str, str]] = []
            with path.open("r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    rows.append(dict(row))
            return Document(path=path, content_type="table", rows=rows, metadata=metadata)
        if suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                rows = [self._normalize_json_row(entry) for entry in data]
                return Document(path=path, content_type="table", rows=rows, metadata=metadata)
            return Document(path=path, content_type="text", text=json.dumps(data), metadata=metadata)
        if suffix == ".pdf":
            text = self._extract_text_from_pdf(path)
            return Document(path=path, content_type="text", text=text, metadata=metadata)
        raise ValueError(f"Unsupported file type: {path.suffix}")

    def _infer_payer(self, path: Path) -> Optional[str]:
        stem = path.stem.lower()
        if "delta" in stem:
            return "Delta Dental"
        if "metlife" in stem:
            return "MetLife"
        return None

    def _normalize_json_row(self, entry: Dict[str, str]) -> Dict[str, str]:
        return {str(key): str(value) for key, value in entry.items()}

    def _extract_text_from_pdf(self, path: Path) -> str:
        try:
            from pypdf import PdfReader  # type: ignore
        except Exception as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "PDF support requires the 'pypdf' package. Install it via 'pip install pypdf'."
            ) from exc

        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
