# Healthcare Fee Normalization Pipeline

This repository contains a reference implementation for the dental and healthcare fee normalization platform that was previously planned. The code focuses on the data pipeline pieces: ingesting payer documents, extracting codes and amounts, normalizing results into a canonical schema, running validations, and exporting the data into user-provided templates.

## Features

- **Multi-format ingestion** for TXT, CSV, JSON, and (optionally) PDF files.
- **Resilient extraction** using regex heuristics that target CDT, CPT, HCPCS, and payer-specific codes, along with fee detection and basic confidence scoring.
- **Normalization** into a canonical schema with code typing, currency handling, metadata propagation, and modifier parsing.
- **Validation** to surface duplicates, missing descriptions, and low-confidence rows for human review.
- **Template rendering** to CSV or JSON using declarative mappings defined in user-uploaded JSON templates.
- **Command line interface** to orchestrate the full workflow end to end.
- **Unit tests** covering extraction, normalization, and the integrated pipeline.

## Project Structure

```
fee_normalization/
  __init__.py
  cli.py                 # CLI entry point for running the pipeline
  extraction.py          # Parsing logic for fee entries
  ingestion.py           # File ingestion and duplicate detection
  models.py              # Shared dataclasses for pipeline entities
  normalization.py       # Canonical schema mapping
  pipeline.py            # High-level pipeline orchestration
  template_renderer.py   # Rendering normalized data into templates
  validation.py          # Quality checks and human-review signals
examples/
  sample_fee_schedule.txt
  sample_template.json
```

## Getting Started

1. **(Optional) Enable PDF support**

   Install [`pypdf`](https://pypi.org/project/pypdf/) if you plan to ingest PDFs:

   ```bash
   pip install pypdf
   ```

2. **Run the pipeline on the sample data**

   ```bash
   python -m fee_normalization.cli examples/sample_fee_schedule.txt \
       --template examples/sample_template.json \
       --output /tmp/normalized_fees.csv \
       --payer "Delta Dental" \
       --region "CA" \
       --effective-date 2024-01-01
   ```

   The CLI prints a short summary and stores the rendered CSV at the provided output path.

## Template Format

Templates are defined as JSON files with the following structure:

```json
{
  "name": "Sample Dental Template",
  "output_type": "csv",
  "fields": [
    {"header": "Procedure Code", "source": "code"},
    {"header": "Code Type", "source": "code_type"},
    {"header": "Description", "source": "description"},
    {"header": "Amount", "source": "amount", "format": "currency"}
  ]
}
```

- `header` is the column name in the exported CSV (or JSON key).
- `source` points to a field in the normalized record (dot-notation supported for nested structures).
- `format` optionally applies helpers such as `currency`.
- `default` (not shown above) provides a fallback when data is missing.

## Testing

The project includes unit tests covering the extractor and the full pipeline. Run them with:

```bash
pytest
```

## Extending the Pipeline

- Add new ingestion adapters in `ingestion.py` for other file formats (Excel, XML, EDI).
- Enhance extraction heuristics or integrate ML models within `extraction.py`.
- Introduce richer validation rules in `validation.py` (e.g., payer-specific required codes, anomaly detection).
- Expand template rendering to additional formats (Excel via `openpyxl`, API/webhook delivery, etc.).

This codebase provides a production-ready foundation for the fee normalization platform, aligning with the previously defined product plan and enabling rapid iteration toward advanced features like human review workflows and machine learning-powered extraction.
