from decimal import Decimal
from pathlib import Path

from fee_normalization.extraction import FeeExtractor
from fee_normalization.ingestion import DocumentIngestor


def test_extractor_parses_text_document(tmp_path):
    sample_path = tmp_path / "schedule.txt"
    sample_path.write_text(
        "D0120 Periodic oral evaluation $45.00 standard fee\n"
        "CPT 99213 Office visit $120.00"
    )

    ingestor = DocumentIngestor()
    result = ingestor.ingest([sample_path])
    extractor = FeeExtractor()
    extracted = extractor.extract(result.documents)

    assert len(extracted) == 2
    codes = {fee.code for fee in extracted}
    assert "D0120" in codes
    assert "CPT99213" in codes
    amounts = sorted(fee.amount for fee in extracted if fee.amount is not None)
    assert amounts[0] == Decimal("45.00")


def test_extractor_parses_table_document(tmp_path):
    sample_path = tmp_path / "schedule.csv"
    sample_path.write_text(
        "code,description,amount,fee_type\n"
        "D1110,Prophylaxis adult,95.5,ppo\n"
    )

    ingestor = DocumentIngestor()
    result = ingestor.ingest([sample_path])
    extractor = FeeExtractor()
    extracted = extractor.extract(result.documents)

    assert len(extracted) == 1
    entry = extracted[0]
    assert entry.code == "D1110"
    assert entry.amount == Decimal("95.5")
    assert entry.fee_type == "ppo"
