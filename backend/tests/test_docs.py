from pathlib import Path
import pytest

DOC = Path(__file__).resolve().parents[2] / "METHODOLOGY.md"
HEADINGS = ["Approach", "Data sourcing", "Email-finding method", "Matching and personalisation", "Tools and AI used",
            "Tech stack and architecture", "Costs", "Limitations and trade-offs", "Beyond the product"]


@pytest.mark.skipif(not DOC.exists(), reason="METHODOLOGY.md is outside the backend container image")
def test_methodology_has_required_headings_in_order():
    found = [l[3:].strip() for l in DOC.read_text(encoding="utf-8").splitlines() if l.startswith("## ")]
    assert found == HEADINGS
