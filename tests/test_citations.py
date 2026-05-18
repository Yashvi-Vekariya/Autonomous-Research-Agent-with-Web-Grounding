from backend.agents.critique_checks import local_citation_checks


def test_local_citation_checks_detect_missing_references():
    issues = local_citation_checks("# Report\n\nClaim [3]", source_count=2)
    assert "Citation [3] does not map to an available source." in issues
    assert "Report is missing a References section." in issues


def test_local_citation_checks_passes_valid_reference_section():
    issues = local_citation_checks("Claim [1]\n\n## References\n[1] Example", 1)
    assert issues == []
