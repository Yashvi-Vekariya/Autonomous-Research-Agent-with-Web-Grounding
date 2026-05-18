"""Local deterministic checks for citation integrity."""

import re


def local_citation_checks(markdown: str, source_count: int) -> list[str]:
    """Detect missing references and out-of-range numeric citations."""

    citations = [int(match) for match in re.findall(r"\[(\d+)\]", markdown)]
    issues = []
    for citation in citations:
        if citation < 1 or citation > source_count:
            issues.append(f"Citation [{citation}] does not map to an available source.")
    if "## References" not in markdown:
        issues.append("Report is missing a References section.")
    if not citations:
        issues.append("Report has no inline numeric citations.")
    return issues
