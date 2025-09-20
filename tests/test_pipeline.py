from fee_normalization.pipeline import FeeNormalizationPipeline


def test_pipeline_generates_output(tmp_path):
    sample_input = tmp_path / "input.txt"
    sample_input.write_text(
        "MetLife Dental Fee Schedule\n"
        "D0120 Periodic oral evaluation $60.00 standard fee\n"
        "D1110 Prophylaxis adult $110.00 ppo fee\n"
    )

    template_path = tmp_path / "template.json"
    template_path.write_text(
        """
        {
          "name": "tmp",
          "output_type": "csv",
          "fields": [
            {"header": "Code", "source": "code"},
            {"header": "Amount", "source": "amount", "format": "currency"}
          ]
        }
        """.strip()
    )

    output_path = tmp_path / "output.csv"
    pipeline = FeeNormalizationPipeline()
    result = pipeline.run(
        input_paths=[sample_input],
        template_path=template_path,
        output_path=output_path,
        payer="MetLife",
        region="CA",
    )

    assert output_path.exists()
    content = output_path.read_text().splitlines()
    assert content[0] == "Code,Amount"
    assert any(line.startswith("D0120,$60.00") for line in content[1:])
    assert result.normalized_records[0].payer == "MetLife"
    assert result.validation_issues == []
