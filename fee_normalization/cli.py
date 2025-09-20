"""Command line interface for the fee normalization pipeline."""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import List

from .pipeline import FeeNormalizationPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize healthcare fee schedules")
    parser.add_argument("inputs", nargs="+", help="Paths to input documents")
    parser.add_argument("--template", required=True, help="Path to template definition JSON")
    parser.add_argument("--output", required=True, help="Path to output file (csv or json)")
    parser.add_argument("--payer", help="Payer name for metadata")
    parser.add_argument("--region", help="Region or state metadata")
    parser.add_argument("--effective-date", help="Effective date in YYYY-MM-DD format")
    return parser


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    input_paths = [Path(path) for path in args.inputs]
    template_path = Path(args.template)
    output_path = Path(args.output)
    effective_date = (
        datetime.strptime(args.effective_date, "%Y-%m-%d").date() if args.effective_date else None
    )

    pipeline = FeeNormalizationPipeline()
    result = pipeline.run(
        input_paths=input_paths,
        template_path=template_path,
        output_path=output_path,
        payer=args.payer,
        region=args.region,
        effective_date=effective_date,
    )

    print(result.summary())
    if result.validation_issues:
        print("Validation issues:")
        for issue in result.validation_issues:
            print(f" - [{issue.severity}] {issue.message}")

    if result.skipped_documents:
        print("Skipped documents:")
        for path in result.skipped_documents:
            print(f" - {path}")

    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
