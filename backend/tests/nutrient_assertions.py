def assert_no_citations(value: object) -> None:
    forbidden = {
        "source_url",
        "source_consulted_on",
        "source_category",
        "is_estimate",
        "sourceUrl",
        "sourceConsultedOn",
        "sourceCategory",
        "isEstimate",
    }
    if isinstance(value, dict):
        assert not forbidden.intersection(value)
        for nested in value.values():
            assert_no_citations(nested)
    elif isinstance(value, list):
        for nested in value:
            assert_no_citations(nested)
